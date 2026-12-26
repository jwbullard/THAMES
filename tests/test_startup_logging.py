"""Database-update errors at startup must reach thames.log.

The update runs while app.application is being imported, so this launches the
real src/main.py in its own process, on a throwaway user folder.
"""

import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

import matplotlib
import pytest

ROOT = Path(__file__).parent.parent
SEED_DB = ROOT / 'src' / 'data' / 'database' / 'thames.db'


def _data_dir(home):
    if os.name == 'nt':
        return home / 'THAMES'
    if sys.platform == 'darwin':
        return home / 'Library' / 'Application Support' / 'THAMES'
    return home / '.local' / 'share' / 'THAMES'


@pytest.mark.parametrize('fail', [True, False])
def test_startup_database_update_is_logged(tmp_path, fail):
    data = _data_dir(tmp_path)
    (data / 'database').mkdir(parents=True)
    db = data / 'database' / 'thames.db'
    shutil.copy(SEED_DB, db)
    if fail:
        con = sqlite3.connect(db)
        # Forget one update so that it must run, then make recording it fail
        con.execute("DELETE FROM migrations WHERE version = "
                    "'20261130_01_classf_flyash_description'")
        con.execute("CREATE TRIGGER t BEFORE INSERT ON migrations BEGIN "
                    "SELECT RAISE(ABORT, 'forced test failure'); END")
        con.commit()
        con.close()

    env = dict(os.environ, HOME=str(tmp_path), USERPROFILE=str(tmp_path),
               LOCALAPPDATA=str(tmp_path),
               MPLCONFIGDIR=matplotlib.get_cachedir())
    subprocess.run([sys.executable, str(ROOT / 'src' / 'main.py'), '--version'],
                   env=env, cwd=tmp_path, check=True, capture_output=True,
                   timeout=120)

    log = (data / 'logs' / 'thames.log').read_text(encoding='utf-8')
    assert 'VCCTL.Migrations' in log
    assert ('Migration upgrade failed at startup' in log) is fail
    assert ('forced test failure' in log) is fail
    assert ('Traceback' in log) is fail
