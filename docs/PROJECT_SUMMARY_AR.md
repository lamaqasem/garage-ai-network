# Garage AI Network — ملخص المشروع كامل
### كل شي عملناه، كل أمر شغلناه، ليش، وشو بيعمل كل ملف بالمشروع

---

## 1. شو المشروع أصلاً

**Garage AI Network** خدمة Client-Server بتشخّص أعطال السيارات من الصوت. المستخدم برفع
تسجيل صوت، والسيرفر بيشغّل نموذج ذكاء اصطناعي حقيقي مدرّب مسبقًا ويرجّع تشخيص واحد من
تلاتة: **belt**، أو **brake**، أو **sway** — مع نسبة ثقة، وتفصيل شو توقع كل موديل من
التلاتة لحاله.

الموديل (Ensemble) مكوّن من:
- **Traditional ML** — Random Forest مدرّب على 84 خاصية رقمية مستخرجة من الصوت (MFCC،
  zero-crossing rate، spectral centroid/bandwidth، RMS energy).
- **CNN** — شبكة عصبية مدربة على صور Mel-Spectrogram تبع الصوت.
- **Transfer Learning** — موديل **YAMNet** الجاهز من Google بيستخرج تمثيل رقمي (embeddings)
  للصوت، وفوقه مدرب Logistic Regression بسيط.

بندمج نتائج التلاتة بأوزان **(0.0, 0.8, 0.2)**. الدقة المقاسة على بيانات الاختبار:
**macro-F1 = 0.8723** (87.2% دقة، على 133 عينة اختبار).

---

## 2. شو طلب الدكتور، ومقابله شو استخدمنا فعليًا

هاي أهم جدول للمناقشة — احفظيه منيح.

| # | طلب الدكتور الأصلي | شو استخدمنا/عملنا بدالو | الحالة |
|---|---|---|---|
| 1 | Proxmox VE (جهاز قديم أو VM على اللابتوب) | **WSL2** (Windows Subsystem for Linux) — معالج اللابتوب ما بيدعم Nested Virtualization يلي Proxmox محتاجها لما يكون شغال جوا VirtualBox. WSL2 بيشغّل Ubuntu حقيقي مباشرة بدون طبقة hypervisor خالص. | استبدال (مبرر بقيد هاردوير حقيقي) |
| 2 | Ubuntu Server فوق Proxmox | Ubuntu 24.04 شغال مباشرة جوا WSL2 | استبدال (نفس نظام التشغيل، طبقة استضافة مختلفة) |
| 3 | اختيار فكرة مشروع من رابط المودل، ونشرها عن طريق المنصة يلي ذكرها ("كوكاند"/Coolify) | **Coolify** استخدمناها فعليًا بالظبط زي ما طلب — نشرنا تطبيق تشخيص الأعطال عن طريقها من ريبو GitHub | ✅ منفذ بالظبط زي المطلوب |
| 4 | ContainerLab: راوتر + كلاينتس، اختبار الاتصال | بنينا بالظبط هيك: راوتر + كلاينتين على subnet مختلفين، اختبرنا الاتصال بـ ping وtraceroute | ✅ منفذ بالظبط زي المطلوب |
| 5 | تكامل مع WordPress أو نظام تاني | **ما ركّبنا WordPress فعلي**. بدالها بنينا واختبرنا صفحة HTML مستقلة (بورت مختلف تمامًا، بتحاكي موقع خارجي) بتستدعي الـ API مباشرة بنجاح — بيثبت إن آلية التكامل (CORS) شغالة | استبدال / إثبات مبدأ |
| 6 | يوم العرض: يشوف الشبكة ← يربطها بالمشروع ← يجرب التطبيق | مطابق تمامًا: عرض الشبكة، رابط التطبيق، تطبيق شغال فعليًا | ✅ منفذ بالظبط زي المطلوب |

---

## 3. كل الأوامر بالترتيب الزمني الكامل

