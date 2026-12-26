"""The application log (thames.log): where it is, and how large it may get."""

import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

MAX_LOG_BYTES = 10 * 1024 * 1024
LOG_BACKUPS = 3


def logs_directory() -> Path:
    """Log folder in the user's data directory (no app imports, to stay early)."""
    if os.name == 'nt':
        base = Path(os.environ.get('LOCALAPPDATA', Path.home() / 'AppData' / 'Local'))
    elif sys.platform == 'darwin':
        base = Path.home() / 'Library' / 'Application Support'
    else:
        base = Path.home() / '.local' / 'share'
    return base / 'THAMES' / 'logs'


def setup_logging() -> Path:
    """Send log messages to thames.log and the console; returns the log path.

    Must run before app.application is imported: that import creates the
    service container, which updates the database. Errors logged before this
    call reach only the console, which packaged builds do not have.
    """
    logs_dir = logs_directory()
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_file = logs_dir / 'thames.log'
    trim_oversized_logs(log_file, MAX_LOG_BYTES)
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            # Rotate so the log can't grow without bound
            RotatingFileHandler(log_file, mode='a', maxBytes=MAX_LOG_BYTES,
                                backupCount=LOG_BACKUPS, encoding='utf-8'),
            logging.StreamHandler(sys.stdout),
        ],
        force=True,  # override any earlier basicConfig (e.g. third-party imports)
    )
    return log_file


def trim_oversized_logs(log_file: Path, max_bytes: int) -> None:
    """Cut log_file and its rotated backups down to their last max_bytes.

    Rotation limits only new output. A log that grew before rotation existed
    (380 MB in one case) becomes a backup and then stays until enough newer
    backups push it out, which can take years. Call this before opening
    the log. The newest lines are kept; a file that cannot be changed is left
    alone, because logging must never stop the application from starting.
    """
    for path in [log_file, *log_file.parent.glob(log_file.name + '.[0-9]*')]:
        tmp = path.with_name(path.name + '.trim')
        try:
            # Rotation can overshoot by one record, so allow some slack
            if path.is_symlink() or path.stat().st_size <= 2 * max_bytes:
                continue
            with open(path, 'rb') as src, open(tmp, 'wb') as dst:
                src.seek(-max_bytes, os.SEEK_END)
                src.readline()  # drop the partial first line
                dst.write(src.read(max_bytes))
            os.replace(tmp, path)
        except OSError:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass
