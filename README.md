# qhanutils

Personal Python utilities providing a lightweight labeled `Timer` and a timezone-aware `get_logger` helper.

## Installation

Install from source (Python 3.9+):

```bash
pip install .
```

Or in editable mode with test dependencies:

```bash
pip install -e ".[dev]"
```

## Usage

### Timer

```python
import time
from qhanutils import Timer

timer = Timer(unit="ms")
for _ in range(5):
    timer.tic("work")
    time.sleep(0.01)
    timer.toc("work")

timer.summary()
```

Supported units: `us`, `ms`, `s`, `m`, `min`, `h`, `hr`, `d`, `day`.

### Logger

```python
from qhanutils import get_logger

logger = get_logger("app", tz="Asia/Taipei", debug=False)
logger.info("Application started")
```

`get_logger` uses a custom `TimezoneFormatter` backed by the Python standard library's `zoneinfo.ZoneInfo` without mutating the global `logging.Formatter.converter`.

## Testing

```bash
pytest -v
```

## License

[MIT](LICENSE)