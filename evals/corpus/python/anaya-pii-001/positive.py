import logging

logger = logging.getLogger(__name__)
logger.info("Customer email: %s", customer_email)
print("User phone:", user_phone)
logger.error("Lookup failed for account_number %s", acct)
