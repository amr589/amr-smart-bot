import os
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

# ---------------------------------------------------------
# ملاحظات مهمة:
# - البوت بيتواصل مع تليجرام عن طريق Webhook (مش Polling) عشان
#   الرد يكون فوري لحظة ما الرسالة توصل.
# - النموذج المستخدم هو Gemini (من Google AI Studio).
# - كل الأسرار (التوكنات والمفاتيح) بتتقرا من متغيرات البيئة فقط،
#   ومفيش أي قيمة سرية مكتوبة في الكود.
# ---------------------------------------------------------

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
DEVELOPER_USERNAME = os.environ.get("DEVELOPER_USERNAME", "amr_adel_90")

TELEGRAM_API = "https://api.telegram.org"

WEBHOOK_URL = os.environ.get("WEBHOOK_URL", "")

START_TEXT = (
    "أهلاً بيك! 👋\n"
    "أنا AmrSmart Bot، بوت ذكاء اصطناعي سريع بيرد عليك فورًا.\n\n"
    "ابعت أي سؤال أو كلام، وهرد عليك بالذكاء الاصطناعي.\n\n"
    "الأوامر:\n"
    "/help - عرض الأوامر\n"
    "/developer - معلومات المطوّر\n"
    "/about - نبذة عن البوت\n"
    "/ping - للتأكد إن البوت شغال"
)

HELP_TEXT = (
    "الأوامر المتاحة:\n"
    "/start - ترحيب وشرح البوت\n"
    "/help - عرض الأوامر المتاحة\n"
    "/developer - معلومات المطوّر\n"
    "/about - نبذة عن البوت\n"
    "/ping - للتأكد إن البوت شغال\n"
    "/mode - عرض وضع التشغيل الحالي\n\n"
    "أو ابعت أي سؤال أو كلام عادي، وهرد عليك بالذكاء الاصطناعي. 🤖"
)

DEVELOPER_TEXT = (
    "المطوّر: عمرو عادل\n"
    "المعرّف: @amr_adel_90\n"
    "البوت: @AmrSmart2026Bot"
)

ABOUT_TEXT = (
    "أنا AmrSmart Bot، بوت ذكاء اصطناعي سريع بيشتغل بنظام Webhook "
    "عشان يرد عليك فورًا لحظة ما تبعت رسالتك. جرّب تسألني أي حاجة!"
)

MODEL = os.environ.get("OPENAI_MODEL", "gemini-3.5-flash")
OPENAI_URL = os.environ.get(
    "OPENAI_URL", "https://generativelanguage.googleapis.com/v1beta/openai"
)


def tg(method, **params):
    """Telegram API call. Returns the parsed JSON ({} on failure)."""
    if not BOT_TOKEN:
        print(f"[Telegram] BOT_TOKEN is not set; skipping {method}", flush=True)
        return {}
    try:
        resp = requests.post(
            f"{TELEGRAM_API}/bot{BOT_TOKEN}/{method}",
            json=params,
            timeout=15,
        )
        resp.raise_for_status()
        return resp.json()
    except Exception as exc:
        print(f"[Telegram API error] {exc}", flush=True)
        return {}


def send_message(chat_id, text):
    """Send a message to a chat."""
    return tg("sendMessage", chat_id=chat_id, text=text)


def send_chat_action(chat_id):
    """Send a 'typing...' action."""
    try:
        tg("sendChatAction", chat_id=chat_id, action="typing")
        return True
    except Exception:
        return True


def send_typing(chat_id):
    try:
        send_chat_action(chat_id)
    except Exception:
        pass


def build_keyboard():
    return {
        "keyboard": [
            [{"text": "/help"}, {"text": "/developer"}],
            [{"text": "/about"}, {"text": "/ping"}],
        ],
        "resize_keyboard": True,
        "one_time_keyboard": False,
    }


SYSTEM_PROMPT = (
    "أنت مساعد ذكي اسمه AmrSmart Bot. رد باللغة العربية دايمًا وبأسلوب ودود "
    "وواضح، وجاوب بإجابات مختصرة ومفيدة. لو السؤال بالإنجليزي، رد بالإنجليزي "
    "بنفس الأسلوب."
)


