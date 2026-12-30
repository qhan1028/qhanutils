import logging
import math
from unittest.mock import patch

import pytest

from qhanutils.timer import TimeLabel, Timer


class TestTimeLabel:
    def test_update_tracks_min_max_avg(self):
        label = TimeLabel("step")
        label.update(0.2)
        label.update(0.5)
        label.update(0.8)

        assert label.min == pytest.approx(0.2)
        assert label.max == pytest.approx(0.8)
        assert label.avg == pytest.approx(0.5)
        assert len(label.hist) == 3

    def test_history_respects_hist_len(self):
        label = TimeLabel("window", hist_len=3)
        for val in (1.0, 2.0, 3.0, 4.0):
            label.update(val)

        assert label.hist == [2.0, 3.0, 4.0]
        assert label.avg == pytest.approx(3.0)
        assert label.min == pytest.approx(1.0)
        assert label.max == pytest.approx(4.0)

    def test_reset_restores_initial_state(self):
        label = TimeLabel("resettable")
        label.start = 100.0
        label.update(0.4)
        label.reset()

        assert label.start is None
        assert label.min == math.inf
        assert label.max == 0
        assert label.hist == []
        assert label.avg is None


class TestTimer:
    def test_anonymous_tic_toc(self):
        t = Timer(unit="s")
        with patch("qhanutils.timer.time.time", side_effect=[10.0, 12.5]):
            t.tic()
            elapsed = t.toc()

        assert elapsed == pytest.approx(2.5)

    def test_toc_without_tic_returns_none_and_logs_error(self, caplog):
        t = Timer()
        with caplog.at_level(logging.ERROR, logger="timer"):
            assert t.toc() is None
            assert t.toc("missing") is None

        assert "start time not set." in caplog.text

    def test_named_labels_and_unit_scaling(self):
        t = Timer(unit="ms")
        with patch(
            "qhanutils.timer.time.time",
            side_effect=[1.0, 1.1, 2.0, 2.3],
        ):
            t.tic("load")
            first = t.toc("load")
            t.tic("load")
            second = t.toc("load")

        assert first == pytest.approx(100.0)
        assert second == pytest.approx(300.0)

        data = t.get_data()
        assert len(data) == 1
        name, min_v, max_v, avg_v = data[0]
        assert name == "load"
        assert min_v == pytest.approx(100.0)
        assert max_v == pytest.approx(300.0)
        assert avg_v == pytest.approx(200.0)
        assert min_v <= avg_v <= max_v

    def test_init_with_predefined_labels(self):
        t = Timer(labels=["a", "b"], unit="s")
        assert set(t.labels.keys()) == {"a", "b"}
        assert isinstance(t.labels["a"], TimeLabel)

    def test_create_reset_remove_label(self, caplog):
        t = Timer()
        t.create_label("x")
        with caplog.at_level(logging.ERROR, logger="timer"):
            t.create_label("x")
        assert "label already existed." in caplog.text

        with patch("qhanutils.timer.time.time", side_effect=[1.0, 1.5]):
            t.tic("x")
            t.toc("x")
        assert t.labels["x"].avg == pytest.approx(0.5)

        t.reset_label("x")
        assert t.labels["x"].avg is None
        assert t.labels["x"].hist == []

        t.remove_label("x")
        assert "x" not in t.labels

        caplog.clear()
        with caplog.at_level(logging.ERROR, logger="timer"):
            t.reset_label("nonexistent")
            t.remove_label("nonexistent")
        assert caplog.text.count("label not exists.") == 2

    @pytest.mark.parametrize(
        ("unit", "expected_base"),
        [
            ("us", 1e-6),
            ("ms", 1e-3),
            ("s", 1),
            ("m", 60),
            ("min", 60),
            ("h", 3600),
            ("hr", 3600),
            ("d", 86400),
            ("day", 86400),
        ],
    )
    def test_valid_units(self, unit, expected_base):
        t = Timer(unit=unit)
        assert t.unit == unit
        assert t.base == pytest.approx(expected_base)

    def test_invalid_unit_logs_without_typeerror_and_falls_back_to_seconds(self, caplog):
        with caplog.at_level(logging.INFO, logger="timer"):
            t = Timer(unit="invalid_unit")

        assert t.unit == "s"
        assert t.base == 1
        assert "unit not exists: invalid_unit" in caplog.text
        assert "unit set to second." in caplog.text

        caplog.clear()
        with caplog.at_level(logging.INFO, logger="timer"):
            t.set_unit("lightyears")

        assert t.unit == "s"
        assert "unit not exists: lightyears" in caplog.text

    def test_summary_logs_formatted_table(self, caplog):
        t = Timer(unit="ms")
        with patch("qhanutils.timer.time.time", side_effect=[0.0, 0.05, 1.0, 1.15]):
            t.tic("fast")
            t.toc("fast")
            t.tic("slow")
            t.toc("slow")

        with caplog.at_level(logging.INFO, logger="timer"):
            t.summary()

        assert "Summary:" in caplog.text
        assert "fast" in caplog.text
        assert "slow" in caplog.text
        assert "(ms)" in caplog.text

    def test_get_data_handles_unmeasured_label(self):
        t = Timer(labels=["unmeasured"])
        data = t.get_data()
        assert len(data) == 1
        assert data[0][0] == "unmeasured"
        assert math.isnan(data[0][3])
