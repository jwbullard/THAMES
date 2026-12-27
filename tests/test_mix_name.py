"""The mix name is cleaned the same way for the page, the folder and the saved design."""

from types import SimpleNamespace

import pytest

from app.windows.panels.mix_design_panel import MixDesignPanel


@pytest.mark.parametrize('typed, used', [
    ('cem151-w32', 'cem151-w32'),
    (' my/mix 1 ', 'mymix1'),
    ('a:b*c?', 'abc'),
    ('Smoke-for-4.7', 'Smoke-for-4.7'),
    ('.hidden.', 'hidden'),
    ('..', ''),
    ('///', ''),
    ('', ''),
])
def test_safe_mix_name(typed, used):
    assert MixDesignPanel._safe_mix_name(typed) == used


@pytest.fixture
def page(tmp_path):
    """The parts of the Mix Design page that handle the name, on an empty operations folder."""
    records = set()
    p = MixDesignPanel.__new__(MixDesignPanel)
    p.typed = ''
    p.mix_name_entry = SimpleNamespace(get_text=lambda: p.typed)
    p.mix_name_status_label = SimpleNamespace(set_markup=lambda text: setattr(p, 'status', text))
    p.create_mix_button = SimpleNamespace(set_sensitive=lambda on: setattr(p, 'can_create', on))
    p.service_container = SimpleNamespace(
        config_manager=SimpleNamespace(directories=SimpleNamespace(operations_path=tmp_path)),
        operation_service=SimpleNamespace(get_by_name=lambda name: name if name in records else None))
    p.records = records
    return p


@pytest.mark.parametrize('typed, status', [
    ('Smoke-4.7', 'Available'),
    ('my mix', 'Will be saved as: mymix'),
])
def test_free_name(page, typed, status):
    page.typed = typed
    assert page._validate_mix_name() and page.can_create
    assert status in page.status and 'in use' not in page.status


def test_used_name_gets_a_number(page, tmp_path):
    (tmp_path / 'Smoke-for-4.7').mkdir()
    page.records.add('Smoke-for-4.7-01')       # in the Operations list, folder gone
    page.typed = 'Smoke-for-4.7'
    assert page._validate_mix_name() and page.can_create
    assert 'Name in use. Will be saved as: Smoke-for-4.7-02' in page.status


def test_no_usable_name(page):
    page.typed = '///'
    assert not page._validate_mix_name() and not page.can_create
