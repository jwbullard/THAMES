"""Runs that keep going, or end, while THAMES is closed."""

import json
import logging
import os

import psutil
import pytest

from app.windows.panels.operations_monitoring_panel import (
    Operation, OperationsMonitoringPanel, OperationStatus, OperationType)

HYDRATION = OperationType.HYDRATION_SIMULATION
MICRO = OperationType.MICROSTRUCTURE_GENERATION
ELASTIC = OperationType.ELASTIC_MODULI_CALCULATION


@pytest.fixture
def panel(tmp_path):
    p = OperationsMonitoringPanel.__new__(OperationsMonitoringPanel)
    p.logger = logging.getLogger('test')
    p.saved, p.followed_up = [], []
    p._overrides_checked = set()
    p._get_operation_directory = lambda op: str(tmp_path)
    p._update_operation_in_database = lambda op: p.saved.append(op.status)
    p._show_hydration_failure_dialog = lambda *a: None
    p._on_microstructure_generation_completed = lambda op: p.followed_up.append(op.name)
    p._on_elastic_moduli_calculation_completed = lambda op: p.followed_up.append(op.name)
    return p


def running(kind):
    return Operation(id='run', name='run', operation_type=kind, status=OperationStatus.RUNNING)


def write_outcome(folder, exit_code, reason):
    (folder / 'Result').mkdir(exist_ok=True)
    (folder / 'Result' / 'run_metadata.json').write_text(json.dumps(
        {'run': {'exit_code': exit_code, 'exit_reason': reason, 'success': exit_code == 0}}))


def write_progress(folder, reached, target=24):
    (folder / 'progress.json').write_text(json.dumps(
        {'time_hours': reached, 'target_time_hours': target}))


@pytest.mark.parametrize('kind', [HYDRATION, ELASTIC])
def test_finished_run_is_completed(panel, tmp_path, kind):
    write_outcome(tmp_path, 0, 'Simulation completed successfully')
    os.utime(tmp_path / 'Result' / 'run_metadata.json', (86400, 86400))
    op = running(kind)
    panel._finish_without_exit_code(op, OperationStatus.CANCELLED)
    assert op.status == OperationStatus.COMPLETED and op.progress == 1.0
    assert op.end_time.year == 1970            # when it ended, not now
    assert panel.saved == [OperationStatus.COMPLETED]
    assert panel.followed_up == (['run'] if kind == ELASTIC else [])


def test_failed_run_is_failed(panel, tmp_path):
    write_outcome(tmp_path, 1, 'GEMS failed')
    write_progress(tmp_path, 6)
    op = running(HYDRATION)
    panel._finish_without_exit_code(op, OperationStatus.CANCELLED)
    assert op.status == OperationStatus.FAILED
    assert 'GEMS failed' in op.current_step and op.progress == 0.25


def test_run_without_a_recorded_ending(panel, tmp_path):
    write_outcome(tmp_path, 0, 'in_progress')
    write_progress(tmp_path, 23.9)
    op = running(HYDRATION)
    panel._finish_without_exit_code(op, OperationStatus.CANCELLED)
    assert op.status == OperationStatus.CANCELLED
    assert op.current_step == 'Ended without finishing'


@pytest.mark.parametrize('percent, status', [
    (100, OperationStatus.COMPLETED), (92, OperationStatus.CANCELLED)])
def test_microstructure_needs_micgen_to_report_complete(panel, tmp_path, percent, status):
    """Images can exist but be cut short if micgen was killed while writing."""
    for name in ('run.thames.img', 'run.thames.pimg'):
        (tmp_path / name).write_text('x')
    (tmp_path / 'micgen_progress.json').write_text(
        'json ' + json.dumps({'step': 's', 'percent_complete': percent}))
    op = running(MICRO)
    panel._finish_without_exit_code(op, OperationStatus.CANCELLED)
    assert op.status == status
    assert panel.followed_up == (['run'] if percent == 100 else [])


def test_not_complete_while_backend_is_still_running(panel, tmp_path):
    write_outcome(tmp_path, 0, 'in_progress')
    write_progress(tmp_path, 23.9)
    assert not panel._verify_operation_completion(running(HYDRATION))
    write_outcome(tmp_path, 0, 'Simulation completed successfully')
    assert panel._verify_operation_completion(running(HYDRATION))


def test_surviving_process_is_found_and_followed(panel, tmp_path, monkeypatch):
    class Process:
        def __init__(self, pid, name, cwd, status):
            self.pid, self.info = pid, {'name': name}
            self.cwd, self.status = lambda: str(cwd), lambda: status
            self.create_time = lambda: 86400.0

    mine = Process(11, 'thames.exe', tmp_path, psutil.STATUS_STOPPED)
    monkeypatch.setattr(psutil, 'process_iter', lambda attrs: [
        Process(1, 'thames', tmp_path / 'other', 'running'), Process(2, 'python', tmp_path, 'running'), mine])
    op = running(HYDRATION)
    op.status = OperationStatus.CANCELLED      # as older versions left it
    assert panel._find_backend_processes(op) == [mine]
    panel._reattach_running_process(op, [mine])
    assert op.pid == 11 and op.start_time.year == 1970
    assert op.status == OperationStatus.PAUSED
    mine.status = lambda: 'running'
    panel._reattach_running_process(op, [mine])
    assert op.status == OperationStatus.RUNNING


def test_electrolyte_message_is_not_repeated(panel, tmp_path, monkeypatch):
    (tmp_path / 'concentration_overrides.json').write_text(json.dumps({'overrides': ['K+: 1e-06 -> 2e-04']}))
    shown = []
    monkeypatch.setattr('app.windows.panels.operations_monitoring_panel.GLib.idle_add', shown.append)
    followed = running(HYDRATION)
    panel._reattach_running_process(followed, [psutil.Process()])
    panel._check_concentration_overrides(followed)
    assert shown == []
    new = running(HYDRATION)
    new.id = 'new'
    panel._check_concentration_overrides(new)
    panel._check_concentration_overrides(new)
    assert len(shown) == 1
