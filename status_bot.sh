#!/bin/bash
# Скрипт для проверки статуса бота

cd "$(dirname "$0")"

echo "📊 Статус Telegram бота"
echo "=" | awk '{for(i=0;i<50;i++) printf "="; printf "\n"}'
echo ""

# Находим процессы бота
BOT_PIDS=$(ps aux | grep "[p]ython.*bot.py" | awk '{print $2}')

if [ -z "$BOT_PIDS" ]; then
    echo "❌ Бот НЕ запущен"
    echo ""
    echo "Чтобы запустить бота, выполните:"
    echo "  ./start_bot.sh"
else
    echo "✅ Бот РАБОТАЕТ"
    echo ""
    echo "Процессы бота:"
    ps aux | grep "[p]ython.*bot.py" | awk '{printf "  PID: %s | CPU: %s%% | MEM: %s%% | Запущен: %s %s\n", $2, $3, $4, $9, $10}'
    echo ""

    # Проверяем конфигурацию
    if [ -f ".env" ]; then
        echo "Конфигурация (.env):"
        echo "  ✅ Файл .env найден"

        # Проверяем наличие ключей
        if grep -q "TELEGRAM_BOT_TOKEN=" .env && ! grep -q "TELEGRAM_BOT_TOKEN=.*your_.*_here" .env; then
            echo "  ✅ Telegram токен настроен"
        else
            echo "  ⚠️  Telegram токен не настроен"
        fi

        if grep -q "OPENROUTER_API_KEY=" .env && ! grep -q "OPENROUTER_API_KEY=.*your_.*_here" .env; then
            echo "  ✅ OpenRouter API ключ настроен"
            MODEL=$(grep "OPENROUTER_MODEL=" .env | cut -d'=' -f2)
            echo "  📡 Модель: $MODEL"
        else
            echo "  ⚠️  OpenRouter API ключ не настроен"
        fi
    else
        echo "  ⚠️  Файл .env не найден"
    fi

    echo ""
    echo "Управление ботом:"
    echo "  ./stop_bot.sh    - Остановить бота"
    echo "  ./restart_bot.sh - Перезапустить бота"
fi

echo ""
