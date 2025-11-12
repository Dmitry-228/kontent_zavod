"""
Обработчики команд Telegram бота для генерации промтов
"""

from aiogram import Router, F
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, BufferedInputFile
from prompt_generator import PromptGenerator
from html import escape

# Создаем роутер для обработчиков
router = Router()

# Создаем генератор промтов
prompt_gen = PromptGenerator()


class ContentStates(StatesGroup):
    """Состояния для FSM (Finite State Machine)"""
    waiting_for_theme = State()  # Ожидание темы от пользователя


@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    """
    Обработчик команды /start
    Приветствует пользователя и запрашивает тему видео
    """
    welcome_text = (
        "👋 <b>Привет! Я бот для генерации промтов для контент-завода!</b>\n\n"
        "🎬 Я помогу тебе создать профессиональные промты для:\n"
        "• Генерации видео (Midjourney, Stable Diffusion)\n"
        "• Создания озвучки (ElevenLabs, HeyGen)\n"
        "• Написания описаний (YouTube, TikTok, Instagram)\n\n"
        "📝 <b>Отправь мне тему твоего видео</b>, и я сгенерирую все необходимые промты!\n\n"
        "Например:\n"
        "• Рецепт итальянской пасты карбонара\n"
        "• Обзор нового iPhone 15\n"
        "• Медитация для снятия стресса\n"
        "• История создания Tesla\n\n"
        "💡 Чем детальнее тема - тем лучше промты!"
    )

    await message.answer(welcome_text, parse_mode="HTML")
    await state.set_state(ContentStates.waiting_for_theme)


@router.message(Command("help"))
async def cmd_help(message: Message):
    """
    Обработчик команды /help
    Показывает справку по использованию бота
    """
    help_text = (
        "📖 <b>ПОМОЩЬ ПО ИСПОЛЬЗОВАНИЮ БОТА</b>\n\n"
        "<b>Доступные команды:</b>\n"
        "/start - Начать работу с ботом\n"
        "/help - Показать эту справку\n"
        "/cancel - Отменить текущую операцию\n\n"
        "<b>Как пользоваться:</b>\n"
        "1. Отправь команду /start\n"
        "2. Напиши тему своего видео\n"
        "3. Получи готовые промты для всех этапов производства\n"
        "4. Скопируй и используй промты в нейросетях\n\n"
        "<b>Что я генерирую:</b>\n"
        "🎥 Промт для видео - детальное описание визуала\n"
        "🎙 Промт для аудио - текст озвучки + параметры голоса\n"
        "📋 Промт для описания - заголовок, описание, хештеги\n\n"
        "<b>Советы:</b>\n"
        "• Чем подробнее тема - тем лучше промты\n"
        "• Укажи целевую аудиторию в теме\n"
        "• Можно указать желаемый стиль или настроение\n\n"
        "❓ Возникли проблемы? Напиши /start и попробуй снова!"
    )

    await message.answer(help_text, parse_mode="HTML")


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext):
    """
    Обработчик команды /cancel
    Отменяет текущую операцию
    """
    current_state = await state.get_state()

    if current_state is None:
        await message.answer(
            "❌ Нечего отменять. Используй /start для начала работы.",
            parse_mode="HTML"
        )
        return

    await state.clear()
    await message.answer(
        "✅ Операция отменена.\n"
        "Используй /start чтобы начать заново.",
        parse_mode="HTML"
    )


@router.message(ContentStates.waiting_for_theme)
async def process_theme(message: Message, state: FSMContext):
    """
    Обработчик темы видео от пользователя
    Генерирует все промты на основе темы
    """
    theme = message.text.strip()

    if not theme or len(theme) < 5:
        await message.answer(
            "⚠️ <b>Тема слишком короткая!</b>\n\n"
            "Пожалуйста, опиши тему более детально.\n"
            "Минимум 5 символов.\n\n"
            "Например: <i>Рецепт домашнего шоколадного торта</i>",
            parse_mode="HTML"
        )
        return

    # Отправляем сообщение о начале генерации
    processing_msg = await message.answer(
        "⏳ <b>Генерирую промты...</b>\n\n"
        f"📝 Тема: <i>{escape(theme, quote=False)}</i>\n\n"
        "Это может занять 30-60 секунд.\n"
        "Пожалуйста, подожди...",
        parse_mode="HTML"
    )

    try:
        # Генерируем все промты
        prompts = prompt_gen.generate_all_prompts(theme)

        # Сохраняем все промты в один JSON-файл
        saved_bundle_path = prompt_gen.save_prompts_as_single_json(prompts, theme)

        # Отправляем каждый промт отдельным сообщением: заголовок -> видео -> аудио -> описание
        messages_list = prompt_gen.format_prompts_separate_messages(prompts, theme)

        # 1. Заголовок и тема — редактируем текущий прогресс-месседж
        await processing_msg.edit_text(messages_list[0], parse_mode="HTML")

        # 2-4. Остальные как отдельные сообщения с проверкой лимита
        for idx, part in enumerate(messages_list[1:], start=1):
            if len(part) > 4096:
                buf = BufferedInputFile(part.encode("utf-8"), filename=f"prompt_part_{idx}.txt")
                await message.answer_document(document=buf, caption="📄 Содержимое промта (превысило лимит сообщения)")
            else:
                await message.answer(part, parse_mode="HTML")

        # Отправляем дополнительное сообщение с инструкциями
        await message.answer(
            "🎉 <b>Готово!</b>\n\n"
            "Промты успешно сгенерированы.\n"
            "Ты можешь скопировать их и использовать в своих нейросетях.\n\n"
            "💾 Также я сохранил все промты в один JSON-файл:\n"
            f"<code>generated_prompts/{saved_bundle_path.name}</code>\n\n"
            "💡 Хочешь создать промты для другого видео?\n"
            "Просто отправь новую тему или используй /start",
            parse_mode="HTML"
        )

        # Остаемся в состоянии ожидания темы
        # Пользователь может сразу отправить новую тему

    except Exception as e:
        await processing_msg.edit_text(
            "❌ <b>Ошибка при генерации промтов</b>\n\n"
            f"Произошла ошибка: <code>{escape(str(e), quote=False)}</code>\n\n"
            "Попробуй еще раз или используй /start",
            parse_mode="HTML"
        )
        print(f"Error generating prompts: {e}")


@router.message(F.text)
async def handle_unknown_message(message: Message):
    """
    Обработчик неизвестных сообщений
    Подсказывает пользователю что делать
    """
    await message.answer(
        "🤔 <b>Не понял тебя...</b>\n\n"
        "Используй /start чтобы начать генерацию промтов\n"
        "Или /help для справки",
        parse_mode="HTML"
    )
