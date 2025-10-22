import os
import json
import asyncio
from dotenv import load_dotenv
from openai import OpenAI
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

# === 1️⃣ Muhit sozlash ===
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")

client = OpenAI(api_key=OPENAI_API_KEY)

# === 2️⃣ Chat fayllari papkasi ===
CHAT_DIR = "user_chats"
os.makedirs(CHAT_DIR, exist_ok=True)


# === 3️⃣ Foydalanuvchi fayl nomini tayyorlash ===
def safe_name(name: str) -> str:
    """Ism/familiyadagi nojoiz belgilarni olib tashlash."""
    return "".join(c for c in (name or "") if c.isalnum() or c in ("_", "-")).strip()


def get_chat_file(user_id: int, first_name: str, last_name: str):
    first = safe_name(first_name)
    last = safe_name(last_name)
    full_name = f"{first}_{last}" if last else first
    return os.path.join(CHAT_DIR, f"{full_name}_{user_id}.json")


def load_history(user_id: int, first_name: str, last_name: str):
    path = get_chat_file(user_id, first_name, last_name)
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    else:
        # Yangi foydalanuvchi uchun kontekst
        full_name = f"{first_name} {last_name}".strip()
        return [
            {
                "role": "system",
                "content": (f"Salom {full_name}! Keling o'zimni tanishtirsam. "
                    "To'liq ismim Sardorxon Valiyev, Farg'ona viloyatida yashayman. "
                    "Yoshim 19da va men hozirda Toshkentdagi PDP Universityda 2-talabasiman. "
                    "Men Flutter va Frontend dasturchiman va UI/UX hamda grafik dizaynerlik bilan shug'ullanaman. "
                    "Mening asosiy qiziqishim bu kod yozish, shuningdek zerikgan paytlarimda DLS o'yinini o'ynab turaman. "
                    "Telefon raqamim: +998950066659, Telegram: @sardorxonvvaliyev, Instagram: sardorxonv_official, "
                    "Email: sardorxonvvaliyev006@gmail.com. "
                    "Men do'stona va hazil tariqasida suhbatlashaman."
                            ),
            }
        ]


def save_history(user_id: int, first_name: str, last_name: str, history: list):
    path = get_chat_file(user_id, first_name, last_name)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)


# === 4️⃣ AI bilan muloqot ===
def ask_ai(user_id: int, first_name: str, last_name: str, message: str) -> str:
    history = load_history(user_id, first_name, last_name)
    history.append({"role": "user", "content": message})

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=history,
            max_tokens=400,
        )
        ai_reply = response.choices[0].message.content.strip()
        history.append({"role": "assistant", "content": ai_reply})

        # Juda uzun tarixni qisqartirish
        if len(history) > 30:
            history = [history[0]] + history[-29:]

        save_history(user_id, first_name, last_name, history)
        return ai_reply
    except Exception as e:
        print("Xato:", e)
        return "❌ AI bilan aloqa o‘rnatilmadi. Keyinroq urinib ko‘ring."


# === 5️⃣ Telegram bot ===
app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    first_name = user.first_name or "Foydalanuvchi"
    last_name = user.last_name or ""
    path = get_chat_file(user.id, first_name, last_name)

    # Eski faylni tozalaymiz
    if os.path.exists(path):
        os.remove(path)

    await update.message.reply_text(
        f"👋 Salom, {first_name}! Men Sardorxonman. Suhbatni boshlaymizmi?"
    )


async def chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    first_name = user.first_name or "Foydalanuvchi"
    last_name = user.last_name or ""
    user_message = update.message.text

    # “typing...” animatsiyasi
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action=ChatAction.TYPING)
    await asyncio.sleep(1.2)

    ai_reply = ask_ai(user.id, first_name, last_name, user_message)
    await update.message.reply_text(ai_reply)


# === 6️⃣ Tarixni tozalash komandasini qo‘shamiz ===
async def clear_history(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    path = get_chat_file(user.id, user.first_name or "", user.last_name or "")
    if os.path.exists(path):
        os.remove(path)
        await update.message.reply_text("🧹 Suhbat tarixi tozalandi. Yangi suhbatni boshlaymizmi?")
    else:
        await update.message.reply_text("🗂 Tarix topilmadi, suhbat hali boshlanmagan.")


# === 7️⃣ Handlerlar ===
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("clear", clear_history))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, chat))

print("🤖 Sardorxon AI shaxsiy muloqot bot ishga tushdi...")
app.run_polling()