def ask_ai(user_text):
    """Ask Gemini (native generateContent endpoint) and return its reply."""
    if not OPENAI_API_KEY:
        return "الذكاء الاصطناعي مش مظبوط حاليًا (المفتاح مش موجود)."

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
        f"?key={OPENAI_API_KEY}"
    )

    payload = {
        "contents": [{"parts": [{"text": SYSTEM_PROMPT + "\n\n" + user_text}]}],
        "generationConfig": {
            "temperature": 0.7,
            "maxOutputTokens": 1000,
        },
    }

    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": OPENAI_API_KEY,
    }

    data = None
    resp = None
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=60)
        resp.raise_for_status()
        data = resp.json()

        # Gemini native format: candidates[0].content.parts[].text
        # OpenAI-compatible fallback: choices[0].message.content
        text = ""
        candidates = data.get("candidates") if isinstance(data, dict) else None
        if isinstance(candidates, list):
            for cand in candidates:
                if not isinstance(cand, dict):
                    continue
                content = cand.get("content")
                if isinstance(content, dict):
                    parts = content.get("parts")
                    if isinstance(parts, list):
                        texts = [
                            part.get("text")
                            for part in parts
                            if isinstance(part, dict)
                            and isinstance(part.get("text"), str)
                            and part.get("text").strip()
                        ]
                        if texts:
                            text = "\n".join(texts).strip()
                            break
        if not text:
            choices = data.get("choices") if isinstance(data, dict) else None
            if isinstance(choices, list) and choices:
                first = choices[0]
                if isinstance(first, dict):
                    message = first.get("message")
                    if isinstance(message, dict):
                        content = message.get("content")
                        if isinstance(content, str) and content.strip():
                            text = content.strip()
                        elif isinstance(content, list):
                            text = "\n".join(
                                str(p.get("text", ""))
                                for p in content
                                if isinstance(p, dict) and p.get("text")
                            ).strip()
        if not text:
            err = data.get("error") if isinstance(data, dict) else None
            if isinstance(err, dict):
                print(
                    f"[Gemini] unexpected response shape: type={type(data).__name__} "
                    f"keys={list(data.keys()) if isinstance(data, dict) else 'n/a'} "
                    f"error={err}",
                    flush=True,
                )
            else:
                print(
                    f"[Gemini] unexpected response shape: type={type(data).__name__} "
                    f"keys={list(data.keys()) if isinstance(data, dict) else 'n/a'} "
                    f"data={str(data)[:500]}",
                    flush=True,
                )
            return "عذرًا، حصل خطأ مؤقت في الذكاء الاصطناعي، جرّب تاني بعد شوية."
    except Exception as exc:
        print(f"[Gemini ERROR] {type(exc).__name__}: {exc}", flush=True)
        if resp is not None and getattr(resp, "text", ""):
            print(f"[Gemini ERROR] response body: {resp.text[:500]}", flush=True)
        return "عذرًا، حصل خطأ مؤقت في الذكاء الاصطناعي، جرّب تاني بعد شوية."
    return text


def set_webhook():
    """Set Telegram webhook to WEBHOOK_URL/webhook."""
    if not BOT_TOKEN:
        print("[set_webhook] BOT_TOKEN is not set", flush=True)
        return {}
    if not WEBHOOK_URL:
        print("[set_webhook] WEBHOOK_URL is not set", flush=True)
        return {}
    url = f"{WEBHOOK_URL.rstrip('/')}/webhook"
    result = tg("setWebhook", url=url, drop_pending_updates=True)
    print(f"[set_webhook] {url} -> {result}", flush=True)
    return result


if WEBHOOK_URL:
    try:
        set_webhook()
    except Exception as e:
        print(f"[Init] set_webhook failed: {e}", flush=True)


