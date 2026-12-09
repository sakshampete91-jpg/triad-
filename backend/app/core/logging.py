import logging
import re

SECRET_PATTERNS = [
    re.compile(r"AIza[0-9A-Za-z\-_]{20,}"),
    re.compile(r"GEMINI_API_KEY\s*=\s*\S+", re.IGNORECASE),
    re.compile(r"Bearer\s+[A-Za-z0-9\-\._~\+\/]+=*", re.IGNORECASE),
]


class SecretRedactingFilter(logging.Filter):
    """Prevent accidental credential leakage into container logs."""

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        for pattern in SECRET_PATTERNS:
            message = pattern.sub("[REDACTED_SECRET]", message)
        record.msg = message
        record.args = ()
        return True


def configure_logging(level_name: str = "INFO") -> None:
    """Configure concise structured application logging."""
    level = getattr(logging, level_name.upper(), logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    root_logger = logging.getLogger()
    redacting_filter = SecretRedactingFilter()
    for handler in root_logger.handlers:
        handler.addFilter(redacting_filter)


def get_logger(name: str) -> logging.Logger:
    """Return logger with secret-redacting protection."""
    logger = logging.getLogger(name)
    if not any(isinstance(flt, SecretRedactingFilter) for flt in logger.filters):
        logger.addFilter(SecretRedactingFilter())
    return logger
