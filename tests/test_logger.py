import logging
import time
from zoneinfo import ZoneInfoNotFoundError

import pytest

from qhanutils.logger import TimezoneFormatter, get_logger


def _cleanup_logger(name):
    logger = logging.getLogger(name)
    for handler in list(logger.handlers):
        handler.close()
        logger.removeHandler(handler)


class TestTimezoneFormatter:
    def test_formats_epoch_in_requested_timezone(self):
        # 2024-01-15 12:00:00 UTC
        epoch = 1705320000.0
        record = logging.LogRecord(
            name="tz_test",
            level=logging.INFO,
            pathname=__file__,
            lineno=1,
            msg="hello",
            args=(),
            exc_info=None,
        )
        record.created = epoch

        utc_fmt = TimezoneFormatter(
            "%(asctime)s %(message)s", datefmt="%Y-%m-%d %H:%M:%S", tz="UTC"
        )
        taipei_fmt = TimezoneFormatter(
            "%(asctime)s %(message)s", datefmt="%Y-%m-%d %H:%M:%S", tz="Asia/Taipei"
        )
        ny_fmt = TimezoneFormatter(
            "%(asctime)s %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
            tz="America/New_York",
        )

        assert utc_fmt.format(record) == "2024-01-15 12:00:00 hello"
        assert taipei_fmt.format(record) == "2024-01-15 20:00:00 hello"
        assert ny_fmt.format(record) == "2024-01-15 07:00:00 hello"

    def test_converter_handles_none_timestamp(self):
        fmt = TimezoneFormatter(tz="UTC")
        result = fmt.converter(None)
        assert isinstance(result, time.struct_time)

    def test_invalid_timezone_raises(self):
        with pytest.raises(ZoneInfoNotFoundError):
            TimezoneFormatter(tz="Invalid/Timezone")


class TestGetLogger:
    def test_does_not_mutate_global_formatter_converter(self):
        original_converter = logging.Formatter.converter
        name_utc = "qhanutils_test_no_global_utc"
        name_tpe = "qhanutils_test_no_global_tpe"
        try:
            logger_utc = get_logger(name_utc, tz="UTC")
            logger_tpe = get_logger(name_tpe, tz="Asia/Taipei")

            assert logging.Formatter.converter is original_converter

            # Both loggers retain their own independent timezone formatters
            epoch = 1705320000.0  # 2024-01-15 12:00:00 UTC
            rec = logging.LogRecord(
                name="cmp",
                level=logging.INFO,
                pathname=__file__,
                lineno=1,
                msg="ping",
                args=(),
                exc_info=None,
            )
            rec.created = epoch

            out_utc = logger_utc.handlers[0].formatter.format(rec)
            out_tpe = logger_tpe.handlers[0].formatter.format(rec)
            assert "2024-01-15 12:00:00" in out_utc
            assert "2024-01-15 20:00:00" in out_tpe
        finally:
            _cleanup_logger(name_utc)
            _cleanup_logger(name_tpe)

    def test_debug_level_flag(self):
        name = "qhanutils_test_level"
        try:
            logger_info = get_logger(name, debug=False)
            assert logger_info.level == logging.INFO

            logger_debug = get_logger(name, debug=True)
            assert logger_debug.level == logging.DEBUG
            # Stream handler is not duplicated on repeated calls
            assert len(logger_debug.handlers) == 1
        finally:
            _cleanup_logger(name)

    def test_file_handler_writes_and_does_not_duplicate(self, tmp_path):
        name = "qhanutils_test_file"
        log_file = tmp_path / "app.log"
        try:
            logger = get_logger(name, save_path=str(log_file), tz="UTC")
            # Second call with same save_path should not attach a duplicate FileHandler
            logger = get_logger(name, save_path=str(log_file), tz="UTC")

            file_handlers = [
                h for h in logger.handlers if isinstance(h, logging.FileHandler)
            ]
            assert len(file_handlers) == 1

            logger.info("written to disk")
            for h in file_handlers:
                h.flush()

            content = log_file.read_text(encoding="utf-8")
            assert "[I " in content
            assert "qhanutils_test_file" in content
            assert "written to disk" in content
        finally:
            _cleanup_logger(name)
