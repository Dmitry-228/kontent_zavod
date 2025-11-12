#!/bin/bash
# Скрипт для перезапуска Telegram бота

cd "$(dirname "$0")"

echo "🔄 Перезапуск Telegram бота..."
echo ""

# Останавливаем бота
./stop_bot.sh

# Ждём секунду
sleep 1

echo ""
echo "🚀 Запуск бота заново..."
echo ""

# Запускаем бота
./start_bot.sh
