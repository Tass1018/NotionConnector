import logging
import sys
from logging.handlers import RotatingFileHandler

def setup_logger(name="notion_connector", log_file="notion_connector.log", level=logging.INFO):
    """
    Sets up a logger with console and file handlers.
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)

    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # Console Handler
    ch = logging.StreamHandler(sys.stdout)
    ch.setFormatter(formatter)
    logger.addHandler(ch)

    # File Handler
    fh = RotatingFileHandler(log_file, maxBytes=5*1024*1024, backupCount=2)
    fh.setFormatter(formatter)
    logger.addHandler(fh)

    return logger