### المرحلة 1 — إعداد WSL2 (بديل Proxmox)
```powershell
# PowerShell، بصلاحيات Administrator
wsl --install -d Ubuntu-24.04
# ← طلب إعادة تشغيل، وبعدها نفذنا نفس الأمر مرة تانية لإكمال التثبيت
wsl --install -d Ubuntu-24.04
```
**ليش:** بيثبت بيئة Ubuntu 24.04 حقيقية مباشرة على ويندوز، بدون أي VM أو hypervisor.
أول تشغيل طلب اسم مستخدم وباسورد UNIX (منفصلين عن حساب ويندوز).

### المرحلة 2 — تثبيت Docker
```bash
sudo apt update && sudo apt upgrade -y
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
```
```powershell
wsl --shutdown        # من PowerShell، لتفعيل صلاحية المجموعة الجديدة
```
```bash
docker ps              # تأكيد — لازم يشتغل بدون "permission denied"
```
**ليش:** Docker لازم لبناء وتشغيل التطبيق. خطوة الـ `usermod` بتخلي Docker يشتغل
بدون `sudo` كل مرة.

### المرحلة 3 — نقل المشروع لجوا WSL
```bash
cd ~
cp /mnt/c/Users/Yoga/Downloads/garage-ai-network.zip .
sudo apt install unzip -y
unzip garage-ai-network.zip
cd garage-ai-network
```
**ليش:** أقراص ويندوز مرئية جوا WSL تحت `/mnt/c/...`، فبس بننسخ ملف الـ zip ونفكه
متل أي ملف Linux عادي.

### المرحلة 4 — تشغيل التطبيق محليًا (أول تجربة)
```bash
docker compose up --build
```
**ليش:** بيبني صورة Docker (يثبت ffmpeg، مكتبات بايثون، ينسخ الكود وملفات الموديل
المدربة) ويشغّل سيرفر FastAPI. علامة النجاح:
```
INFO:predict:All models loaded successfully.
INFO:app:Models ready. Server is up.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### المرحلة 5 — 🐛 مشكلة حقيقية #1: تعارض نسخة scikit-learn
أول طلب `/predict` رجّع:
```
'LogisticRegression' object has no attribute 'multi_class'
```
السبب الجذري (من سجلات بدء التشغيل): الموديلات اتدربت بنسخة scikit-learn 1.8.0، بينما
`requirements.txt` كان محدد نسخة أقدم 1.5.0.
```bash
sed -i 's/scikit-learn==1.5.0/scikit-learn==1.8.0/' server/requirements.txt
docker compose build --no-cache server
docker compose up
```
**ليش `--no-cache`:** يجبر Docker يعيد تثبيت المكتبة المصححة بدل ما يستخدم نسخة قديمة
محفوظة بالكاش.

### المرحلة 6 — رفع المشروع لـ GitHub
```bash
git init
git add .
git commit -m "Initial deploy"
```
فشل أول مرة بـ "Author identity unknown" ←
```bash
git config --global user.email "you@example.com"
git config --global user.name "Your Name"
git commit -m "Initial deploy"
```
```bash
git remote add origin https://github.com/lamaqasem/garage-ai-network.git
git push -u origin main
```
فشل أول مرة بـ "Password authentication is not supported" (GitHub ما عاد يقبل باسورد
عادي) ← عملنا **Personal Access Token** من github.com/settings/tokens (صلاحية: `repo`)،
وبعدها:
```bash
git push -u origin main
# Username: lamaqasem
# Password: <لصقنا الـ token ghp_... بدل باسورد حقيقي>
```
سهّلنا الموضوع لاحقًا بـ:
```bash
git config --global credential.helper store
```

### المرحلة 7 — تثبيت Coolify
```bash
curl -fsSL https://cdn.coollabs.io/coolify/install.sh | sudo bash
```
**ليش:** Coolify منصة نشر ذاتية الاستضافة تشتغل عن طريق Git — بس بتحتاج Docker، مش
Proxmox تحديدًا. بعدها فتحنا `http://localhost:8000` وسجّلنا حساب أدمن (أول مستخدم
بيصير أدمن تلقائيًا).

