"""
Обработчики команд Telegram бота для генерации промтов
"""

from aiogram import Router, F
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, BufferedInputFile, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from prompt_generator import PromptGenerator
from html import escape
from post_writer import PostWriter
from pathlib import Path
import json

# Создаем роутер для обработчиков
router = Router()

# Создаем генератор промтов
prompt_gen = PromptGenerator()
post_writer = PostWriter()


class ContentStates(StatesGroup):
    """Состояния для FSM (Finite State Machine)"""
    waiting_for_theme = State()  # Ожидание темы от пользователя


class PostStates(StatesGroup):
    """Состояния генерации поста через меню"""
    waiting_for_bundle = State()  # Ожидание JSON-бандла для поста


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

    kb = InlineKeyboardBuilder()
    kb.button(text="🎬 Промты", callback_data="menu:prompts")
    kb.button(text="✍️ Пост", callback_data="menu:post")
    kb.button(text="📦 Пост из последнего", callback_data="menu:post_latest")
    kb.button(text="❓ Помощь", callback_data="menu:help")
    kb.adjust(2, 2)

    await message.answer(welcome_text, parse_mode="HTML", reply_markup=kb.as_markup())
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


@router.message(Command("menu"))
async def cmd_menu(message: Message):
    kb = InlineKeyboardBuilder()
    kb.button(text="🎬 Промты", callback_data="menu:prompts")
    kb.button(text="✍️ Пост", callback_data="menu:post")
    kb.button(text="📦 Пост из последнего", callback_data="menu:post_latest")
    kb.button(text="❓ Помощь", callback_data="menu:help")
    kb.adjust(2, 2)
    await message.answer("📋 <b>Меню</b>", parse_mode="HTML", reply_markup=kb.as_markup())


def build_model_menu() -> InlineKeyboardBuilder:
    kb = InlineKeyboardBuilder()
    kb.button(text="ChatGPT", callback_data="model:chatgpt")
    kb.button(text="DeepSeek", callback_data="model:deepseek")
    kb.button(text="Grok", callback_data="model:grok")
    kb.button(text="⬅️ Назад", callback_data="menu:back")
    kb.adjust(3, 1)
    return kb


@router.callback_query(F.data == "menu:help")
async def on_menu_help(cb: CallbackQuery):
    await cb.message.answer("Используй кнопки меню или команды /start, /help.\nДля генерации поста выбери модель и отправь тему.", parse_mode="HTML")
    await cb.answer()


@router.callback_query(F.data == "menu:prompts")
async def on_menu_prompts(cb: CallbackQuery, state: FSMContext):
    await state.set_state(ContentStates.waiting_for_theme)
    await cb.message.answer("📝 Отправь тему для генерации промтов.", parse_mode="HTML")
    await cb.answer()


@router.callback_query(F.data == "menu:post")
async def on_menu_post(cb: CallbackQuery):
    await cb.message.answer("Выбери модель для генерации поста:", reply_markup=build_model_menu().as_markup())
    await cb.answer()


