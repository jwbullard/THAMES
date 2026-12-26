"""Tests for trimming oversized application logs."""

import os
import sys
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from app.utils.log_files import trim_oversized_logs

MAX = 1000


def _write(path, lines):
    path.write_bytes(b''.join(b'line %06d\n' % i for i in range(lines)))


def test_oversized_logs_keep_their_newest_whole_lines(tmp_path):
    log = tmp_path / 'thames.log'
    for p in (log, tmp_path / 'thames.log.1'):
        _write(p, 5000)
    trim_oversized_logs(log, MAX)
    for p in (log, tmp_path / 'thames.log.1'):
        lines = p.read_bytes().splitlines()
        assert p.stat().st_size <= MAX
        assert lines[-1] == b'line 004999'
        assert all(len(x) == 11 for x in lines)
        assert len(lines) > 70
    assert not list(tmp_path.glob('*.trim'))


def test_normal_and_unrelated_files_are_untouched(tmp_path):
    log = tmp_path / 'thames.log'
    _write(log, 100)                              # 1200 bytes: within slack
    other = tmp_path / 'thames-crash.log'
    _write(other, 5000)
    before = (log.read_bytes(), other.read_bytes())
    trim_oversized_logs(log, MAX)
    assert (log.read_bytes(), other.read_bytes()) == before


def test_missing_or_locked_files_do_not_raise(tmp_path):
    log = tmp_path / 'thames.log'
    trim_oversized_logs(log, MAX)
    _write(log, 5000)
    size = log.stat().st_size
    with mock.patch.object(os, 'replace', side_effect=PermissionError):
        trim_oversized_logs(log, MAX)
    assert log.stat().st_size == size
    assert not list(tmp_path.glob('*.trim'))