### المرحلة 8 — إعداد التطبيق بـ Coolify
عن طريق الواجهة (بدون أوامر):
1. معالج الإعداد الأولي ← **"This Machine"** كسيرفر (نفس الجهاز يلي Coolify شغال عليه).
2. **+New → Public Repository** ← `https://github.com/lamaqasem/garage-ai-network`
3. Build Pack: **Docker Compose**، Branch: `main`
4. Docker Compose Location: `/docker-compose.coolify.yml`

### المرحلة 9 — 🐛 مشكلة حقيقية #2: Coolify قرا ملف الإعدادات الغلط
شاشة الإعدادات طلعت فيها **4** خانات دومين (server، client1، client2، client3) بدل
وحدة بس (server). Coolify كان قرا `docker-compose.yml` المحلي بدل
`docker-compose.coolify.yml`.
**الحل:** أعدنا كتابة المسار الصحيح بخانة **Docker Compose Location**، ودوسنا **Save**،
وبعدها **Reload Compose File** — قسم الـ Domains رجع صحيح لخانة وحدة بس "Domains for
server".

### المرحلة 10 — أول محاولة نشر ← 🐛 مشكلة حقيقية #3: تعارض بورت
دوسنا **Deploy**. فشل بـ:
```
Error response from daemon: failed to set up container networking:
Bind for 0.0.0.0:8080 failed: port is already allocated
```
شخّصناها بـ:
```bash
docker ps -a
```
هاد كشف إنه `coolify-proxy` (Traefik، الـ reverse proxy الداخلي تبع Coolify) شاغل بورت
8080 **بشكل دائم** — مش container قديم عالق، فما نقدر نحرره.
**الحل:** غيّرنا بورت التطبيق نفسه لبورت فاضي:
```bash
nano docker-compose.coolify.yml
# غيّرنا:  ports: - "8080:8000"
# لـ:      ports: - "8081:8000"
git add docker-compose.coolify.yml
git commit -m "Use port 8081 to avoid conflict with Coolify's own Traefik proxy"
git push
```
بعدها دوسنا **Redeploy** بـ Coolify. النتيجة: **Deployment is Finished**، الحالة
**Running**، والتطبيق صار متاح على `http://localhost:8081` — تأكدنا إنه شغال، بنفس
سجلات "All models loaded successfully" يلي شفناها بالتجربة المحلية.

### المرحلة 11 — محاكاة شبكة ContainerLab
```bash
bash -c "$(curl -sL https://get.containerlab.dev)"
cd ~/garage-ai-network/containerlab
sudo containerlab deploy -t topology.yml
```
أول اختبار اتصال فشل بالكامل:
```bash
docker exec -it clab-garage-network-client1 ping -c 3 172.20.2.10
# 100% packet loss
```
التحقيق:
```bash
docker exec clab-garage-network-client1 ip addr   # بس "lo" و"eth0" موجودين — ما في eth1!
```
**محاولة حل 1** — إعادة نشر من الصفر:
```bash
sudo containerlab destroy -t topology.yml
sudo containerlab deploy -t topology.yml
```
هالمرة `eth1` طلعت. حطينا عناوين IP يدويًا (خطوة مقصودة، موثقة بملف `topology.yml`):
```bash
docker exec clab-garage-network-router  ip addr add 172.20.1.1/24  dev eth1
docker exec clab-garage-network-router  ip addr add 172.20.2.1/24  dev eth2
docker exec clab-garage-network-client1 ip addr add 172.20.1.10/24 dev eth1
docker exec clab-garage-network-client2 ip addr add 172.20.2.10/24 dev eth1
```
الـ ping لسا فشل (100% loss). بمراجعة سجل النشر لقينا:

