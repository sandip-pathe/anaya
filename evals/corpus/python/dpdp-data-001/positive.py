import logging

logger = logging.getLogger(__name__)
print("Aadhaar:", aadhaar)
logger.info("PAN number: %s", pan_number)
open("kyc_export.txt", "w").write(pan_number)