@router.callback_query(F.data == "menu:post_latest")
async def on_menu_post_latest(cb: CallbackQuery):
    # По умолчанию используем ChatGPT и генерируем из последнего бандла (без хаков с model_dump)
    base = Path(__file__).resolve().parent / "generated_prompts"
    files = sorted([p for p in base.glob("*.json")], key=lambda p: p.stat().st_mtime, reverse=True)
    if not files:
        await cb.message.answer("⚠️ Нет JSON-бандлов. Сначала сгенерируй промты.", parse_mode="HTML")
        await cb.answer()
        return
    bundle_path = files[0]
    model_key = "chatgpt"
    processing_msg = await cb.message.answer(
        "⏳ <b>Генерирую пост из последнего JSON...</b>\n"
        f"Модель: <code>{model_key}</code>\n"
        f"Бандл: <code>{bundle_path.name}</code>",
        parse_mode="HTML"
    )
    try:
        bundle = post_writer.load_prompts_bundle(bundle_path)
        post_text, used_key = PostWriter.generate_post_text_with_fallback(
            bundle.get("theme", "Без темы"),
            bundle.get("prompts", {}),
            model_key
        )
        full = f"<pre>{escape(post_text, quote=False)}</pre>"
        if len(full) <= 4096:
            prefix = "" if used_key == model_key else f"⚠️ Выбрана: <code>{model_key}</code>, использована: <code>{used_key}</code>\n\n"
            await processing_msg.edit_text(prefix + full, parse_mode="HTML")
        else:
            safe_preview = escape(post_text[:1500], quote=False)
            await processing_msg.edit_text(
                "✅ <b>Пост сгенерирован из JSON-бандла!</b>\n\n"
                f"📦 Бандл: <code>generated_prompts/{bundle_path.name}</code>\n"
                f"Модель: <code>{used_key}</code>"
                + (f" (fallback с <code>{model_key}</code>)" if used_key != model_key else "")
                + "\n\nТекст слишком длинный, превью:\n"
                f"<pre>{safe_preview}</pre>",
                parse_mode="HTML"
            )
    except Exception as e:
        await processing_msg.edit_text(
            "❌ <b>Ошибка обработки JSON-бандла</b>\n\n"
            f"<code>{escape(str(e), quote=False)}</code>",
            parse_mode="HTML"
        )
    await cb.answer()


@router.callback_query(F.data == "menu:back")
async def on_menu_back(cb: CallbackQuery):
    kb = InlineKeyboardBuilder()
    kb.button(text="🎬 Промты", callback_data="menu:prompts")
    kb.button(text="✍️ Пост", callback_data="menu:post")
    kb.button(text="📦 Пост из последнего", callback_data="menu:post_latest")
    kb.button(text="❓ Помощь", callback_data="menu:help")
    kb.adjust(2, 2)
    await cb.message.edit_text("📋 <b>Меню</b>", parse_mode="HTML", reply_markup=kb.as_markup())
    await cb.answer()


@router.callback_query(F.data.startswith("model:"))
async def on_choose_model(cb: CallbackQuery, state: FSMContext):
    model_key = cb.data.split(":", maxsplit=1)[1]
    await state.update_data(model_key=model_key)
    await state.set_state(PostStates.waiting_for_bundle)
    await cb.message.answer(
        f"✍️ Модель: <code>{model_key}</code>\n"
        "Теперь отправь JSON-бандл (файл .json) с промтами для генерации поста.",
        parse_mode="HTML"
    )
    await cb.answer()

@router.message(StateFilter(PostStates.waiting_for_bundle), F.document)
async def on_post_bundle_upload(message: Message, state: FSMContext):
    data = await state.get_data()
    model_key = data.get("model_key", "chatgpt")
    doc = message.document
    if not doc or not doc.file_name or not doc.file_name.lower().endswith(".json"):
        await message.answer("⚠️ Пришли, пожалуйста, JSON-файл (.json).", parse_mode="HTML")
        return
    base = Path(__file__).resolve().parent / "generated_prompts"
    base.mkdir(parents=True, exist_ok=True)
    dest = base / doc.file_name

    processing_msg = await message.answer(
        "⏳ <b>Получил JSON. Генерирую пост выбранной моделью...</b>\n"
        f"Модель: <code>{model_key}</code>",
        parse_mode="HTML"
    )
    try:
        await doc.download(destination=str(dest))
        bundle = post_writer.load_prompts_bundle(dest)
        post_text, used_key = PostWriter.generate_post_text_with_fallback(
            bundle.get("theme", "Без темы"),
            bundle.get("prompts", {}),
            model_key
        )
        full = f"<pre>{escape(post_text, quote=False)}</pre>"
        if len(full) <= 4096:
            prefix = "" if used_key == model_key else f"⚠️ Выбрана: <code>{model_key}</code>, использована: <code>{used_key}</code>\n\n"
            await processing_msg.edit_text(prefix + full, parse_mode="HTML")
        else:
            safe_preview = escape(post_text[:1000], quote=False)
            await processing_msg.edit_text(
                "✅ <b>Пост сгенерирован!</b>\n\n"
                f"📦 Бандл: <code>generated_prompts/{dest.name}</code>\n"
                f"Модель: <code>{used_key}</code>"
                + (f" (fallback с <code>{model_key}</code>)" if used_key != model_key else "")
                + "\n\nТекст слишком длинный для одного сообщения, превью:\n"
                f"<pre>{safe_preview}</pre>",
                parse_mode="HTML"
            )
    except Exception as e:
        await processing_msg.edit_text(
            "❌ <b>Ошибка при обработке JSON</b>\n\n"
            f"<code>{escape(str(e), quote=False)}</code>",
            parse_mode="HTML"
        )
    finally:
        await state.clear()