### 🐛 مشكلة حقيقية #4: أوامر الـ routes نفذت قبل تحديد العناوين
```
ERRO Failed to execute command command="ip route add 172.20.2.0/24 via 172.20.1.1"
     node=client1  stderr: Error: Nexthop has invalid gateway.
```
**السبب الجذري:** ContainerLab بينفذ أوامر البدء المحددة (تثبيت برامج، إضافة routes)
**فورًا** بعد إنشاء الـ containers — يعني **قبل** ما خطوة تحديد عناوين الـ IP اليدوية
فوق تصير. عنوان الـ gateway يلي أمر الـ route بيشير له ما كان موجود لسا، فالأمر فشل
بصمت.
**الحل** — ضفنا الـ routes يدويًا، بعد ما صارت العناوين موجودة:
```bash
docker exec clab-garage-network-client1 ip route add 172.20.2.0/24 via 172.20.1.1
docker exec clab-garage-network-client2 ip route add 172.20.1.0/24 via 172.20.2.1
```
**التأكيد:**
```bash
docker exec -it clab-garage-network-client1 ping -c 3 172.20.2.10
# 3 packets transmitted, 3 received, 0% packet loss ✅

docker exec -it clab-garage-network-client1 traceroute 172.20.2.10
# 1  172.20.1.1 (router)
# 2  172.20.2.10 (client2)   ← تأكيد إن الترافيك عم يمر من الراوتر
```

### المرحلة 12 — إثبات تكامل WordPress / CORS
```bash
mkdir ~/wordpress-integration-test
cd ~/wordpress-integration-test
cp /mnt/c/Users/Yoga/Downloads/test-integration.html .
python3 -m http.server 5500
```
فتحنا `http://localhost:5500/test-integration.html` بالمتصفح — صفحة شغالة من بورت
مختلف تمامًا (بتحاكي موقع مستقل زي WordPress)، بدون أي علاقة كود بالمشروع. استدعت
`http://localhost:8000/predict` مباشرة عن طريق `fetch()` ورجّعت تشخيص بنجاح، بدون أي
أخطاء CORS. هاد بيثبت إن أي موقع خارجي يقدر يتكامل مع الـ API بدون أي تعديل عالسيرفر.

---

## 4. كل ملف بالمشروع، وشو بيعمل

```
garage-ai-network/
├── server/
│   ├── app.py                → سيرفر FastAPI. المسارات: GET / (واجهة الويب)،
│   │                            GET /health، POST /predict. CORS مفعّل عشان
│   │                            مواقع خارجية تقدر تستدعيه مباشرة.
│   ├── predict.py             → كل منطق الذكاء الاصطناعي: يحمّل الموديلات الثلاثة
│   │                            مرة وحدة عند بدء التشغيل، يستخرج خصائص الصوت
│   │                            (MFCC، Mel-spectrogram، YAMNet embeddings)، يشغّل
│   │                            كل موديل، يدمجهم بأوزان الـ ensemble، يرجّع
│   │                            التشخيص النهائي.
│   ├── static/index.html      → صفحة رفع الصوت يلي تظهر على http://server:8000/
│   ├── requirements.txt       → مكتبات بايثون المطلوبة (fastapi، tensorflow،
│   │                            librosa، scikit-learn==1.8.0 — النسخة يلي صلحت
│   │                            المشكلة #1).
│   ├── Dockerfile             → بيبني صورة السيرفر: يثبت ffmpeg/libsndfile1،
│   │                            يثبت مكتبات بايثون، ينسخ كود التطبيق + model_data.
│   └── model_data/            → ملفات الموديل المدربة فعليًا:
│         best_traditional_model.pkl، cnn_model.keras، best_transfer_model.pkl،
│         scaler.pkl، label_encoder.pkl، config.pkl، mel_stats.pkl،
│         ensemble_config.pkl
│
├── client/
│   ├── client.py               → سكربت بسيط بيرسل ملف صوت للسيرفر — للاختبار
│   │                              المحلي متعدد الأجهزة بس، مش جزء من التطبيق المنشور.
│   ├── requirements.txt، Dockerfile، sample_sounds/
│
├── containerlab/
│   ├── topology.yml            → ★ عرض الشبكة يلي طلبه الدكتور: راوتر + client1 +
│   │                              client2 على subnet مختلفين. منفصل تمامًا عن
│   │                              تطبيق الذكاء الاصطناعي.
│   ├── topology-app-demo.yml   → بونص اختياري: يشغّل تطبيق الـ AI نفسه جوا
│   │                              ContainerLab بدل Coolify. مش مطلوب.
│   └── README.md                → كيف تنشري/تختبري/توقفي شبكة الـ topology.
│
├── integration/
│   └── wordpress-integration.md → شرح كامل + كود شغال (Custom HTML block و
│                                   WordPress plugin كامل بشورت كود) لدمج أداة
│                                   التشخيص بموقع WordPress.
│
├── docker-compose.yml           → للاختبار المحلي بس: السيرفر + 3 containers
│                                   عملاء مع بعض، لتجربة سلوك عدة أجهزة.
├── docker-compose.coolify.yml   → ★ الملف يلي Coolify فعليًا بينشره: بس السيرفر،
│                                   البورت محوّل لـ 8081 (بعد حل المشكلة #3) بدل
│                                   8080.
└── README.md                     → توثيق المشروع الكامل والدليل خطوة بخطوة.
```

