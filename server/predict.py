"""
predict.py
-----------
نسخة معدّلة (Linux-friendly) من موديل تشخيص أعطال السيارات (car_test project).
يحمّل الموديلات التلاتة المدربة مسبقًا:
    1) Traditional ML  -> best_traditional_model.pkl (Random Forest) + scaler.pkl
    2) CNN               -> cnn_model.keras + mel_stats.pkl
    3) Transfer Learning -> best_transfer_model.pkl (Logistic Regression على YAMNet embeddings)

ويدمجهم بأوزان ensemble_config.pkl لإرجاع تصنيف نهائي (belt / brake / sway) + نسبة ثقة
+ تفاصيل كل موديل لحاله.

⚠️ ملاحظة مهمة جدًا:
    كل باراميترات الـ feature extraction (n_mfcc, n_mels, hop_length, target_sr,
    target_duration) مأخوذة من config.pkl الأصلي، وترتيب أعمدة الـ traditional
    features مأخوذ من features.csv الأصلي. بس تفاصيل صغيرة زي (n_fft المستخدم في
    الـ MFCC/Mel، وطريقة الـ padding بالضبط) مش موجودة بالملفات، فحطيناها بالقيم
    الافتراضية الشائعة (n_fft=2048). إذا عندك النوتبوك الأصلي تبع التدريب
    (car_test)، قارن هالقيم مع اللي فيه للتأكد 100% إنها نفسها قبل ما تعتمد على
    النتائج بالإنتاج.
"""

import os
import pickle
import logging
from dataclasses import dataclass, field
from typing import Dict, Any

import numpy as np
import librosa

logger = logging.getLogger("predict")
logging.basicConfig(level=logging.INFO)

MODEL_DIR = os.environ.get("MODEL_DIR", os.path.join(os.path.dirname(__file__), "model_data"))

# YAMNet sample rate (ثابتة حسب الموديل نفسه من tensorflow-hub)
YAMNET_SR = 16000
YAMNET_HANDLE = "https://tfhub.dev/google/yamnet/1"


def _load_pickle(name: str):
    path = os.path.join(MODEL_DIR, name)
    with open(path, "rb") as f:
        return pickle.load(f)


@dataclass
class ModelBundle:
    """كل الموديلات والـ artifacts محمّلة مرة وحدة بالذاكرة."""
    config: Dict[str, Any] = field(default_factory=dict)
    label_classes: np.ndarray = None

    scaler: Any = None                # StandardScaler لل traditional features
    traditional_model: Any = None     # RandomForestClassifier

    cnn_model: Any = None             # tf.keras.Model
    mel_mean: float = 0.0
    mel_std: float = 1.0

    transfer_scaler: Any = None       # StandardScaler لل YAMNet embeddings
    transfer_model: Any = None        # LogisticRegression

    yamnet_model: Any = None          # tensorflow_hub YAMNet

    ensemble_weights: tuple = (0.0, 0.8, 0.2)  # (Traditional, CNN, Transfer)


_bundle: "ModelBundle | None" = None


def load_models() -> ModelBundle:
    """يحمّل كل الموديلات مرة وحدة عند بدء تشغيل السيرفر (وليس مع كل طلب)."""
    global _bundle
    if _bundle is not None:
        return _bundle

    logger.info("Loading models from %s ...", MODEL_DIR)
    b = ModelBundle()

    b.config = _load_pickle("config.pkl")

    label_encoder = _load_pickle("label_encoder.pkl")
    b.label_classes = np.array(label_encoder.classes_)

    b.scaler = _load_pickle("scaler.pkl")
    trad = _load_pickle("best_traditional_model.pkl")
    b.traditional_model = trad["model"]
    logger.info("Traditional model: %s", trad.get("name"))

    mel_stats = _load_pickle("mel_stats.pkl")
    b.mel_mean = float(mel_stats["mean"])
    b.mel_std = float(mel_stats["std"])

    transfer = _load_pickle("best_transfer_model.pkl")
    b.transfer_model = transfer["model"]
    b.transfer_scaler = transfer["scaler"]
    logger.info("Transfer model: %s", transfer.get("name"))

    ensemble_cfg = _load_pickle("ensemble_config.pkl")
    b.ensemble_weights = tuple(ensemble_cfg["weights"])
    logger.info("Ensemble weights %s -> %s", ensemble_cfg["names"], b.ensemble_weights)

    # CNN (keras) - تحميل كسول، لأنه أثقل وبيحتاج tensorflow
    import tensorflow as tf
    b.cnn_model = tf.keras.models.load_model(os.path.join(MODEL_DIR, "cnn_model.keras"))

    # YAMNet - يتحمّل من tensorflow-hub (يحتاج إنترنت أول مرة فقط، بيتخزن كاش بعدين)
    import tensorflow_hub as hub
    b.yamnet_model = hub.load(YAMNET_HANDLE)

    _bundle = b
    logger.info("All models loaded successfully.")
    return b


# ---------------------------------------------------------------------------
# Audio loading helper
# ---------------------------------------------------------------------------

def _load_audio(file_path: str, target_sr: int, target_duration: float) -> np.ndarray:
    """يقرأ أي صيغة صوت (wav/mp3/m4a/...) ويرجعها mono بمعدل عينات ومدة ثابتة."""
    audio, _ = librosa.load(file_path, sr=target_sr, mono=True)

    target_len = int(target_sr * target_duration)
    if len(audio) < target_len:
        audio = np.pad(audio, (0, target_len - len(audio)))
    else:
        audio = audio[:target_len]
    return audio


# ---------------------------------------------------------------------------
# 1) Traditional ML features (84 قيمة، نفس ترتيب features.csv)
# ---------------------------------------------------------------------------

