import json
import logging
import firebase_admin
from firebase_admin import credentials, messaging
from ..config import settings

logger = logging.getLogger(__name__)

_initialized = False


def _ensure_initialized() -> None:
    global _initialized
    if not _initialized:
        if settings.FIREBASE_CREDENTIALS_JSON:
            cert = credentials.Certificate(json.loads(settings.FIREBASE_CREDENTIALS_JSON))
        else:
            cert = credentials.Certificate(settings.FIREBASE_CREDENTIALS_PATH)
        firebase_admin.initialize_app(cert)
        _initialized = True


def send_checkin_notification(tokens: list[str], student_name: str, course_name: str) -> list[str]:
    try:
        _ensure_initialized()
        message = messaging.MulticastMessage(
            notification=messaging.Notification(
                title=f"{student_name} fez check-in",
                body=course_name,
            ),
            tokens=tokens,
        )
        response = messaging.send_each_for_multicast(message)
    except Exception:
        logger.exception("Failed to send check-in push notification")
        return []

    invalid_tokens = []
    for token, result in zip(tokens, response.responses):
        if not result.success:
            logger.warning(
                "Push notification failed for token %s: %s", token, result.exception
            )
            if isinstance(result.exception, messaging.UnregisteredError):
                invalid_tokens.append(token)
    return invalid_tokens
