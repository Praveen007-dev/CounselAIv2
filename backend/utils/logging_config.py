import logging
from typing import Optional


def configure_logging() -> logging.Logger:
    """Configure a consistent logger for the backend."""

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )
    logger = logging.getLogger("counselai")
    logger.setLevel(logging.INFO)
    return logger


LOGGER = configure_logging()
