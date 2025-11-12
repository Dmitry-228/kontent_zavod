"""
Генератор промтов для контент-завода
Создает промты для генерации видео, аудио и описаний
"""

from typing import Dict, List
from html import escape
from pathlib import Path
from datetime import datetime
import hashlib
import json
from openai_client import OpenAIClient


class PromptGenerator:
    """Генератор промтов для различных нейросетей контент-завода"""

    def __init__(self):
        """Инициализация генератора промтов"""
        # Используем OpenRouter по умолчанию
        self.client = OpenAIClient(use_openrouter=True)

    def generate_all_prompts(self, video_theme: str) -> Dict[str, str]:
        """
        Генерирует все промты для контент-завода на основе темы видео

        Args:
            video_theme: Тема видео от пользователя

        Returns:
            Словарь с промтами для каждой нейросети
        """

        # Генерируем промт для видео
        video_prompt = self._generate_video_prompt(video_theme)

        # Генерируем промт для аудио/озвучки
        audio_prompt = self._generate_audio_prompt(video_theme)

        # Генерируем промт для описания
        description_prompt = self._generate_description_prompt(video_theme)

        return {
            "video": video_prompt,
            "audio": audio_prompt,
            "description": description_prompt
        }

    def _generate_video_prompt(self, theme: str) -> str:
        """
        Генерирует промт для нейросети генерации видео

        Args:
            theme: Тема видео

        Returns:
            Промт для генерации видео
        """
        messages = [
            {
                "role": "system",
                "content": """Ты - эксперт по созданию промтов для нейросетей генерации видео (Midjourney, Stable Diffusion, DALL-E).
Твоя задача - создать детальный визуальный промт на английском языке для генерации видео контента.

Промт должен включать:
- Описание визуального стиля
- Композицию кадра
- Освещение и цветовую палитру
- Настроение и атмосферу
- Технические параметры (quality, resolution)

Пиши промт БЕЗ комментариев, только сам промт."""
            },
            {
                "role": "user",
                "content": f"Создай промт для генерации видео на тему: {theme}"
            }
        ]

        return self.client.get_completion_text(messages)

    def _generate_audio_prompt(self, theme: str) -> str:
        """
        Генерирует промт для нейросети генерации аудио/озвучки

        Args:
            theme: Тема видео

        Returns:
            Промт для генерации аудио
        """
        messages = [
            {
                "role": "system",
                "content": """Ты - эксперт по созданию текстов для озвучки видео и промтов для голосовых нейросетей.
Твоя задача - создать текст озвучки и технический промт для генерации голоса.

Промт должен включать:
1. Текст для озвучки (engaging, информативный, цепляющий)
2. Описание голоса (тембр, темп, эмоциональность)
3. Музыкальное сопровождение (если нужно)
4. Звуковые эффекты

Формат:
[ТЕКСТ ОЗВУЧКИ]
Текст который будет произносить голос...

[ПАРАМЕТРЫ ГОЛОСА]
Описание голоса и технические параметры..."""
            },
            {
                "role": "user",
                "content": f"Создай промт для генерации озвучки видео на тему: {theme}"
            }
        ]

        return self.client.get_completion_text(messages)

    def _generate_description_prompt(self, theme: str) -> str:
        """
        Генерирует промт для создания описания видео

        Args:
            theme: Тема видео

        Returns:
            Промт для генерации описания
        """
        messages = [
            {
                "role": "system",
                "content": """Ты - эксперт по созданию вирусных описаний для видео контента (YouTube, TikTok, Instagram).
Твоя задача - создать описание видео которое привлечет внимание и увеличит вовлеченность.

Описание должно включать:
1. Цепляющий заголовок
2. Краткое описание (2-3 предложения)
3. Хештеги (8-12 релевантных)
4. Call-to-action

Формат:
[ЗАГОЛОВОК]
Заголовок видео

[ОПИСАНИЕ]
Текст описания...

[ХЕШТЕГИ]
#хештег1 #хештег2...

[ПРИЗЫВ К ДЕЙСТВИЮ]
Текст CTA..."""
            },
            {
                "role": "user",
                "content": f"Создай описание для видео на тему: {theme}"
            }
        ]

        return self.client.get_completion_text(messages)

    def format_prompts_message(self, prompts: Dict[str, str], theme: str) -> str:
        """
        Форматирует промты в красивое сообщение для отправки пользователю

        Args:
            prompts: Словарь с промтами
            theme: Тема видео

        Returns:
            Отформатированное сообщение
        """
        safe_theme = escape(theme, quote=False)
        safe_video = escape(prompts['video'], quote=False)
        safe_audio = escape(prompts['audio'], quote=False)
        safe_description = escape(prompts['description'], quote=False)

        message = f"🎬 <b>ПРОМТЫ ДЛЯ КОНТЕНТ-ЗАВОДА</b>\n"
        message += f"📝 <b>Тема:</b> {safe_theme}\n"
        message += "=" * 50 + "\n\n"

        message += "🎥 <b>ПРОМТ ДЛЯ ГЕНЕРАЦИИ ВИДЕО</b>\n"
        message += "<i>Используется для: Midjourney, Stable Diffusion, Runway</i>\n\n"
        message += f"<pre>{safe_video}</pre>\n"
        message += "=" * 50 + "\n\n"

        message += "🎙 <b>ПРОМТ ДЛЯ ГЕНЕРАЦИИ АУДИО/ОЗВУЧКИ</b>\n"
        message += "<i>Используется для: ElevenLabs, Play.ht, HeyGen</i>\n\n"
        message += f"<pre>{safe_audio}</pre>\n"
        message += "=" * 50 + "\n\n"

        message += "📋 <b>ПРОМТ ДЛЯ ОПИСАНИЯ ВИДЕО</b>\n"
        message += "<i>Используется для: YouTube, TikTok, Instagram описаний</i>\n\n"
        message += f"<pre>{safe_description}</pre>\n"
        message += "=" * 50 + "\n\n"

        message += "✅ <b>Все промты сгенерированы!</b>\n"
        message += "Скопируйте нужные промты и используйте в соответствующих нейросетях."

        return message

    def format_prompts_sections(self, prompts: Dict[str, str], theme: str) -> List[str]:
        """
        Форматирует промты в 3 безопасных HTML-сообщения (по разделам), чтобы не
        превышать лимиты и не ломать разметку при разбиении.
        """
        safe_theme = escape(theme, quote=False)
        safe_video = escape(prompts['video'], quote=False)
        safe_audio = escape(prompts['audio'], quote=False)
        safe_description = escape(prompts['description'], quote=False)

        head = (
            "🎬 <b>ПРОМТЫ ДЛЯ КОНТЕНТ-ЗАВОДА</b>\n"
            f"📝 <b>Тема:</b> {safe_theme}\n"
            + "=" * 50 + "\n\n"
        )

        part1 = (
            head
            + "🎥 <b>ПРОМТ ДЛЯ ГЕНЕРАЦИИ ВИДЕО</b>\n"
            + "<i>Используется для: Midjourney, Stable Diffusion, Runway</i>\n\n"
            + f"<pre>{safe_video}</pre>\n"
        )

        part2 = (
            "🎙 <b>ПРОМТ ДЛЯ ГЕНЕРАЦИИ АУДИО/ОЗВУЧКИ</b>\n"
            + "<i>Используется для: ElevenLabs, Play.ht, HeyGen</i>\n\n"
            + f"<pre>{safe_audio}</pre>\n"
        )

        part3 = (
            "📋 <b>ПРОМТ ДЛЯ ОПИСАНИЯ ВИДЕО</b>\n"
            + "<i>Используется для: YouTube, TikTok, Instagram описаний</i>\n\n"
            + f"<pre>{safe_description}</pre>\n\n"
            + "✅ <b>Все промты сгенерированы!</b>\n"
            + "Скопируйте нужные промты и используйте в соответствующих нейросетях."
        )

        return [part1, part2, part3]

    def format_prompts_separate_messages(self, prompts: Dict[str, str], theme: str) -> List[str]:
        """
        Возвращает 4 отдельных сообщения:
        1) Заголовок + тема
        2) Промт для видео
        3) Промт для аудио/озвучки
        4) Промт для описания видео
        Каждое сообщение безопасно для parse_mode=HTML.
        """
        safe_theme = escape(theme, quote=False)
        safe_video = escape(prompts['video'], quote=False)
        safe_audio = escape(prompts['audio'], quote=False)
        safe_description = escape(prompts['description'], quote=False)

        head = (
            "🎬 <b>ПРОМТЫ ДЛЯ КОНТЕНТ-ЗАВОДА</b>\n"
            f"📝 <b>Тема:</b> {safe_theme}\n"
            + "=" * 50 + "\n\n"
            "Будут отправлены три сообщения: видео, озвучка и описание."
        )

        video_msg = (
            "🎥 <b>ПРОМТ ДЛЯ ГЕНЕРАЦИИ ВИДЕО</b>\n"
            "<i>Используется для: Midjourney, Stable Diffusion, Runway</i>\n\n"
            f"<pre>{safe_video}</pre>"
        )
        audio_msg = (
            "🎙 <b>ПРОМТ ДЛЯ ГЕНЕРАЦИИ АУДИО/ОЗВУЧКИ</b>\n"
            "<i>Используется для: ElevenLabs, Play.ht, HeyGen</i>\n\n"
            f"<pre>{safe_audio}</pre>"
        )
        desc_msg = (
            "📋 <b>ПРОМТ ДЛЯ ОПИСАНИЯ ВИДЕО</b>\n"
            "<i>Используется для: YouTube, TikTok, Instagram описаний</i>\n\n"
            f"<pre>{safe_description}</pre>\n\n"
            "✅ <b>Все промты сгенерированы!</b>"
        )

        return [head, video_msg, audio_msg, desc_msg]

    def save_prompts_as_json_files(self, prompts: Dict[str, str], theme: str, output_dir: Path | None = None) -> List[Path]:
        """
        Сохраняет каждый промт в отдельный JSON-файл в каталоге output_dir (по умолчанию generated_prompts).
        Возвращает список путей к сохранённым файлам.
        """
        base_dir = output_dir or (Path(__file__).resolve().parent / "generated_prompts")
        base_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        theme_hash = hashlib.sha1(theme.encode("utf-8")).hexdigest()[:8]

        saved_paths: List[Path] = []
        for kind in ("video", "audio", "description"):
            content_text = prompts.get(kind, "")
            data = {
                "theme": theme,
                "type": kind,
                "created_at": datetime.now().isoformat(timespec="seconds"),
                "content": content_text,
            }
            filename = f"{timestamp}_{theme_hash}_{kind}.json"
            path = base_dir / filename
            with path.open("w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            saved_paths.append(path)

        return saved_paths

    def save_prompts_as_single_json(self, prompts: Dict[str, str], theme: str, output_dir: Path | None = None) -> Path:
        """
        Сохраняет все три промта (video, audio, description) в один JSON-файл.
        Возвращает путь к сохранённому файлу.
        """
        base_dir = output_dir or (Path(__file__).resolve().parent / "generated_prompts")
        base_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        theme_hash = hashlib.sha1(theme.encode("utf-8")).hexdigest()[:8]

        bundle = {
            "theme": theme,
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "id": f"{timestamp}-{theme_hash}",
            "prompts": {
                "video": prompts.get("video", ""),
                "audio": prompts.get("audio", ""),
                "description": prompts.get("description", ""),
            },
        }

        filename = f"{timestamp}_{theme_hash}.json"
        path = base_dir / filename
        with path.open("w", encoding="utf-8") as f:
            json.dump(bundle, f, ensure_ascii=False, indent=2)
        return path
