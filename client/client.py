"""
client.py
---------
كل Client بياخد ملف صوت (WAV أو أي صيغة مدعومة) ويرسله للسيرفر عبر /predict
ويطبع نتيجة التشخيص.

الاستخدام:
    python client.py --server http://192.168.100.10:8000 --file sample_sounds/belt_test.wav
    python client.py --server http://server:8000 --loop sample_sounds/   # يرسل كل الملفات بالمجلد
"""

import argparse
import json
import os
import sys
import time

import requests


def send_file(server_url: str, file_path: str, timeout: int = 60) -> dict:
    url = server_url.rstrip("/") + "/predict"
    with open(file_path, "rb") as f:
        files = {"file": (os.path.basename(file_path), f)}
        resp = requests.post(url, files=files, timeout=timeout)
    resp.raise_for_status()
    return resp.json()


def main():
    parser = argparse.ArgumentParser(description="Garage AI Network - Client")
    parser.add_argument("--server", required=True, help="عنوان السيرفر, مثال: http://192.168.100.10:8000")
    parser.add_argument("--file", help="مسار ملف صوت واحد للإرسال")
    parser.add_argument("--loop", help="مسار مجلد فيه أكثر من ملف صوت، يرسلهم كلهم بالتتابع")
    parser.add_argument("--client-name", default=os.environ.get("CLIENT_NAME", "client"))
    args = parser.parse_args()

    if not args.file and not args.loop:
        print("لازم تحدد --file أو --loop")
        sys.exit(1)

    files_to_send = []
    if args.file:
        files_to_send.append(args.file)
    if args.loop:
        for name in sorted(os.listdir(args.loop)):
            if name.lower().endswith((".wav", ".mp3", ".m4a", ".flac", ".ogg")):
                files_to_send.append(os.path.join(args.loop, name))

    if not files_to_send:
        print("ما في ولا ملف صوت للإرسال.")
        sys.exit(1)

    for path in files_to_send:
        print(f"[{args.client_name}] Sending: {path}")
        try:
            result = send_file(args.server, path)
            print(json.dumps(result, indent=2, ensure_ascii=False))
        except requests.exceptions.RequestException as e:
            print(f"[{args.client_name}] خطأ بالاتصال بالسيرفر: {e}")
        time.sleep(1)


if __name__ == "__main__":
    main()
