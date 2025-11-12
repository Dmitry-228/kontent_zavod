from typing import Dict, Optional
from pathlib import Path
from datetime import datetime
import hashlib
import json

from openai_client import OpenAIClient
from config import Config


class PostWriter:
    """
    Генератор полноценных текстов постов на основе сгенерированных промтов.
    Использует ChatGPT-модель через OpenRouter.
    """

    def __init__(self, model: Optional[str] = None):
        self.model = model or Config.OPENROUTER_CHATGPT_MODEL
        self.client = OpenAIClient(use_openrouter=True, model=self.model)

    def generate_post_text(self, theme: str, prompts: Dict[str, str]) -> str:
        """
        Генерирует связный текст поста на основе трех промтов.
        Возвращает чистый текст поста (без служебных комментариев).
        """
        system = (
            "Ты — профессиональный копирайтер и SMM-редактор. "
            "На основе входных материалов составь законченное, читабельное и увлекательное описание поста на русском языке. "
            "Стиль: живой, информативный, без воды. Учитывай, что текст пойдет в соцсети."
        )
        user = (
            f"Тема: {theme}\n\n"
            "Материалы:\n"
            f"[ПРОМТ ВИДЕО]\n{prompts.get('video','')}\n\n"
            f"[ПРОМТ ОЗВУЧКИ]\n{prompts.get('audio','')}\n\n"
            f"[ПРОМТ ОПИСАНИЯ]\n{prompts.get('description','')}\n\n"
            "Собери итоговый пост с такой структурой:\n"
            "1) Заголовок (1 строка, цепляющий)\n"
            "2) Текст (5–10 коротких абзацев или маркированных пунктов)\n"
            "3) Хэштеги (8–12)\n\n"
            "Требования:\n"
            "- Никаких служебных пометок, выдавай только готовый контент.\n"
            "- Без HTML/Markdown разметки.\n"
            "- Содержательно опирайся на материалы, но делай текст цельным и законченным.\n"
        )
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
        return self.client.get_completion_text(messages)

    def save_post_json(self, theme: str, prompts: Dict[str, str], post_text: str, output_dir: Optional[Path] = None) -> Path:
        """
        Сохраняет итоговый пост и исходные промты в один JSON-файл.
        Возвращает путь к файлу.
        """
        base_dir = output_dir or (Path(__file__).resolve().parent / "generated_posts")
        base_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        theme_hash = hashlib.sha1(theme.encode("utf-8")).hexdigest()[:8]
        filename = f"{timestamp}_{theme_hash}_post.json"
        path = base_dir / filename

        bundle = {
            "id": f"{timestamp}-{theme_hash}",
            "theme": theme,
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "model": self.model,
            "prompts": {
                "video": prompts.get("video", ""),
                "audio": prompts.get("audio", ""),
                "description": prompts.get("description", ""),
            },
            "post_text": post_text,
        }
        with path.open("w", encoding="utf-8") as f:
            json.dump(bundle, f, ensure_ascii=False, indent=2)
        return path

    # === Работа с JSON-бандлом промтов ===
    @staticmethod
    def load_prompts_bundle(path: Path) -> Dict:
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict) or "prompts" not in data:
            raise ValueError("JSON bundle must contain 'prompts' object")
        if not isinstance(data["prompts"], dict):
            raise ValueError("'prompts' must be a dict with keys: video, audio, description")
        return data

    def generate_post_text_from_bundle(self, bundle: Dict) -> str:
        theme = bundle.get("theme", "Без темы")
        prompts = bundle.get("prompts", {})
        return self.generate_post_text(theme, prompts)

    def save_post_json_from_bundle(self, bundle: Dict, post_text: str, output_dir: Optional[Path] = None) -> Path:
        base_dir = output_dir or (Path(__file__).resolve().parent / "generated_posts")
        base_dir.mkdir(parents=True, exist_ok=True)

        bundle_id = bundle.get("id")
        theme = bundle.get("theme", "Без темы")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        theme_hash = hashlib.sha1(theme.encode("utf-8")).hexdigest()[:8]
        filename = f"{timestamp}_{theme_hash}_post.json" if not bundle_id else f"{bundle_id}_post.json"
        path = base_dir / filename

        out = {
            "id": (bundle_id or f"{timestamp}-{theme_hash}"),
            "theme": theme,
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "model": self.model,
            "prompts": bundle.get("prompts", {}),
            "post_text": post_text,
            "source_bundle": filename.replace("_post.json", ".json") if bundle_id else None,
        }
        with path.open("w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=2)
        return path

    # === Фабрика по ключу модели ===
    @classmethod
    def for_model_key(cls, model_key: str) -> "PostWriter":
        key = (model_key or "").strip().lower()
        if key == "deepseek":
            return cls(model=Config.OPENROUTER_DEEPSEEK_MODEL)
        if key == "grok":
            return cls(model=Config.OPENROUTER_GROK_MODEL)
        # default: chatgpt
        return cls(model=Config.OPENROUTER_CHATGPT_MODEL)

    @staticmethod
    def generate_post_text_with_fallback(theme: str, prompts: Dict[str, str], preferred_key: str) -> tuple[str, str]:
        """
        Пытается сгенерировать пост, используя предпочитаемую модель,
        при ошибках провайдера (403 регион, invalid model id и т.п.) падает на следующий вариант.
        Возвращает (post_text, used_model_key).
        """
        preferred_key = (preferred_key or "chatgpt").lower()
        fallback_order = {
            "grok": ["grok", "deepseek", "chatgpt"],
            "deepseek": ["deepseek", "chatgpt", "grok"],
            "chatgpt": ["chatgpt", "deepseek", "grok"],
        }
        order = fallback_order.get(preferred_key, ["chatgpt", "deepseek", "grok"])

        last_exc: Exception | None = None
        for key in order:
            try:
                writer = PostWriter.for_model_key(key)
                text = writer.generate_post_text(theme, prompts)
                return text, key
            except Exception as e:
                emsg = str(e).lower()
                # Пропускаем типичные ошибки поставщиков/регионов/невалидных моделей
                provider_issue = any(s in emsg for s in [
                    "not a valid model id",
                    "not available in your region",
                    "provider returned error",
                    "403",
                    "400",
                ])
                if provider_issue:
                    last_exc = e
                    continue
                # Иные ошибки — пробрасываем
                raise
        # Все варианты исчерпаны
        raise RuntimeError(f"All providers failed. Last error: {last_exc}")


