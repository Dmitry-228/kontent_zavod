#!/usr/bin/env python3
"""
Telegram бот для генерации промтов контент-завода
Использует OpenRouter API для генерации промтов
"""

import asyncio
import logging
import sys
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from config import Config
from handlers import router


# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


async def main():
    """Основная функция запуска бота"""

    # Валидация конфигурации
    try:
        Config.validate()
        logger.info("✅ Configuration validated successfully")
    except ValueError as e:
        logger.error(f"❌ Configuration error: {e}")
        logger.error("Please create a .env file based on .env.example and add your API keys")
        return

    # Инициализация бота и диспетчера
    bot = Bot(token=Config.TELEGRAM_BOT_TOKEN)
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)

    # Регистрация роутера с обработчиками
    dp.include_router(router)

    logger.info("🤖 Bot is starting...")
    logger.info(f"📡 OpenRouter Model: {Config.OPENROUTER_MODEL}")

    try:
        # Удаляем старые webhook если есть
        await bot.delete_webhook(drop_pending_updates=True)

        # Запускаем polling
        logger.info("✅ Bot started successfully! Press Ctrl+C to stop.")
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())

    except Exception as e:
        logger.error(f"❌ Error during bot execution: {e}")
    finally:
        await bot.session.close()
        logger.info("👋 Bot stopped")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("🛑 Bot stopped by user")
