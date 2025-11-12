#!/usr/bin/env python3
"""
Main application file demonstrating OpenRouter and HeyGen API integration
"""

from config import Config
from openai_client import OpenAIClient
from heygen_client import HeyGenClient


def main():
    """Main application entry point"""

    # Validate configuration
    try:
        Config.validate()
        print("✅ Configuration validated successfully")
    except ValueError as e:
        print(f"❌ Configuration error: {e}")
        print("Please create a .env file based on .env.example and add your API keys")
        return

    # Initialize clients
    print("\n🚀 Initializing API clients...")
    client = OpenAIClient(use_openrouter=True)
    print(f"📡 Using OpenRouter model: {client.model}")
    print(f"📡 Base URL: {client.base_url}")

    # Example 1: Get a text response from OpenRouter
    print("\n=== Example 1: OpenRouter Chat Completion ===")
    messages = [
        {"role": "user", "content": "Write a short greeting message for a video presentation"}
    ]

    try:
        response_text = client.get_completion_text(messages)
        print(f"🤖 AI Response: {response_text}")
    except Exception as e:
        print(f"❌ Error getting chat completion: {e}")
        return

    # Example 2: HeyGen integration (optional)
    if Config.HEYGEN_API_KEY:
        print("\n=== Example 2: HeyGen Integration (Optional) ===")
        try:
            heygen = HeyGenClient()
            print("⚠️ HeyGen API key found, but skipping demo...")
            print("You can use HeyGen features when needed")
        except Exception as e:
            print(f"⚠️ HeyGen not available: {e}")
    else:
        print("\n=== Example 2: HeyGen (Optional) ===")
        print("ℹ️ HeyGen API key not configured (optional)")

    print("\n✅ Demo completed successfully!")


if __name__ == "__main__":
    main()
