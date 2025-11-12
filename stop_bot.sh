#!/bin/bash
# Скрипт для остановки всех процессов бота

cd "$(dirname "$0")"

echo "🛑 Остановка Telegram бота..."
echo ""

# Находим все процессы, связанные с bot.py
BOT_PIDS=$(ps aux | grep "[p]ython.*bot.py" | awk '{print $2}')

if [ -z "$BOT_PIDS" ]; then
    echo "ℹ️  Бот не запущен или процессы не найдены"
    exit 0
fi

echo "Найдены процессы бота:"
ps aux | grep "[p]ython.*bot.py"
echo ""

# Останавливаем все найденные процессы
for PID in $BOT_PIDS; do
    echo "Остановка процесса $PID..."
    kill $PID 2>/dev/null

    # Ждём 2 секунды
    sleep 2

    # Проверяем, остановился ли процесс
    if ps -p $PID > /dev/null 2>&1; then
        echo "⚠️  Процесс $PID не остановился, принудительная остановка..."
        kill -9 $PID 2>/dev/null
    fi
done

echo ""
echo "✅ Все процессы бота остановлены"
