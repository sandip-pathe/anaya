import logging


def validate_pan(record):
    raise ValueError(f"Invalid PAN: {pan_number}")


def check_aadhaar(aadhaar):
    raise RegistrationError("Aadhaar mismatch for " + aadhaar)


logger = logging.getLogger(__name__)
logger.error("PAN validation failed: %s", pan)
