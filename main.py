import asyncio
import logging
from datetime import datetime, timedelta, timezone
from typing import Dict, Set
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes
)
import pytz

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Токен вашего бота (ЗАМЕНИТЕ НА СВОЙ!)
TOKEN = "ВАШ_ТОКЕН_БОТА"

# ID чата (ЗАМЕНИТЕ НА СВОЙ!)
CHAT_ID = -1001234567890  # Пример: -1001234567890

# Настройка часового пояса
MSK_TZ = pytz.timezone('Europe/Moscow')

# Расписание напоминаний
SCHEDULE = {
    0: {  # Понедельник
        "11:45": "/all Духи через 15 минут"
    },
    2: {  # Среда
        "15:45": "/all ПБЗД через 15 минут",
        "19:45": "/all ПБЗД через 15 минут",
        "20:45": "/all Хака рекорд (по графику) через 15 минут, делаем расстановочку!"
    },
    3: {  # Четверг
        "11:45": "/all Духи через 15 минут"
    },
    4: {  # Пятница
        "15:45": "/all Драконы через 15 минут! (если их нет я вас наебал и сейчас неделя фарма, но разделять и делать для этого отдельное оповещение на 3\4 недели мне впадлу)"
    }
}

# Слова для реакции на день рождения
BIRTHDAY_WORDS = {
    "др", "день рождения", "днюха", "днюшка", "именины",
    "др.", "birthday", "с днем рождения"
}

# Хранилище для предотвращения повторных поздравлений
birthday_cache: Dict[int, Set[str]] = {}  # chat_id -> set(user_ids)

def clear_old_cache():
    """Очистка старого кэша раз в день"""
    now = datetime.now(MSK_TZ)
    if now.hour == 0 and now.minute == 0:
        birthday_cache.clear()
        logger.info("Birthday cache cleared")

async def send_scheduled_message(context: ContextTypes.DEFAULT_TYPE, message: str):
    """Отправка сообщения в чат"""
    try:
        await context.bot.send_message(
            chat_id=CHAT_ID,
            text=message,
            parse_mode='Markdown'
        )
        logger.info(f"Sent scheduled message: {message}")
    except Exception as e:
        logger.error(f"Error sending message: {e}")

def calculate_next_time(target_hour: int, target_minute: int) -> datetime:
    """Вычисляет следующее время для срабатывания"""
    now = datetime.now(MSK_TZ)
    target_time = now.replace(
        hour=target_hour,
        minute=target_minute,
        second=0,
        microsecond=0
    )
    
    if target_time <= now:
        target_time += timedelta(days=1)
    
    return target_time

async def check_schedule(context: ContextTypes.DEFAULT_TYPE):
    """Проверка расписания и отправка сообщений"""
    now = datetime.now(MSK_TZ)
    weekday = now.weekday()  # 0 - понедельник, 4 - пятница
    current_time = now.strftime("%H:%M")
    
    # Очистка кэша в полночь
    clear_old_cache()
    
    # Проверяем, есть ли сообщения для текущего дня и времени
    if weekday in SCHEDULE and current_time in SCHEDULE[weekday]:
        message = SCHEDULE[weekday][current_time]
        await send_scheduled_message(context, message)

async def start_scheduler(application: Application):
    """Запуск планировщика"""
    while True:
        await check_schedule(application)
        await asyncio.sleep(60)  # Проверка каждую минуту

async def birthday_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Реакция на слова о дне рождения"""
    try:
        chat_id = update.effective_chat.id
        user_id = update.effective_user.id
        message_text = update.message.text.lower()
        
        # Проверяем, содержит ли сообщение слова о дне рождения
        contains_birthday_word = any(word in message_text for word in BIRTHDAY_WORDS)
        
        if contains_birthday_word:
            # Инициализируем кэш для чата, если его нет
            if chat_id not in birthday_cache:
                birthday_cache[chat_id] = set()
            
            # Проверяем, не поздравляли ли мы этого пользователя сегодня
            if user_id not in birthday_cache[chat_id]:
                # Добавляем пользователя в кэш
                birthday_cache[chat_id].add(user_id)
                
                # Отправляем поздравление
                await update.message.reply_text(
                    "Ооооо нихуя соби большой стал, с днюхой)",
                    reply_to_message_id=update.message.message_id
                )
                logger.info(f"Birthday reply sent to user {user_id} in chat {chat_id}")
    
    except Exception as e:
        logger.error(f"Error in birthday_reply: {e}")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
    user = update.effective_user
    await update.message.reply_text(
        f"Привет, {user.first_name}! Я бот с расписанием напоминаний.\n"
        f"Мой функционал:\n"
        f"1. Автоматические напоминания по расписанию\n"
        f"2. Реакция на слова о дне рождения\n\n"
        f"Расписание:\n"
        f"Пн/Чт: 11:45 - Духи\n"
        f"Ср: 15:45 и 19:45 - ПБЗД\n"
        f"Ср: 20:45 - Хака рекорд\n"
        f"Пт: 15:45 - Драконы\n\n"
        f"Слова для реакции на др: {', '.join(BIRTHDAY_WORDS)}"
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /help"""
    help_text = """
    📅 **Функционал бота:**

    **Расписание напоминаний:**
    • Понедельник/Четверг 11:45 - Духи
    • Среда 15:45 и 19:45 - ПБЗД
    • Среда 20:45 - Хака рекорд
    • Пятница 15:45 - Драконы

    **Реакция на день рождения:**
    Бот реагирует на слова: др, день рождения, днюха, днюшка, именины
    Отвечает: "Ооооо нихуя соби большой стал, с днюхой)"

    **Команды:**
    /start - информация о боте
    /help - эта справка
    /test - тестовая отправка сообщения
    """
    await update.message.reply_text(help_text, parse_mode='Markdown')

async def test_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Тестовая команда для проверки отправки"""
    try:
        await context.bot.send_message(
            chat_id=CHAT_ID,
            text="✅ Тестовое сообщение от бота! Бот работает корректно."
        )
        await update.message.reply_text("Тестовое сообщение отправлено в чат!")
    except Exception as e:
        await update.message.reply_text(f"Ошибка: {e}")

def main():
    """Основная функция запуска бота"""
    # Создаем приложение
    application = Application.builder().token(TOKEN).build()
    
    # Добавляем обработчики команд
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("test", test_message))
    
    # Добавляем обработчик текстовых сообщений для реакции на др
    application.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND,
        birthday_reply
    ))
    
    # Запускаем планировщик в фоновом режиме
    application.job_queue.run_repeating(
        callback=check_schedule,
        interval=60,  # Каждую минуту
        first=10      # Первый запуск через 10 секунд
    )
    
    logger.info("Бот запущен...")
    
    # Запускаем бота
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()