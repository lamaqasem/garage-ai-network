FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY client.py ./
COPY sample_sounds ./sample_sounds

# القيم الافتراضية، تقدر تعدلها وقت التشغيل بـ docker run -e أو بملف الـ topology
ENV SERVER_URL="http://server:8000"
ENV CLIENT_NAME="client"

# بينام بدل ما يسكر فورًا، عشان تقدر تعمل docker exec وتشغل الأوامر يدويًا وقت الاختبار
CMD ["sh", "-c", "sleep infinity"]