@router.message(StateFilter(PostStates.waiting_for_bundle), F.text)
async def on_post_bundle_text(message: Message, state: FSMContext):
    """
    Позволяет прислать имя JSON-файла текстом вместо загрузки документа.
    Ищет файл в generated_prompts и генерирует пост выбранной моделью.
    """
    data = await state.get_data()
    model_key = data.get("model_key", "chatgpt")
    raw = (message.text or "").strip()
    if not raw:
        await message.answer("⚠️ Укажи имя файла (например: 20251112_195434_8867d3a3.json).", parse_mode="HTML")
        return
    fname = raw if raw.lower().endswith(".json") else f"{raw}.json"
    # Защита от выхода из директории
    if any(bad in fname for bad in ("..", "/", "\\")):
        await message.answer("⚠️ Неверное имя файла.", parse_mode="HTML")
        return
    base = Path(__file__).resolve().parent / "generated_prompts"
    target = base / fname
    if not target.exists():
        candidates = sorted([p for p in base.glob("*.json")], key=lambda p: p.stat().st_mtime, reverse=True)[:5]
        hint = "\n".join(f"<code>{p.name}</code>" for p in candidates) if candidates else "—"
        await message.answer(
            "⚠️ Файл не найден в <code>generated_prompts/</code>.\n\nПоследние доступные:\n" + hint,
            parse_mode="HTML"
        )
        return

    processing_msg = await message.answer(
        "⏳ <b>Генерирую пост из указанного JSON...</b>\n"
        f"Модель: <code>{model_key}</code>\n"
        f"Бандл: <code>{fname}</code>",
        parse_mode="HTML"
    )
    try:
        bundle = post_writer.load_prompts_bundle(target)
        post_text, used_key = PostWriter.generate_post_text_with_fallback(
            bundle.get("theme", "Без темы"),
            bundle.get("prompts", {}),
            model_key
        )
        full = f"<pre>{escape(post_text, quote=False)}</pre>"
        if len(full) <= 4096:
            prefix = "" if used_key == model_key else f"⚠️ Выбрана: <code>{model_key}</code>, использована: <code>{used_key}</code>\n\n"
            await processing_msg.edit_text(prefix + full, parse_mode="HTML")
        else:
            safe_preview = escape(post_text[:1500], quote=False)
            await processing_msg.edit_text(
                "✅ <b>Пост сгенерирован из JSON-файла!</b>\n\n"
                f"📦 Бандл: <code>generated_prompts/{target.name}</code>\n"
                f"Модель: <code>{used_key}</code>"
                + (f" (fallback с <code>{model_key}</code>)" if used_key != model_key else "")
                + "\n\nТекст слишком длинный, превью:\n"
                f"<pre>{safe_preview}</pre>",
                parse_mode="HTML"
            )
    except Exception as e:
        await processing_msg.edit_text(
            "❌ <b>Ошибка обработки JSON-файла</b>\n\n"
            f"<code>{escape(str(e), quote=False)}</code>",
            parse_mode="HTML"
        )
    finally:
        await state.clear()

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


