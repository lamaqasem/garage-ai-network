FROM python:3.11-slim

# ffmpeg + libsndfile لازمين لـ librosa/soundfile عشان يقروا صيغ صوت مختلفة (mp3, m4a...)
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libsndfile1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py predict.py ./
COPY model_data ./model_data
COPY static ./static

EXPOSE 8000

# ملاحظة: أول تشغيل بيحتاج إنترنت لتحميل موديل YAMNet من tensorflow-hub
# (ينحفظ كاش بعدها بمجلد /root/.cache، فبفيدك تعمل volume إله عشان ما يعيد التحميل كل مرة)
CMD ["python", "app.py"]
