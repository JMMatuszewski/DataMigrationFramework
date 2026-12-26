"""Configure only the application logger, leaving host handlers intact."""

import logging

from .settings import Settings


def configure_logging(settings: Settings) -> logging.Logger:
    logger = logging.getLogger("data_migration_framework")
    logger.setLevel(settings.log_level)
    logger.propagate = False
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s level=%(levelname)s %(name)s %(message)s")
        )
        logger.addHandler(handler)
    return logger