@router.message(Command("post_latest"))
async def cmd_generate_post_latest(message: Message):
    """
    Сгенерировать пост из последнего JSON-бандла в generated_prompts/.
    """
    base = Path(__file__).resolve().parent / "generated_prompts"
    if not base.exists():
        await message.answer("⚠️ Папка generated_prompts пуста. Сначала сгенерируй промты.", parse_mode="HTML")
        return
    files = sorted([p for p in base.glob("*.json")], key=lambda p: p.stat().st_mtime, reverse=True)
    if not files:
        await message.answer("⚠️ Не найдено JSON-бандлов. Сначала сгенерируй промты.", parse_mode="HTML")
        return

    bundle_path = files[0]
    processing_msg = await message.answer(
        "⏳ <b>Генерирую пост из последнего JSON...</b>\n"
        f"<code>{bundle_path.name}</code>",
        parse_mode="HTML"
    )
    try:
        bundle = post_writer.load_prompts_bundle(bundle_path)
        post_text = post_writer.generate_post_text_from_bundle(bundle)

        full = f"<pre>{escape(post_text, quote=False)}</pre>"
        if len(full) <= 4096:
            await processing_msg.edit_text(full, parse_mode="HTML")
        else:
            safe_preview = escape(post_text[:1500], quote=False)
            preview = f"<pre>{safe_preview}</pre>"
            await processing_msg.edit_text(
                "✅ <b>Пост сгенерирован из JSON-бандла!</b>\n\n"
                f"📦 Бандл: <code>generated_prompts/{bundle_path.name}</code>\n\n"
                "Текст слишком длинный для одного сообщения, отправляю превью:\n\n"
                f"{preview}",
                parse_mode="HTML"
            )
    except Exception as e:
        await processing_msg.edit_text(
            "❌ <b>Ошибка обработки JSON-бандла</b>\n\n"
            f"<code>{escape(str(e), quote=False)}</code>",
            parse_mode="HTML"
        )


@router.message(F.document)
async def handle_json_document(message: Message):
    """
    Прикреплённый JSON-файл: сохраняем в generated_prompts и генерируем пост.
    Ожидается бандл формата { theme, prompts: {video,audio,description}, ... }.
    """
    doc = message.document
    if not doc or not doc.file_name or not doc.file_name.lower().endswith(".json"):
        return  # игнорируем не-JSON документы

    base = Path(__file__).resolve().parent / "generated_prompts"
    base.mkdir(parents=True, exist_ok=True)
    dest = base / doc.file_name

    processing_msg = await message.answer(
        "⏳ <b>Получил JSON. Сохраняю и генерирую пост...</b>",
        parse_mode="HTML"
    )
    try:
        await doc.download(destination=str(dest))
        bundle = post_writer.load_prompts_bundle(dest)
        post_text = post_writer.generate_post_text_from_bundle(bundle)

        full = f"<pre>{escape(post_text, quote=False)}</pre>"
        if len(full) <= 4096:
            await processing_msg.edit_text(full, parse_mode="HTML")
        else:
            safe_preview = escape(post_text[:1000], quote=False)
            await processing_msg.edit_text(
                "✅ <b>Пост сгенерирован из загруженного JSON!</b>\n\n"
                f"📦 Бандл: <code>generated_prompts/{dest.name}</code>\n\n"
                "Текст слишком длинный для одного сообщения, отправляю превью:\n"
                f"<pre>{safe_preview}</pre>",
                parse_mode="HTML"
            )
    except Exception as e:
        await processing_msg.edit_text(
            "❌ <b>Ошибка при обработке загруженного файла</b>\n\n"
            f"<code>{escape(str(e), quote=False)}</code>",
            parse_mode="HTML"
        )

