"""Keep the application's log files from taking up unbounded disk space."""

import os
from pathlib import Path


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
