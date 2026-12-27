"""
    Logger - logging utility
    Written by Lin Liang-Han (qhan)
    Created at 2020.8.16
"""

from datetime import datetime, timezone
import logging
import os
import sys
from zoneinfo import ZoneInfo


class TimezoneFormatter(logging.Formatter):
    """Logging formatter that renders timestamps in a specific IANA timezone
    without mutating the global ``logging.Formatter.converter``.
    """

    def __init__(self, fmt=None, datefmt=None, style="%", tz="Asia/Taipei"):
        super().__init__(fmt=fmt, datefmt=datefmt, style=style)
        self._tz = ZoneInfo(tz)

    def converter(self, timestamp=None):
        if timestamp is None:
            utc_dt = datetime.now(timezone.utc)
        else:
            utc_dt = datetime.fromtimestamp(timestamp, tz=timezone.utc)
        return utc_dt.astimezone(self._tz).timetuple()


def get_logger(name, save_path="", tz="Asia/Taipei", debug=False):
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG if debug else logging.INFO)

    formatter = TimezoneFormatter(
        "[%(levelname)-.1s %(asctime)s %(name)-s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        tz=tz,
    )

    if len(logger.handlers) == 0:
        stream_handler = logging.StreamHandler(sys.stdout)
        stream_handler.setFormatter(formatter)
        logger.addHandler(stream_handler)

    # output logs to file
    if save_path != "":
        target_path = os.path.abspath(save_path)
        has_file_handler = any(
            isinstance(h, logging.FileHandler)
            and os.path.abspath(h.baseFilename) == target_path
            for h in logger.handlers
        )
        if not has_file_handler:
            file_handler = logging.FileHandler(save_path)
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)

    return logger
