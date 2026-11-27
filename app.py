# -*- coding: utf-8 -*-
"""
بوت تليجرام — مساعد عمرو الذكي (@AmrSmart2026Bot)
رد فوري لحظيًا عن طريق Webhook (مش Polling كل دقيقة)

============================================================
طريقة التشغيل على Render المجاني — خطوة بخطوة
============================================================
1) ارفع الملف ده على GitHub باسم:  app.py
2) اعمل ملف تاني جنبه اسمه:  requirements.txt
   وحط فيه السطور دي بالظبط:
       flask
       requests
       gunicorn
3) على موقع render.com اعمل New > Web Service
   واربطه بمستودع GitHub بتاعك.
4) إعدادات الخدمة:
       Build Command:  pip install -r requirements.txt
       Start Command:  gunicorn app:app
5) في صفحة Environment ضيف المتغيرات دي (متحطش القيم في الكود):
       BOT_TOKEN        = توكن البوت من BotFather
       OPENAI_API_KEY   = مفتاح OpenAI (اختياري لكنه لازم
                          عشان البوت يجاوب على أي سؤال)
       DEVELOPER_USERNAME = amr_adel_90
6) بعد ما الخدمة تشتغل، Render هيديك رابط زي:
       https://your-service.onrender.com
   افتح الرابط ده في المتصفح مرة واحدة:
       https://your-service.onrender.com/set-webhook
   هتلاقي رسالة: webhook set — وكده البوت بقى يرد على طول.

ملحوظة أمان: التوكن ومفتاح OpenAI يتحطوا في Environment
Variables بس، أوعى تكتبهم جوه الكود أو تبعتهم في الشات.
التوكن اللي ظهر في الشات قبل كده اعتبره مكشوف، والأفضل
تجدده من BotFather بأمر /revoke وتستخدم الجديد هنا.

بديل محلي للتجربة: شغّل الملف بـ python app.py
============================================================
"""

import os
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
DEVELOPER_USERNAME = os.environ.get(
    "DEVELOPER_USERNAME", "amr_adel_90"
)
DEVELOPER_URL = f"https://t.me/{DEVELOPER_USERNAME}"

TELEGRAM_API = f"https://api.telegram.org/bot{BOT_TOKEN}"
OPENAI_URL = "https://api.openai.com/v1/chat/completions"
MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

SYSTEM_PROMPT = (
    "أنت مساعد عمرو الذكي، بوت تليجرام بيجاوب على أي سؤال "
    "بالعربي البسيط وبشكل مفيد ومختصر. لو حد سأل عن المطور "
    f"قوله يتواصل مع @{DEVELOPER_USERNAME}."
)


def tg(method, **payload):
    """استدعاء أي طريقة في Telegram Bot API."""
    if not BOT_TOKEN:
        app.logger.error("BOT_TOKEN is not set")
        return {}
    try:
        r = requests.post(
            f"{TELEGRAM_API}/{method}", json=payload, timeout=15
        )
        return r.json()
    except requests.RequestException as exc:
        app.logger.error("Telegram API error: %s", exc)
        return {}


def send_message(chat_id, text, with_dev_button=False):
    payload = {"chat_id": chat_id, "text": text}
    if with_dev_button:
        payload["reply_markup"] = {
            "inline_keyboard": [[
                {
                    "text": "تواصل مع المطور",
                    "url": DEVELOPER_URL,
                }
            ]]
        }
    return tg("sendMessage", **payload)


def send_typing(chat_id):
    return tg("sendChatAction", chat_id=chat_id, action="typing")


def ask_ai(user_text):
    """سؤال الذكاء الاصطناعي. من غير مفتاح بيرجع رسالة توضيحية."""
    if not OPENAI_API_KEY:
        return (
            "أنا شغال دلوقتي، بس إجابات الأسئلة العامة محتاجة "
            "مفتاح ذكاء اصطناعي (OPENAI_API_KEY) يتحط في إعدادات "
            "السيرفر. للتواصل مع المطور: "
            f"@{DEVELOPER_USERNAME}"
        )
    try:
        r = requests.post(
            OPENAI_URL,
            headers={
                "Authorization": f"Bearer {OPENAI_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": MODEL,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_text},
                ],
            },
            timeout=45,
        )
        data = r.json()
        return data["choices"][0]["message"]["content"].strip()
    except Exception as exc:  # شبكة / مفتاح / حد استخدام
        app.logger.error("OpenAI error: %s", exc)
        return (
            "حصلت مشكلة مؤقتة وأنا بجاوب، جرب تاني بعد شوية. "
            f"لو المشكلة فضلت، كلم المطور @{DEVELOPER_USERNAME}."
        )


def handle_message(chat_id, text):
    text = (text or "").strip()

    if text in ("/start", "/help"):
        send_message(
            chat_id,
            "أهلًا بيك في مساعد عمرو الذكي.\n"
            "ابعتلي أي سؤال وهرد عليك على طول.\n\n"
            f"للتواصل مع المطور: @{DEVELOPER_USERNAME}",
            with_dev_button=True,
        )
        return

    lowered = text.lower()
    if any(w in lowered for w in (
        "مطور", "تواصل", "developer", "contact", "صاحب البوت",
    )):
        send_message(
            chat_id,
            f"للتواصل مع المطور: @{DEVELOPER_USERNAME}",
            with_dev_button=True,
        )
        return

    if not text:
        send_message(chat_id, "ابعتلي سؤالك كتابة وهرد عليك على طول.")
        return

    send_typing(chat_id)
    send_message(chat_id, ask_ai(text))


@app.route("/", methods=["GET"])
def health():
    return jsonify({
        "ok": True,
        "bot": "AmrSmart2026Bot",
        "mode": "webhook - instant reply",
        "developer": f"@{DEVELOPER_USERNAME}",
        "ai_configured": bool(OPENAI_API_KEY),
        "token_configured": bool(BOT_TOKEN),
    })


@app.route("/webhook", methods=["POST"])
def webhook():
    """تليجرام بيبعت كل رسالة هنا لحظيًا — فالرد بيكون فوري."""
    update = request.get_json(silent=True) or {}
    message = update.get("message") or update.get("edited_message") or {}
    chat = message.get("chat") or {}
    chat_id = chat.get("id")
    if chat_id is not None:
        handle_message(chat_id, message.get("text", ""))
    return jsonify({"ok": True})


@app.route("/set-webhook", methods=["GET"])
def set_webhook():
    """افتح الرابط ده مرة واحدة بعد النشر لربط الويبهوك."""
    base = (
        os.environ.get("WEBHOOK_URL")
        or os.environ.get("RENDER_EXTERNAL_URL")
        or request.url_root.rstrip("/")
    )
    url = f"{base}/webhook"
    result = tg("setWebhook", url=url, drop_pending_updates=True)
    return jsonify({"webhook_url": url, "telegram": result})


@app.route("/delete-webhook", methods=["GET"])
def delete_webhook():
    return jsonify({"telegram": tg("deleteWebhook")})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "10000"))
    app.run(host="0.0.0.0", port=port)
