# garage-ai-network

تطبيق تشخيص أعطال السيارات من الصوت (belt / brake / sway) — نموذج AI حقيقي (ensemble
من 3 موديلات) من مشروع car_test، منشور كخدمة ويب، بالإضافة لعرض شبكي (ContainerLab)
منفصل، وتكامل اختياري مع WordPress. البنية معدّلة حسب متطلبات الدكتور بالضبط.

---

## البنية المطلوبة من الدكتور (بالترتيب)

1. **Proxmox** — على جهاز قديم أو VM على اللابتوب.
2. **Ubuntu Server** (أو أي سيرفر) فوق الـ Proxmox.
3. **اختيار فكرة مشروع** من رابط المودل، ونشرها على سيرفرك (Deploy) — عندنا: تطبيق
   تشخيص الأعطال (هاد الريبو).
4. **ContainerLab** — تصميم شبكة (راوتر + كلاينتس) واختبار الاتصال بينهن. **منفصل**
   تمامًا عن تطبيق الـ AI.
5. **Integration** مع WordPress (أو أي نظام تاني) — هيناقشه الدكتور معك أكتر.
6. **العرض**: الدكتور رح يشوف الشبكة (#4)، وبعدين يربطها بمشروع الابلكيشن (#3)،
   وبعدين يجرب الابلكيشن فعليًا (يرفع صوت ويشوف النتيجة).

> ⚠️ ملاحظة: ما قدرت أفتح رابط "المودل"/المنصة اللي معطينا ياها الدكتور (ما عندي وصول
> لأي رابط خاص بجامعتك)، فالخطوات تحت مكتوبة بافتراض إنها منصة نشر Git-based زي
> **Coolify** (الأشهر بهاد النوع من المشاريع، وبتشتغل بنفس المنطق: تربط ريبو Git،
> وبتعمل Deploy تلقائي من Dockerfile/docker-compose). إذا اسم المنصة يلي قصدتيه
> ("كوكاند") شي تاني (زي CapRover أو Dokploy أو Portainer)، قوليلي بالضبط شو هو
> والرابط لو ممكن، وبعدّل الخطوات بالضبط عليه — المنطق العام ما بيتغير كتير.

---

## بنية الريبو (بعد التعديل)

```
garage-ai-network/
├── server/                          ← الابلكيشن الفعلي (هاد يلي بينشر عبر Coolify)
│   ├── app.py                       ← FastAPI: /predict + صفحة تجربة على /
│   ├── predict.py                   ← تحميل الموديلات الثلاثة + الدمج (ensemble)
│   ├── static/index.html            ← صفحة بسيطة لرفع صوت وعرض النتيجة (للعرض على الدكتور)
│   ├── requirements.txt
│   ├── Dockerfile
│   └── model_data/                  ← ملفات الموديل المدربة (.pkl / .keras)
│
├── client/                          ← اختياري، لاختبار الإرسال من أكتر من جهاز محليًا
│   ├── client.py
│   ├── requirements.txt
│   └── Dockerfile
│
├── containerlab/
│   ├── topology.yml                 ← ★ هاد المطلوب من الدكتور: راوتر + كلاينتس (شبكة بس)
│   ├── topology-app-demo.yml        ← بونص اختياري: يشغل الابلكيشن نفسه جوا containerlab
│   └── README.md                    ← شرح التشغيل والاختبار
│
├── integration/
│   └── wordpress-integration.md     ← شرح + كود لدمج التطبيق مع WordPress
│
├── docker-compose.yml               ← اختبار محلي (server + 3 clients)
├── docker-compose.coolify.yml       ← ★ هاد يلي تأشّري عليه بمنصة النشر (server بس)
└── README.md
```

---

## الخطوات الكاملة من الصفر

### المرحلة 1: Proxmox

**الخيار أ (الأفضل — جهاز قديم عادي):**
حمّل Proxmox VE ISO من موقعهم الرسمي وثبته bare-metal على أي جهاز قديم متوفر عندك.
هيك بتتفادي مشكلة الـ Nested Virtualization نهائيًا، وبتحصل أداء أفضل بكثير من VM
جوا VM.

**الخيار ب (VM على اللابتوب — إذا ما في جهاز قديم):**
زي ما عملتي قبل (VirtualBox + Proxmox VE ISO). بس خليكي منتبهة: بما إن جهازك ما بيدعم
Nested Virtualization، **لا تحاولي تعملي Ubuntu Server كـ VM كامل جوا Proxmox** —
هاد يلي وقّعك بمشكلة الـ "Booting from Hard Disk" المعلّقة قبل. بدل هيك استخدمي
**LXC Container** (المرحلة 2 تحت) — ما بيحتاج Nested Virtualization إطلاقًا لأنه
بيشارك kernel الجهاز المضيف مباشرة.

### المرحلة 2: Ubuntu Server (كـ LXC Container إذا ماشية بالخيار ب)

من واجهة Proxmox:
1. Datacenter → (السيرفر تبعك) → **Create CT** (مو Create VM).
2. حمّل template جاهز: **local → CT Templates → Templates** → دور على
   `ubuntu-24.04-standard` ونزّله.
3. أنشئ الـ container:
   - Hostname: `garage-server`
   - Disk: 20GB+
   - CPU: 2 cores
   - RAM: 2GB+
   - Network: Bridge (vmbr0), DHCP أو IP ثابت
   - **مهم جدًا**: بعد ما ينعمل الـ container، من `Options` فعّلي:
     - `Features` → ✅ `Nesting` (لازم عشان Docker يشتغل جوا LXC)
     - وخليه **Privileged Container** (مو Unprivileged) لأنه Docker جوا LXC بيحتاج صلاحيات أعلى
4. شغّلي الـ container وافتحي الـ Console، وسجلي دخول.

### المرحلة 3: Docker + منصة النشر (Coolify)

جوا الـ Ubuntu Server (VM أو LXC):
```bash
# تحديث النظام
apt update && apt upgrade -y

# تثبيت Docker
curl -fsSL https://get.docker.com | sh

# تثبيت Coolify (أو المنصة يلي حددها الدكتور بنفس الطريقة عادة: سكربت واحد)
curl -fsSL https://cdn.coollabs.io/coolify/install.sh | bash
```
بعد التثبيت، Coolify بيفتحلك واجهة ويب (عادة على البورت 8000) تسجلي منها دخول وتربطي
حساب Git (GitHub/GitLab) فيها.

### المرحلة 4: رفع المشروع ونشره (Deploy)

1. ارفعي مجلد `garage-ai-network` كامل لريبو Git خاص فيكي (GitHub مثلاً):
   ```bash
   cd garage-ai-network
   git init
   git add .
   git commit -m "Garage AI Network - initial deploy"
   git remote add origin https://github.com/YOUR_USERNAME/garage-ai-network.git
   git push -u origin main
   ```
2. من واجهة Coolify: **New Resource → Docker Compose (or Application) → اربطي الريبو**.
3. حددي إن ملف الـ compose المستخدم هو `docker-compose.coolify.yml` (فيه بس السيرفر،
   جاهز للنشر — شوفي الملف نفسه لتفهمي ليش مختلف عن docker-compose.yml العادي).
4. اضغطي **Deploy**. أول Build رح ياخد وقت (تحميل tensorflow + نموذج YAMNet من
   الإنترنت أول مرة)، بعدها بيصير أسرع لأنه محفوظ بالـ volume.
5. لما يخلص، افتحي `http://SERVER_IP:8000` بالمتصفح — لازم تطلعلك صفحة رفع صوت
   بسيطة (`server/static/index.html`)، وهاد بالضبط يلي الدكتور رح "يجرب الابلكيشن" فيه.

### المرحلة 5: ContainerLab (جزئية النتورك — منفصلة تمامًا)

هاد الجزء **ما إله علاقة بتطبيق الـ AI** — بس عرض لمهارة بناء شبكة. راجعي
`containerlab/README.md` للتفاصيل الكاملة، بس بالمختصر:

```bash
bash -c "$(curl -sL https://get.containerlab.dev)"
cd garage-ai-network/containerlab
sudo containerlab deploy -t topology.yml
```

هاد بينشئ: `client1 ⟷ router ⟷ client2`، وبتختبري الاتصال بـ:
```bash
docker exec -it clab-garage-network-client1 ping -c 3 172.20.2.10
```

### المرحلة 6: Integration مع WordPress

راجعي `integration/wordpress-integration.md` — فيها مثال شغال (Custom HTML block أو
WordPress plugin كامل بكود PHP) يستدعي `/predict` مباشرة من صفحة WordPress. الدكتور
رح يناقش تفاصيل أكتر بهاد الموضوع، فخليها جاهزة كنقطة بداية.

### المرحلة 7: يوم العرض

الترتيب المتوقع من كلام الدكتور:
1. بيشوف شبكة الـ ContainerLab (راوتر + كلاينتس، ping شغال).
2. بيربطها بمشروع الابلكيشن (يعني تفهيمه إن هاد المشروع منشور على نفس السيرفر،
   بس النشر نفسه صار عن طريق Coolify مو عن طريق containerlab).
3. بيجرب الابلكيشن: يفتح `http://SERVER_IP:8000`، يرفع ملف صوت، ويشوف النتيجة.

---

## ملاحظة تقنية مهمة عن الموديل

الـ ensemble المستخدم: Traditional ML (وزن 0.0) + CNN (وزن 0.8) + Transfer Learning/
YAMNet (وزن 0.2) → **Macro-F1 = 0.8723** على بيانات الاختبار. باراميترات استخراج
الخصائص (n_mfcc=40, n_mels=128, hop_length=512, target_sr=22050, target_duration=5s)
مأخوذة من config.pkl وfeatures.csv الأصليين. بعض التفاصيل الدقيقة غير الموثقة بالملفات
(زي n_fft) استخدمنا فيها القيم الافتراضية الشائعة — قارنيها مع نوتبوك التدريب الأصلي
(car_test) قبل العرض النهائي للتأكد من التطابق 100%.

## المراحل الجاية / اللي لسا محتاجة تتأكدي منها
- [ ] تأكيد اسم ورابط منصة النشر الفعلية يلي حددها الدكتور (Coolify أو غيرها) وتعديل
      الخطوات لو الاسم مختلف
- [ ] رفع الريبو فعليًا لـ GitHub/GitLab
- [ ] تنفيذ المراحل 1-4 فعليًا على السيرفر
- [ ] تشغيل واختبار topology.yml (الشبكة)
- [ ] تنفيذ integration مع WordPress حسب توجيه الدكتور
- [ ] مراجعة predict.py مقابل نوتبوك التدريب الأصلي (دقة الـ feature extraction)
