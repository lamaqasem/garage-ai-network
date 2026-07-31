# containerlab/ — جزئية النتورك (مطلوبة من الدكتور)

هاد الجزء منفصل عن الـ AI app. هون بس بنبني شبكة بسيطة تحاكي الواقع (راوتر + كلاينتس)
ونختبر الاتصال بينهن، زي ما طلب الدكتور بالضبط.

## المتطلبات
داخل Ubuntu Server (جوا Proxmox):
```bash
# Docker (إذا مو مثبت أصلاً)
curl -fsSL https://get.docker.com | sh

# ContainerLab
bash -c "$(curl -sL https://get.containerlab.dev)"
```

## التشغيل
```bash
cd garage-ai-network/containerlab
sudo containerlab deploy -t topology.yml
```

بيطلعلك جدول فيه أسماء الـ containers (router, client1, client2) وعناوين الـ IP
تبع كل واحد على شبكة الإدارة (management network).

## تثبيت عناوين IP يدويًا (مرة وحدة بعد كل deploy)
```bash
docker exec clab-garage-network-router  ip addr add 172.20.1.1/24  dev eth1
docker exec clab-garage-network-router  ip addr add 172.20.2.1/24  dev eth2
docker exec clab-garage-network-client1 ip addr add 172.20.1.10/24 dev eth1
docker exec clab-garage-network-client2 ip addr add 172.20.2.10/24 dev eth1
```

## اختبار الاتصال
```bash
# client1 يحكي مع client2 عن طريق الراوتر
docker exec -it clab-garage-network-client1 ping -c 3 172.20.2.10

# والعكس
docker exec -it clab-garage-network-client2 ping -c 3 172.20.1.10

# تأكيد إن الترافيك فعلاً عم يمر من الراوتر (traceroute لازم يوريك hop وحدة بالنص)
docker exec -it clab-garage-network-client1 traceroute 172.20.2.10
```

لو الـ ping نجح والـ traceroute طلع فيه hop عبر الراوتر، هاد كافي لإثبات إن الشبكة شغالة
ومصممة صح (client → router → client)، وهاد بالضبط اللي الدكتور طلبه لجزئية النتورك.

## الإيقاف
```bash
sudo containerlab destroy -t topology.yml
```

## ملاحظة
في ملف تاني بنفس المجلد اسمه `topology-app-demo.yml` — هاد بونص/اختياري بس، بيشغل
تطبيق تشخيص الأعطال نفسه جوا containerlab (server + 3 clients) بدل Coolify. مش مطلوب
من الدكتور، بس تركناه لو حبيت تجرب تشغيل الابلكيشن بطريقة تانية.
