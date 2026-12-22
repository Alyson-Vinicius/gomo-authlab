
import logging
from logging.handlers import RotatingFileHandler
from .database import DATA_DIR

logger = logging.getLogger("AuthLab")
logger.setLevel(logging.INFO)
logger.propagate = False
if not logger.handlers:
    for handler in (
        logging.StreamHandler(),
        RotatingFileHandler(DATA_DIR / "security.log", maxBytes=1_000_000,
                            backupCount=3, encoding="utf-8"),
    ):
        handler.setFormatter(logging.Formatter("[%(asctime)s] [%(levelname)s] %(message)s"))
        logger.addHandler(handler)