**ملف إضافي انعمل برا المشروع الرئيسي** (لإثبات التكامل):
`test-integration.html` — صفحة تجربة احترافية مستقلة، فيها موجة صوتية متحركة، رفع
ملفات بالسحب والإفلات، ومقياس ثقة حي، انبنت خصيصًا لإثبات إن التكامل عبر origin مختلف
شغال، وشغّلناها من بورت مختلف تمامًا عن التطبيق نفسه.

---

## 5. الملفات النهائية يلي جهزناها للتسليم

| الملف | شو هو |
|---|---|
| `garage-ai-network.zip` | كود المشروع كامل |
| `Garage_AI_Network_Report.docx` | التقرير الكامل المكتوب (18 صفحة) — البنية، موديل الذكاء الاصطناعي، كل مشكلة واجهناها بسكرين شوتات حقيقية، النتائج |
| `Garage_AI_Network_Deployment.pptx` | عرض بوربوينت (16 سلايد) — نفس الرحلة، بصريًا، بسكرين شوتات حقيقية لكل خطوة وكل مشكلة |
| `test-integration.html` | صفحة إثبات التكامل المستقلة |

---

## 6. النسخة المختصرة بفقرة وحدة (لو بدك تراجعي بسرعة)

بنينا موديل ذكاء اصطناعي (Random Forest + CNN + YAMNet transfer learning) بيشخّص
أعطال السيارات من الصوت بدقة 87.23% macro-F1، لفّيناه بسيرفر FastAPI، وحطيناه بـ
Docker. بما إنه اللابتوب ما قدر يشغّل Proxmox (ما بيدعم Nested Virtualization)،
استخدمنا WSL2 كبديل مكافئ لبيئة Linux. شغّلنا التطبيق محليًا بـ Docker Compose،
وبعدها نشرناه فعليًا عن طريق Coolify من ريبو GitHub — واجهنا وحلينا تلاتة مشاكل
حقيقية بالطريق (تعارض نسخة scikit-learn، Coolify قاري ملف إعدادات غلط، وتعارض بورت
مع الـ proxy الداخلي تبع Coolify نفسه). منفصلين، بنينا وصلحنا شبكة ContainerLab
(راوتر + كلاينتين)، وصلحنا مشكلة ترتيب إضافة الـ routes قبل ما نوصل لاتصال مؤكد
بصفر packet loss. وأخيرًا، أثبتنا إمكانية التكامل مع WordPress/أنظمة خارجية عن طريق
استدعاء الـ API بنجاح من origin منفصل تمامًا، بفضل تفعيل CORS بالسيرفر.