def extract_traditional_features(audio: np.ndarray, sr: int, n_mfcc: int, hop_length: int) -> np.ndarray:
    mfcc = librosa.feature.mfcc(y=audio, sr=sr, n_mfcc=n_mfcc, hop_length=hop_length)
    mfcc_mean = mfcc.mean(axis=1)
    mfcc_std = mfcc.std(axis=1)

    zcr_mean = librosa.feature.zero_crossing_rate(audio, hop_length=hop_length).mean()
    spectral_centroid_mean = librosa.feature.spectral_centroid(y=audio, sr=sr, hop_length=hop_length).mean()
    spectral_bandwidth_mean = librosa.feature.spectral_bandwidth(y=audio, sr=sr, hop_length=hop_length).mean()
    rms_mean = librosa.feature.rms(y=audio, hop_length=hop_length).mean()

    features = np.concatenate([
        mfcc_mean, mfcc_std,
        [zcr_mean, spectral_centroid_mean, spectral_bandwidth_mean, rms_mean],
    ])
    return features.reshape(1, -1)


# ---------------------------------------------------------------------------
# 2) Mel-spectrogram features لل CNN
# ---------------------------------------------------------------------------

def extract_mel_spectrogram(audio: np.ndarray, sr: int, n_mels: int, hop_length: int,
                             mel_shape: tuple, mel_mean: float, mel_std: float) -> np.ndarray:
    mel = librosa.feature.melspectrogram(y=audio, sr=sr, n_mels=n_mels, hop_length=hop_length)
    mel_db = librosa.power_to_db(mel, ref=np.max)

    target_frames = mel_shape[1]
    if mel_db.shape[1] < target_frames:
        pad_width = target_frames - mel_db.shape[1]
        mel_db = np.pad(mel_db, ((0, 0), (0, pad_width)), mode="constant", constant_values=mel_db.min())
    else:
        mel_db = mel_db[:, :target_frames]

    mel_norm = (mel_db - mel_mean) / (mel_std + 1e-8)
    return mel_norm.reshape(1, mel_shape[0], mel_shape[1], mel_shape[2])


# ---------------------------------------------------------------------------
# 3) YAMNet embedding لل Transfer Learning model
# ---------------------------------------------------------------------------

def extract_yamnet_embedding(file_path: str, yamnet_model) -> np.ndarray:
    audio, _ = librosa.load(file_path, sr=YAMNET_SR, mono=True)
    audio = audio.astype(np.float32)

    import tensorflow as tf
    _, embeddings, _ = yamnet_model(tf.constant(audio))
    embedding = embeddings.numpy().mean(axis=0)  # متوسط كل الـ frames -> vector واحد (1024,)
    return embedding.reshape(1, -1)


# ---------------------------------------------------------------------------
# Main entry point يستخدمه app.py
# ---------------------------------------------------------------------------

def predict_fault(file_path: str) -> Dict[str, Any]:
    """
    يشغل الموديلات التلاتة على ملف صوت واحد ويرجع dict فيه:
    - final_label, final_confidence
    - per_model: تفاصيل كل موديل لحاله (label + probabilities)
    """
    b = load_models()
    cfg = b.config
    sr = cfg["target_sr"]
    duration = cfg["target_duration"]

    audio = _load_audio(file_path, sr, duration)

    # --- Traditional ML ---
    trad_features = extract_traditional_features(audio, sr, cfg["n_mfcc"], cfg["hop_length"])
    trad_features_scaled = b.scaler.transform(trad_features)
    trad_probs = b.traditional_model.predict_proba(trad_features_scaled)[0]

    # --- CNN ---
    mel_input = extract_mel_spectrogram(
        audio, sr, cfg["n_mels"], cfg["hop_length"], cfg["mel_shape"], b.mel_mean, b.mel_std
    )
    cnn_probs = b.cnn_model.predict(mel_input, verbose=0)[0]

    # --- Transfer Learning (YAMNet) ---
    yamnet_embedding = extract_yamnet_embedding(file_path, b.yamnet_model)
    yamnet_embedding_scaled = b.transfer_scaler.transform(yamnet_embedding)
    transfer_probs = b.transfer_model.predict_proba(yamnet_embedding_scaled)[0]

    # --- Ensemble (الأوزان جايه من ensemble_config.pkl) ---
    w_trad, w_cnn, w_transfer = b.ensemble_weights
    final_probs = (w_trad * trad_probs) + (w_cnn * cnn_probs) + (w_transfer * transfer_probs)
    final_probs = final_probs / final_probs.sum()

    final_idx = int(np.argmax(final_probs))
    classes = b.label_classes

    def _per_model(probs):
        idx = int(np.argmax(probs))
        return {
            "label": str(classes[idx]),
            "confidence": float(probs[idx]),
            "probabilities": {str(c): float(p) for c, p in zip(classes, probs)},
        }

    return {
        "final_label": str(classes[final_idx]),
        "final_confidence": float(final_probs[final_idx]),
        "final_probabilities": {str(c): float(p) for c, p in zip(classes, final_probs)},
        "per_model": {
            "traditional_ml": _per_model(trad_probs),
            "cnn": _per_model(cnn_probs),
            "transfer_learning_yamnet": _per_model(transfer_probs),
        },
        "ensemble_weights": {
            "traditional_ml": w_trad,
            "cnn": w_cnn,
            "transfer_learning_yamnet": w_transfer,
        },
    }


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python predict.py <path_to_audio_file>")
        sys.exit(1)
    result = predict_fault(sys.argv[1])
    import json
    print(json.dumps(result, indent=2, ensure_ascii=False))
