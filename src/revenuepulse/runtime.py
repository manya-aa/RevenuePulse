import logging
import time
from functools import wraps
from pathlib import Path

LOG_DIR = Path(__file__).resolve().parents[2] / "output"
LOG_DIR.mkdir(parents=True, exist_ok=True)

def configure_logging():
    logger = logging.getLogger("revenuepulse")
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    fh = logging.FileHandler(LOG_DIR/"revenuepulse.log", encoding="utf-8")
    sh = logging.StreamHandler()
    fh.setFormatter(fmt); sh.setFormatter(fmt)
    logger.addHandler(fh); logger.addHandler(sh)
    return logger

def retry(attempts=3, base_delay=2):
    def deco(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            last = None
            for i in range(attempts):
                try:
                    return fn(*args, **kwargs)
                except Exception as exc:
                    last = exc
                    if i == attempts - 1:
                        raise
                    delay = base_delay * (2 ** i)
                    logging.getLogger("revenuepulse").warning(
                        "Transient failure in %s: %s; retrying in %ss",
                        fn.__name__, exc, delay
                    )
                    time.sleep(delay)
            raise last
        return wrapped
    return deco
