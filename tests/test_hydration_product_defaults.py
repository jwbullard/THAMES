"""Cement type and Reset to Suggested on the Hydration page."""

import gi
gi.require_version('Gtk', '3.0')
import pytest

from app.widgets.hydration_product_selector import HydrationProductSelectorWidget

TYPES = ["portland", "blended", "pozzolanic", "limestone", "slag"]
CARBOALUMINATES = {'C4AcH11', 'C4Ac0.5H12'}


@pytest.fixture
def selector():
    return HydrationProductSelectorWidget()


def checked(selector):
    """Products with a check mark on screen."""
    names = set()

    def add(model, path, it, data):
        if model.get_value(it, 1) and model.get_value(it, 0):
            names.add(model.get_value(it, 1))
    selector.store.foreach(add, None)
    return names


def choose(selector, cement_type):
    selector.cement_combo.set_active(TYPES.index(cement_type))


def test_limestone_and_back(selector):
    portland = set(selector.selected_products)
    choose(selector, 'limestone')
    assert selector.selected_products == portland | CARBOALUMINATES | {'Calcite'}
    choose(selector, 'portland')
    assert selector.selected_products == portland == checked(selector)


@pytest.mark.parametrize('cement_type', TYPES)
def test_every_type_can_form_sulfate_phases(selector, cement_type):
    """A type's own list is only an addition to the Portland one."""
    choose(selector, cement_type)
    assert {'CSHQ', 'Portlandite', 'ettr', 'monosulf-AlFe'} <= selector.selected_products


def test_type_change_keeps_hand_made_changes(selector):
    selector.selected_products.discard('C3AH6')
    selector.selected_products.add('Brucite')
    choose(selector, 'limestone')
    choose(selector, 'portland')
    assert 'C3AH6' not in selector.selected_products
    assert 'Brucite' in checked(selector)


def test_reset_gives_exactly_the_default(selector):
    default = set(selector.selected_products)
    selector.set_microstructure_phases(['Alite', 'Gypsum'])
    selector.set_selected_products(['Calcite'])     # as after loading a run
    selector._on_select_suggested_clicked(None)
    assert selector.selected_products == default
    assert checked(selector) == default | {'Alite', 'Gypsum'}


def test_reset_with_a_filter_active(selector):
    default = set(selector.selected_products)
    selector.search_entry.set_text('ettr')
    selector.set_selected_products(['Calcite'])
    selector._on_select_suggested_clicked(None)
    assert selector.selected_products == default
    assert checked(selector) < default
    selector.search_entry.set_text('')
    assert checked(selector) == default
