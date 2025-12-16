from telegram.ext import Application, MessageHandler, filters
from datetime import datetime
import asyncio, pytz, logging

logging.basicConfig(level=logging.INFO)
TOKEN = 8490839788:AAGCL58HRru7XAkjHsjNoUMs9d3VcT8LdMg
CHAT_ID = -1001234567890
MSK = pytz.timezone('Europe/Moscow')

# Расписание
SCHEDULE = {
    0: {"11:45": "/all Духи через 15 минут"},
    2: {"15:45": "/all ПБЗД через 15 минут", "19:45": "/all ПБЗД через 15 минут", "20:45": "/all Хака рекорд через 15 минут"},
    4: {"15:45": "/all Драконы через 15 минут!"},
    6: {"13:00": "/all эй сутулые крайний день стихийников, не проспи момент, сделай красиво)))"}
}

birthday_cache = {}

async def check_schedule(context):
    now = datetime.now(MSK).strftime("%H:%M")
    day = datetime.now(MSK).weekday()
    if day in SCHEDULE and now in SCHEDULE[day]:
        await context.bot.send_message(CHAT_ID, SCHEDULE[day][now])

async def handle_messages(update, context):
    msg = update.message.text.lower()
    
    # Тестовое оповещение
    if "карлик тест" in msg:
        msk_time = datetime.now(MSK).strftime("%H:%M")
        await update.message.reply_text(
            f"Сейчас {msk_time} МСК я бы написал '/all test alarm' надеюсь ты доволен кожаный абьюзер"
        )
        return
    
    # Реакция на др
    if any(w in msg for w in ["др", "днюха", "birthday", "именины", "с др", "днюху"]):
        user = update.effective_user.id
        chat = update.effective_chat.id
        if chat not in birthday_cache: birthday_cache[chat] = set()
        if user not in birthday_cache[chat]:
            birthday_cache[chat].add(user)
            await update.message.reply_text("кто бы ты ни был поздравляю с днюхой, сегодня твой день ты совсем большой(ая) стал(а).... для карлика ;)")

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_messages))
    app.job_queue.run_repeating(lambda ctx: check_schedule(ctx), 60, 10)
    app.run_polling()

if __name__ == '__main__':
    main()