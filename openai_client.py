"""
Клиент для работы с OpenAI API и OpenRouter
"""

from typing import List, Dict, Optional
from openai import OpenAI
from config import Config


class OpenAIClient:
    """Клиент для взаимодействия с OpenAI API или OpenRouter"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        base_url: Optional[str] = None,
        use_openrouter: bool = True
    ):
        """
        Инициализация клиента

        Args:
            api_key: API key (OpenRouter или OpenAI)
            model: Модель для использования
            base_url: Base URL для API (для OpenRouter)
            use_openrouter: Использовать OpenRouter (True) или OpenAI (False)
        """
        self.use_openrouter = use_openrouter

        if use_openrouter:
            self.api_key = api_key or Config.OPENROUTER_API_KEY
            self.model = model or Config.OPENROUTER_MODEL
            self.base_url = base_url or Config.OPENROUTER_BASE_URL
        else:
            self.api_key = api_key or Config.OPENAI_API_KEY
            self.model = model or Config.OPENAI_MODEL
            self.base_url = None

        if not self.api_key:
            raise ValueError("API key is required")

        # Инициализация клиента OpenAI (работает и для OpenRouter)
        if self.base_url:
            # OpenRouter через OpenAI библиотеку
            self.client = OpenAI(
                api_key=self.api_key,
                base_url=self.base_url
            )
        else:
            # Обычный OpenAI
            self.client = OpenAI(api_key=self.api_key)

    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None
    ) -> Dict:
        """
        Отправка запроса на chat completion в OpenAI

        Args:
            messages: Список сообщений с 'role' и 'content'
            temperature: Температура сэмплирования (0-2)
            max_tokens: Максимальное количество токенов для генерации

        Returns:
            Ответ от OpenAI API
        """
        try:
            kwargs = {
                "model": self.model,
                "messages": messages,
                "temperature": temperature
            }

            if max_tokens:
                kwargs["max_tokens"] = max_tokens

            # Для OpenRouter добавляем обязательные заголовки
            if self.use_openrouter:
                kwargs["extra_headers"] = {
                    "HTTP-Referer": "https://github.com/content-factory-bot",
                    "X-Title": "Content Factory Bot"
                }

            response = self.client.chat.completions.create(**kwargs)

            # Преобразуем ответ в словарь для совместимости
            return {
                "id": response.id,
                "object": response.object,
                "created": response.created,
                "model": response.model,
                "choices": [
                    {
                        "index": choice.index,
                        "message": {
                            "role": choice.message.role,
                            "content": choice.message.content
                        },
                        "finish_reason": choice.finish_reason
                    }
                    for choice in response.choices
                ],
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens
                }
            }

        except Exception as e:
            print(f"Error making request to OpenAI: {e}")
            raise

    def get_completion_text(self, messages: List[Dict[str, str]]) -> str:
        """
        Получить только текстовый ответ от chat completion

        Args:
            messages: Список сообщений

        Returns:
            Текстовое содержимое ответа ассистента
        """
        response = self.chat_completion(messages)
        return response['choices'][0]['message']['content']
