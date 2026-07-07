import logging
import json
from logging.handlers import RotatingFileHandler


class JsonFormatter(logging.Formatter):
    def format(self, record):
        log_record = {
            "level": record.levelname,
            "message": record.getMessage(),
        }

        if hasattr(record, "extra_data"):
            log_record.update(record.extra_data)

        return json.dumps(log_record)


def get_logger(name: str):
    logger = logging.getLogger(name)

    if not logger.handlers:
        formatter = JsonFormatter()
        handler = logging.StreamHandler()
        handler.setFormatter(formatter)

        file_handler = RotatingFileHandler(
            "logs/app.log",
            maxBytes=5 * 1024 * 1024,  # 5 MB
            backupCount=3,  # keep 3 old files
        )
        file_handler.setFormatter(formatter)

        logger.addHandler(handler)
        logger.addHandler(file_handler)
        logger.setLevel(logging.INFO)

    return logger
