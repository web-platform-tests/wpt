# mypy: allow-untyped-defs
"""Lightweight timing instrumentation helpers.

These are used to localise where wall-clock time is spent between running
individual tests (e.g. when the browser is restarted between tests, which for
Safari means the window is closed and a new one is opened).

All output is logged at ``info`` level with a ``[timing]`` prefix and an
absolute wall-clock timestamp so that lines emitted from the manager thread and
the (separate) test runner process can be correlated and ordered after the
fact. To view them:

    ./wpt run ... 2>&1 | grep '\\[timing\\]'

and to see just the durations, sorted by longest:

    ./wpt run ... 2>&1 | grep '\\[timing\\] END' | sort -t= -k2 -rn
"""

import contextlib
import time


def _wall():
    # Absolute wall-clock time, so lines from different processes/threads can be
    # ordered relative to each other.
    return time.time()


def _fmt(t):
    # Seconds since the epoch, millisecond resolution.
    return "%.3f" % t


def log_event(logger, label, extra=None):
    """Log an instantaneous timing marker."""
    msg = f"[timing] {_fmt(_wall())} EVENT {label}"
    if extra:
        msg += f" ({extra})"
    logger.info(msg)


@contextlib.contextmanager
def log_timing(logger, label):
    """Context manager that logs the start and (labelled with elapsed time) end
    of the wrapped block.

    The end line always includes ``elapsed=<seconds>`` so it can be grepped and
    sorted numerically.
    """
    start = _wall()
    logger.info(f"[timing] {_fmt(start)} BEGIN {label}")
    try:
        yield
    finally:
        end = _wall()
        logger.info(f"[timing] {_fmt(end)} END   {label} elapsed={end - start:.3f}")
