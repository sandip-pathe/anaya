import logging

logger = logging.getLogger(__name__)
logger.info("Customer id: %s", customer_id)
logger.info("Email masked: %s", mask_email(email))
logger.debug("Order total: %s", total)
