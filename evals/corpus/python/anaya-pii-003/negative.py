import logging

logger = logging.getLogger(__name__)


def validate_registration(record):
    if not record.get("pan_hash"):
        logger.error("PAN validation failed: hash missing")
    raise ValueError("Registration record incomplete")
