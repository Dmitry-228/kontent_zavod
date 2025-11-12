#!/bin/bash
# Скрипт для запуска Telegram бота

cd "$(dirname "$0")"

echo "🚀 Запуск Telegram бота..."
echo ""

# Активируем виртуальное окружение и запускаем бота
set -e
if [ -d ".venv" ] && [ -f ".venv/bin/activate" ]; then
  source .venv/bin/activate
elif [ -d "venv" ] && [ -f "venv/bin/activate" ]; then
  source venv/bin/activate
else
  echo "⚠️ Не найдено venv. Создаю venv..."
  python3 -m venv venv
  source venv/bin/activate
fi
python bot.py
