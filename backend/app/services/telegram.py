import logging
import re
from typing import Optional

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)

# Regex to validate Telegram bot token format (e.g., "123456789:AaBbCcDd...")
BOT_TOKEN_PATTERN = re.compile(r"^\d{8,12}:[A-Za-z0-9_-]{30,40}$")


class TelegramService:
    """Service for sending Telegram notifications.

    Security:
        - Bot token is loaded from .env via pydantic-settings
        - Token format is validated before use
        - All API calls use HTTPS
        - Errors are logged but never expose the token
    """

    def __init__(self):
        self.settings = get_settings()
        self.bot_token = self.settings.TELEGRAM_BOT_TOKEN
        self.chat_id = self.settings.TELEGRAM_CHAT_ID
        self.base_url = "https://api.telegram.org/bot"
        self._validated = self._validate_token()

    def _validate_token(self) -> bool:
        """Validate bot token format before first use."""
        if not self.bot_token:
            logger.warning("Telegram bot token is not configured")
            return False
        if not BOT_TOKEN_PATTERN.match(self.bot_token):
            logger.warning("Telegram bot token has invalid format")
            return False
        return True

    def is_configured(self) -> bool:
        """Check if bot is configured and token is valid."""
        return bool(self.chat_id) and self._validated

    async def send_telegram_alert(self, text: str) -> bool:
        """Send a message to the configured Telegram chat asynchronously.

        Args:
            text: Message text to send (supports HTML).

        Returns:
            True if message was sent successfully, False otherwise.
        """
        if not self.is_configured():
            logger.warning("Telegram is not configured, skipping message")
            return False

        url = f"{self.base_url}{self.bot_token}/sendMessage"
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.post(
                    url,
                    json={
                        "chat_id": self.chat_id,
                        "text": text,
                        "parse_mode": "HTML",
                    },
                )
                response.raise_for_status()
                logger.info(f"Telegram message sent to chat {self.chat_id}")
                return True
        except httpx.RequestError as e:
            logger.error(f"Telegram API request error: {e}")
            return False
        except httpx.HTTPStatusError as e:
            logger.error(f"Telegram API HTTP error: {e.response.status_code} - {e.response.text}")
            return False
        except Exception as e:
            logger.error(f"Telegram API unexpected error: {e}")
            return False


telegram_service = TelegramService()


async def send_telegram_alert(text: str) -> bool:
    """Convenience function to send a Telegram alert.

    Args:
        text: Message text to send (supports HTML).

    Returns:
        True if message was sent successfully, False otherwise.
    """
    return await telegram_service.send_telegram_alert(text)