@router.message(Command("post_from"))
async def cmd_generate_post_from(message: Message):
    """
    Сгенерировать пост из указанного файла JSON в папке generated_prompts.
    Использование: /post_from 20251112_195434_8867d3a3.json
    """
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2 or not parts[1].strip():
        await message.answer(
            "✍️ <b>Генерация поста из файла</b>\n\n"
            "Использование:\n"
            "<code>/post_from имя_файла.json</code>\n"
            "Файл должен находиться в <code>generated_prompts/</code>.",
            parse_mode="HTML"
        )
        return

    raw = parts[1].strip()
    fname = raw if raw.lower().endswith(".json") else f"{raw}.json"

    # Простая защита от выхода из директории
    if any(bad in fname for bad in ("..", "/", "\\")):
        await message.answer("⚠️ Неверное имя файла.", parse_mode="HTML")
        return

    base = Path(__file__).resolve().parent / "generated_prompts"
    target = base / fname

    if not target.exists():
        # Подсказка: показать последние 5 файлов
        candidates = sorted([p for p in base.glob("*.json")], key=lambda p: p.stat().st_mtime, reverse=True)[:5]
        hint = "\n".join(f"<code>{p.name}</code>" for p in candidates) if candidates else "—"
        await message.answer(
            "⚠️ Файл не найден в <code>generated_prompts/</code>.\n\n"
            "Последние доступные:\n"
            f"{hint}",
            parse_mode="HTML"
        )
        return

    processing_msg = await message.answer(
        "⏳ <b>Генерирую пост из указанного JSON...</b>\n"
        f"<code>{fname}</code>",
        parse_mode="HTML"
    )
    try:
        bundle = post_writer.load_prompts_bundle(target)
        post_text = post_writer.generate_post_text_from_bundle(bundle)

        safe_preview = escape(post_text[:1500], quote=False)
        full = f"<pre>{escape(post_text, quote=False)}</pre>"
        if len(full) <= 4096:
            await processing_msg.edit_text(full, parse_mode="HTML")
        else:
            preview = f"<pre>{safe_preview}</pre>"
            await processing_msg.edit_text(
                "✅ <b>Пост сгенерирован из JSON-файла!</b>\n\n"
                f"📦 Бандл: <code>generated_prompts/{target.name}</code>\n\n"
                "Текст слишком длинный для одного сообщения, отправляю превью:\n\n"
                f"{preview}",
                parse_mode="HTML"
            )

    except Exception as e:
        await processing_msg.edit_text(
            "❌ <b>Ошибка обработки JSON-файла</b>\n\n"
            f"<code>{escape(str(e), quote=False)}</code>",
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


@router.message(Command("post"))
async def cmd_generate_post(message: Message):
    """
    Сгенерировать полноценный текст поста по теме через ChatGPT (OpenRouter).
    Использует внутреннюю генерацию промтов, затем склеивает пост.
    """
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2 or not parts[1].strip():
        await message.answer(
            "✍️ <b>Генерация поста</b>\n\n"
            "Использование:\n"
            "<code>/post Тема поста...</code>\n\n"
            "Я сгенерирую промты и на их основе — готовый текст поста.",
            parse_mode="HTML"
        )
        return

    theme = parts[1].strip()
    processing_msg = await message.answer(
        "⏳ <b>Генерирую пост...</b>\n\n"
        f"📝 Тема: <i>{escape(theme, quote=False)}</i>\n\n"
        "Это может занять 30–90 секунд.",
        parse_mode="HTML"
    )

    try:
        prompts = prompt_gen.generate_all_prompts(theme)
        # Сохраняем bundle с промтами (оставляем сохранение только промтов)
        bundle_path = prompt_gen.save_prompts_as_single_json(prompts, theme)
        # Пишем пост ChatGPT-моделью через OpenRouter
        post_text = post_writer.generate_post_text(theme, prompts)

        full = f"<pre>{escape(post_text, quote=False)}</pre>"
        if len(full) <= 4096:
            await processing_msg.edit_text(full, parse_mode="HTML")
        else:
            safe_preview = escape(post_text[:1500], quote=False)
            preview = f"<pre>{safe_preview}</pre>"
            await processing_msg.edit_text(
                "✅ <b>Пост сгенерирован!</b>\n\n"
                f"💾 Промты: <code>generated_prompts/{bundle_path.name}</code>\n\n"
                "Текст слишком длинный для одного сообщения, отправляю превью:\n\n"
                f"{preview}",
                parse_mode="HTML"
            )

    except Exception as e:
        await processing_msg.edit_text(
            "❌ <b>Не удалось сгенерировать пост</b>\n\n"
            f"Ошибка: <code>{escape(str(e), quote=False)}</code>",
            parse_mode="HTML"
        )

# === Команды с выбором модели: chatgpt | deepseek | grok ===
def _resolve_model_key(arg: str) -> str:
    k = (arg or "").strip().lower()
    if k in ("chatgpt", "deepseek", "grok"):
        return k
    return ""


@router.message(Command("post_with"))
async def cmd_post_with(message: Message):
    """
    Сгенерировать пост по теме с выбором модели.
    Использование: /post_with <chatgpt|deepseek|grok> Тема поста...
    """
    parts = message.text.split(maxsplit=2)
    if len(parts) < 3:
        await message.answer(
            "✍️ <b>Генерация поста с выбором модели</b>\n\n"
            "Использование:\n"
            "<code>/post_with chatgpt Тема...</code>\n"
            "<code>/post_with deepseek Тема...</code>\n"
            "<code>/post_with grok Тема...</code>",
            parse_mode="HTML"
        )
        return
    model_key = _resolve_model_key(parts[1])
    if not model_key:
        await message.answer("⚠️ Модель должна быть chatgpt, deepseek или grok.", parse_mode="HTML")
        return
    theme = parts[2].strip()
    if not theme:
        await message.answer("⚠️ Укажи тему поста.", parse_mode="HTML")
        return

    processing_msg = await message.answer(
        "⏳ <b>Генерирую пост...</b>\n"
        f"Модель: <code>{model_key}</code>\n"
        f"Тема: <i>{escape(theme, quote=False)}</i>",
        parse_mode="HTML"
    )
    try:
        prompts = prompt_gen.generate_all_prompts(theme)
        bundle_path = prompt_gen.save_prompts_as_single_json(prompts, theme)
        post_text, used_key = PostWriter.generate_post_text_with_fallback(theme, prompts, model_key)

        full = f"<pre>{escape(post_text, quote=False)}</pre>"
        if len(full) <= 4096:
            prefix = "" if used_key == model_key else f"⚠️ Выбрана: <code>{model_key}</code>, использована: <code>{used_key}</code>\n\n"
            await processing_msg.edit_text(prefix + full, parse_mode="HTML")
        else:
            safe_preview = escape(post_text[:1500], quote=False)
            await processing_msg.edit_text(
                "✅ <b>Пост сгенерирован!</b>\n\n"
                f"💾 Промты: <code>generated_prompts/{bundle_path.name}</code>\n"
                f"Модель: <code>{used_key}</code>"
                + (f" (fallback с <code>{model_key}</code>)" if used_key != model_key else "")
                + "\n\n"
                "Текст слишком длинный, превью:\n"
                f"<pre>{safe_preview}</pre>",
                parse_mode="HTML"
            )
    except Exception as e:
        await processing_msg.edit_text(
            "❌ <b>Не удалось сгенерировать пост</b>\n\n"
            f"Ошибка: <code>{escape(str(e), quote=False)}</code>",
            parse_mode="HTML"
        )


@router.message(Command("post_latest_with"))
async def cmd_post_latest_with(message: Message):
    """
    Сгенерировать пост из последнего JSON-бандла с выбором модели.
    Использование: /post_latest_with <chatgpt|deepseek|grok>
    """
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        await message.answer(
            "Использование: <code>/post_latest_with chatgpt|deepseek|grok</code>",
            parse_mode="HTML"
        )
        return
    model_key = _resolve_model_key(parts[1])
    if not model_key:
        await message.answer("⚠️ Модель должна быть chatgpt, deepseek или grok.", parse_mode="HTML")
        return

    base = Path(__file__).resolve().parent / "generated_prompts"
    files = sorted([p for p in base.glob("*.json")], key=lambda p: p.stat().st_mtime, reverse=True)
    if not files:
        await message.answer("⚠️ Нет JSON-бандлов. Сначала сгенерируй промты.", parse_mode="HTML")
        return
    bundle_path = files[0]

    processing_msg = await message.answer(
        "⏳ <b>Генерирую пост из последнего JSON...</b>\n"
        f"Модель: <code>{model_key}</code>\n"
        f"Бандл: <code>{bundle_path.name}</code>",
        parse_mode="HTML"
    )
    try:
        bundle = post_writer.load_prompts_bundle(bundle_path)
        post_text, used_key = PostWriter.generate_post_text_with_fallback(
            bundle.get("theme", "Без темы"),
            bundle.get("prompts", {}),
            model_key
        )

        full = f"<pre>{escape(post_text, quote=False)}</pre>"
        if len(full) <= 4096:
            prefix = "" if used_key == model_key else f"⚠️ Выбрана: <code>{model_key}</code>, использована: <code>{used_key}</code>\n\n"
            await processing_msg.edit_text(prefix + full, parse_mode="HTML")
        else:
            safe_preview = escape(post_text[:1500], quote=False)
            await processing_msg.edit_text(
                "✅ <b>Пост сгенерирован из JSON-бандла!</b>\n\n"
                f"📦 Бандл: <code>generated_prompts/{bundle_path.name}</code>\n"
                f"Модель: <code>{used_key}</code>"
                + (f" (fallback с <code>{model_key}</code>)" if used_key != model_key else "")
                + "\n\nТекст слишком длинный, превью:\n"
                f"<pre>{safe_preview}</pre>",
                parse_mode="HTML"
            )
    except Exception as e:
        await processing_msg.edit_text(
            "❌ <b>Ошибка обработки JSON-бандла</b>\n\n"
            f"<code>{escape(str(e), quote=False)}</code>",
            parse_mode="HTML"
        )


@router.message(Command("post_from_with"))
async def cmd_post_from_with(message: Message):
    """
    Сгенерировать пост из указанного JSON-бандла с выбором модели.
    Использование: /post_from_with <chatgpt|deepseek|grok> <filename.json>
    """
    parts = message.text.split(maxsplit=2)
    if len(parts) < 3:
        await message.answer(
            "Использование: <code>/post_from_with chatgpt|deepseek|grok filename.json</code>",
            parse_mode="HTML"
        )
        return
    model_key = _resolve_model_key(parts[1])
    if not model_key:
        await message.answer("⚠️ Модель должна быть chatgpt, deepseek или grok.", parse_mode="HTML")
        return
    raw = parts[2].strip()
    fname = raw if raw.lower().endswith(".json") else f"{raw}.json"
    if any(bad in fname for bad in ("..", "/", "\\")):
        await message.answer("⚠️ Неверное имя файла.", parse_mode="HTML")
        return

    base = Path(__file__).resolve().parent / "generated_prompts"
    target = base / fname
    if not target.exists():
        await message.answer("⚠️ Файл не найден в generated_prompts/.", parse_mode="HTML")
        return

    processing_msg = await message.answer(
        "⏳ <b>Генерирую пост из указанного JSON...</b>\n"
        f"Модель: <code>{model_key}</code>\n"
        f"Бандл: <code>{fname}</code>",
        parse_mode="HTML"
    )
    try:
        bundle = post_writer.load_prompts_bundle(target)
        post_text, used_key = PostWriter.generate_post_text_with_fallback(
            bundle.get("theme", "Без темы"),
            bundle.get("prompts", {}),
            model_key
        )

        full = f"<pre>{escape(post_text, quote=False)}</pre>"
        if len(full) <= 4096:
            prefix = "" if used_key == model_key else f"⚠️ Выбрана: <code>{model_key}</code>, использована: <code>{used_key}</code>\n\n"
            await processing_msg.edit_text(prefix + full, parse_mode="HTML")
        else:
            safe_preview = escape(post_text[:1500], quote=False)
            await processing_msg.edit_text(
                "✅ <b>Пост сгенерирован из JSON-файла!</b>\n\n"
                f"📦 Бандл: <code>generated_prompts/{target.name}</code>\n"
                f"Модель: <code>{used_key}</code>"
                + (f" (fallback с <code>{model_key}</code>)" if used_key != model_key else "")
                + "\n\nТекст слишком длинный, превью:\n"
                f"<pre>{safe_preview}</pre>",
                parse_mode="HTML"
            )
    except Exception as e:
        await processing_msg.edit_text(
            "❌ <b>Ошибка обработки JSON-файла</b>\n\n"
            f"<code>{escape(str(e), quote=False)}</code>",
            parse_mode="HTML"
        )