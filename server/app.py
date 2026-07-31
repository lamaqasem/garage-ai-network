"""
app.py
------
FastAPI server: يستقبل ملف صوت (أي صيغة) من أي Client عبر /predict،
يحوّله WAV إذا لزم، يشغّل predict.py، ويرجع نتيجة التشخيص JSON.
"""

import os
import shutil
import tempfile
import logging

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from predict import predict_fault, load_models

logger = logging.getLogger("app")
logging.basicConfig(level=logging.INFO)

app = FastAPI(title="Garage AI Network - Car Fault Diagnosis Server")

# CORS مفتوح عشان أي صفحة (زي WordPress أو أي دومين تاني) تقدر تنادي الـ /predict
# من الـ browser مباشرة بدون مشاكل. لو حابب تشدّدها بالإنتاج، حدد الدومينات بدل "*".
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
if os.path.isdir(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def index():
    """صفحة تجربة بسيطة (رفع ملف صوت + عرض النتيجة) — هاد اللي الدكتور
    بيفتحها بالمتصفح لما يقلك 'جرب الابلكيشن'."""
    index_path = os.path.join(STATIC_DIR, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "Garage AI Network server is running. POST an audio file to /predict."}

ALLOWED_EXTENSIONS = {".wav", ".mp3", ".m4a", ".flac", ".ogg"}


@app.on_event("startup")
def _startup():
    # حمّل كل الموديلات مرة وحدة وقت ما السيرفر يشتغل، مو مع كل طلب
    logger.info("Server starting up - loading models (may take a bit for CNN + YAMNet)...")
    load_models()
    logger.info("Models ready. Server is up.")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/predict")
async def predict(file: UploadFile = File(...)):
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"صيغة غير مدعومة: {ext}. الصيغ المدعومة: {sorted(ALLOWED_EXTENSIONS)}",
        )

    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
            shutil.copyfileobj(file.file, tmp)
            tmp_path = tmp.name

        result = predict_fault(tmp_path)
        result["client_file_name"] = file.filename
        return JSONResponse(content=result)

    except Exception as e:
        logger.exception("Prediction failed")
        raise HTTPException(status_code=500, detail=f"فشل التحليل: {e}")

    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=False)
