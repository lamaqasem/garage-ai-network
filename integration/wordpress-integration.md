# Integration مع WordPress

الدكتور قال رح يناقش هاد الموضوع معك أكتر، بس هاي نقطة بداية جاهزة تقدر تعرضها أو
تبني عليها.

الفكرة: سيرفر الـ AI (اللي منشور عن طريق Coolify) عندو endpoint واحد بس مهم:
```
POST http://YOUR_SERVER:8000/predict   (multipart/form-data, field name: file)
```
فأي نظام تاني (WordPress، تطبيق موبايل، صفحة HTML عادية...) يقدر يناديه مباشرة عن
طريق fetch/AJAX عادي، لأنه الـ CORS مفتوح على السيرفر (`allow_origins=["*"]`).

## أسهل طريقة (بدون أي plugin, بس Custom HTML block)
بالـ WordPress، ضيف صفحة جديدة → Custom HTML block → الصق فيه نفس محتوى
`server/static/index.html` (بالضبط نفس الكود)، بس غيّر رابط الـ fetch من `/predict`
لعنوان السيرفر الكامل تبعك:
```js
const res = await fetch('http://YOUR_SERVER_IP:8000/predict', { method: 'POST', body: formData });
```
هيك أي زائر لموقع الـ WordPress يقدر يرفع صوت ويشوف التشخيص مباشرة من نفس الصفحة.

## طريقة أرقى (Shortcode حقيقي - عن طريق plugin بسيط)
لو الدكتور بدو "Integration حقيقي" مو بس iframe/HTML، ينعمل plugin صغير:

```php
<?php
/**
 * Plugin Name: Garage AI Diagnosis
 * Description: Shortcode [garage_ai_diagnosis] يعرض نموذج رفع صوت ويحلل العطل عن طريق سيرفر الـ AI.
 */

function garage_ai_diagnosis_shortcode() {
    $server_url = 'http://YOUR_SERVER_IP:8000/predict'; // عدّل هون
    ob_start();
    ?>
    <div id="garage-ai-widget">
        <input type="file" id="garage-ai-file" accept="audio/*">
        <button onclick="garageAiSend()">حلل الصوت</button>
        <pre id="garage-ai-result"></pre>
    </div>
    <script>
    async function garageAiSend() {
        const input = document.getElementById('garage-ai-file');
        const resultEl = document.getElementById('garage-ai-result');
        if (!input.files.length) { resultEl.textContent = 'اختر ملف أول.'; return; }

        const formData = new FormData();
        formData.append('file', input.files[0]);
        resultEl.textContent = 'جاري التحليل...';

        try {
            const res = await fetch('<?php echo esc_js($server_url); ?>', { method: 'POST', body: formData });
            const data = await res.json();
            resultEl.textContent = JSON.stringify(data, null, 2);
        } catch (e) {
            resultEl.textContent = 'خطأ بالاتصال: ' + e;
        }
    }
    </script>
    <?php
    return ob_get_clean();
}
add_shortcode('garage_ai_diagnosis', 'garage_ai_diagnosis_shortcode');
```

خطوات التركيب:
1. حط هاد الكود بملف جديد اسمه `garage-ai-diagnosis.php` جوا
   `wp-content/plugins/garage-ai-diagnosis/`.
2. من لوحة تحكم WordPress → Plugins → فعّل "Garage AI Diagnosis".
3. بأي صفحة أو مقالة، ضيف `[garage_ai_diagnosis]` وبيظهر النموذج مباشرة.

## طريقة بديلة (لو الدكتور قصد integration من جهة السيرفر مو الواجهة)
ممكن كمان تعمل WordPress REST API endpoint خاص فيك (بـ PHP) يستقبل الطلب من
WordPress، ويعمل forward للسيرفر تبعك (server-to-server بدل من المتصفح مباشرة) —
هاد بيفيد لو الدكتور بده يشوف "تكامل بين نظامين" حرفيًا مو بس واجهة استخدام.
لو حاب هاد الخيار، قلي وبكتبلك الكود.