def handle_message(chat_id, text):
    text = (text or "").strip()
    if not text:
        return
    if text.startswith("/start"):
        send_message(chat_id, START_TEXT)
        return
    if text == "/help":
        send_message(chat_id, HELP_TEXT)
        return
    if text.startswith("/developer"):
        send_message(chat_id, DEVELOPER_TEXT)
        return
    if text in ("من المطور؟", "مين المطور؟", "المطور", "المطور؟"):
        send_message(chat_id, DEVELOPER_TEXT)
        return
    if text == "/about":
        send_message(chat_id, ABOUT_TEXT)
        return
    if text == "/ping":
        send_message(chat_id, "بونج! البوت شغال والذكاء الاصطناعي متصل. 🚀")
        return
    if text == "/mode":
        send_message(chat_id, "الوضع الحالي: webhook - instant reply (الرد فوري لحظة وصول الرسالة).")
        return
    if text in ("السلام عليكم", "السلام عليكم ورحمة الله", "سلام", "مرحبا", "مرحبًا", "أهلاً", "اهلا", "هلا", "hi", "hello", "hey"):
        send_message(chat_id, "وعليكم السلام ورحمة الله وبركاته! 👋\nأهلاً بيك، أنا AmrSmart Bot. ابعت سؤالك أو أي كلام، وهرد عليك بالذكاء الاصطناعي.")
        return
    # أي كلام تاني يروح للذكاء الاصطناعي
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
def set_webhook_route():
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


@app.route("/api/index", methods=["GET", "POST"])
def vercel_entry():
    """Fallback entrypoint for Vercel: every request is rewritten to
    /api/index, so Flask sees exactly this path when the WSGI
    middleware above did not restore the original one. Dispatch on
    the original path carried in the __path query parameter
    (set by vercel.json) instead of relying on PATH_INFO."""
    original = request.args.get("__path", "/")
    if request.method == "POST":
        if original == "/webhook":
            update = request.get_json(silent=True) or {}
            message = update.get("message") or update.get("edited_message") or {}
            chat = message.get("chat") or {}
            chat_id = chat.get("id")
            if chat_id is not None:
                handle_message(chat_id, message.get("text", ""))
            return jsonify({"ok": True})
        return jsonify({"ok": False, "error": "not found"}), 404
    if original == "/":
        return health()
    if original == "/set-webhook":
        return set_webhook_route()
    if original == "/delete-webhook":
        return delete_webhook()
    return jsonify({"ok": False, "error": "not found"}), 404


# ---------------------------------------------------------
# Vercel routing fix: Vercel rewrites every request to
# /api/index, so Flask would only ever see PATH_INFO=/api/index
# and answer 404 for all routes. vercel.json smuggles the
# original path in as ?__path=/..., and this WSGI middleware
# restores it before Flask routing runs.
#
# IMPORTANT: this MUST be installed BEFORE the
# `if __name__ == "__main__": app.run(...)` block below,
# because on Vercel the file runs as __main__ and app.run()
# (the Werkzeug dev server) blocks forever -- anything
# defined after it never executes.
# ---------------------------------------------------------


class VercelRewriteFix:
    def __init__(self, app):
        self.app = app

    def __call__(self, environ, start_response):
        print(
            f"[VercelRewriteFix] in PATH_INFO={environ.get('PATH_INFO')!r} "
            f"QUERY_STRING={environ.get('QUERY_STRING')!r} "
            f"SCRIPT_NAME={environ.get('SCRIPT_NAME')!r}",
            flush=True,
        )
        query = environ.get("QUERY_STRING", "")
        for pair in query.split("&"):
            if pair.startswith("__path="):
                from urllib.parse import unquote

                original = unquote(pair[len("__path="):])
                if original.startswith("/"):
                    environ["PATH_INFO"] = original
                break
        print(
            f"[VercelRewriteFix] out PATH_INFO={environ.get('PATH_INFO')!r}",
            flush=True,
        )
        return self.app(environ, start_response)


app.wsgi_app = VercelRewriteFix(app.wsgi_app)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "10000"))
    app.run(host="0.0.0.0", port=port)
