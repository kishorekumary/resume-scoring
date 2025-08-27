from loguru import logger
import os
def setup_logging():
    logger.remove()
    logger.add(lambda msg: print(msg, end=""), level=os.getenv("LOG_LEVEL",
    "INFO"))
    return logger