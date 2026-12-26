import logging
import os

from groq import AsyncGroq
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

GROQ_API_KEY = os.environ["GROQ_API_KEY"]
TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]  # masalan: https://my-bot.onrender.com
PORT = int(os.environ.get("PORT", "10000"))

MODEL = "openai/gpt-oss-120b"
SYSTEM = "Sen do'stona suhbatdoshsan. Foydalanuvchi qaysi tilda yozsa, o'sha tilda javob ber. Qisqa va oddiy matn bilan yoz."
MAX_XABAR = 20

logging.basicConfig(format="%(asctime)s %(levelname)s %(message)s", level=logging.INFO)
logging.getLogger("httpx").setLevel(logging.WARNING)

client = AsyncGroq(api_key=GROQ_API_KEY)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Salom! Menga xabar yozing. Suhbatni tozalash: /tozalash")


async def tozalash(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.chat_data.clear()
    await update.message.reply_text("Suhbat tarixi tozalandi.")


async def suhbat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    tarix = context.chat_data.setdefault("tarix", [])
    savol = {"role": "user", "content": update.message.text}
    await update.message.chat.send_action(ChatAction.TYPING)

    try:
        natija = await client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "system", "content": SYSTEM}] + tarix + [savol],
        )
        javob = natija.choices[0].message.content or "Javob bo'sh keldi, qayta yozing."
    except Exception:
        logging.exception("Groq xatosi")
        await update.message.reply_text("Xatolik yuz berdi. Birozdan keyin qayta urinib ko'ring.")
        return

    tarix += [savol, {"role": "assistant", "content": javob}]
    del tarix[:-MAX_XABAR]

    for i in range(0, len(javob), 4000):
        await update.message.reply_text(javob[i:i + 4000])


def main():
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("tozalash", tozalash))
    app.add_handler(MessageHandler(filters.UpdateType.MESSAGE & filters.TEXT & ~filters.COMMAND, suhbat))

    url_path = TELEGRAM_TOKEN
    app.run_webhook(
        listen="0.0.0.0",
        port=PORT,
        url_path=url_path,
    )


if __name__ == "__main__":
    main()