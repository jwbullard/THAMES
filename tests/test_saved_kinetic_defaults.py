"""Saved kinetic defaults must not hide built-in defaults that have changed."""

import json

import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk
import pytest

from app.services import kinetic_defaults_service as kds
from app.services import kinetic_preferences_service as kps

OLD_RATE = 8.33e-7
NEW_RATE = 2.0e-9


@pytest.fixture
def make(tmp_path, monkeypatch):
    """Preferences service on a scratch folder, optionally with an old file."""
    def _make(old_entries=None):
        if old_entries is not None:
            (tmp_path / 'kinetic_defaults.json').write_text(
                json.dumps({'version': 1, 'kinetic_defaults': old_entries}))
        prefs = kps.KineticPreferencesService(tmp_path)
        monkeypatch.setattr(kps, '_kinetic_preferences_service', prefs)
        return prefs
    return _make


def builtin(phase, **changes):
    return dict(kds.get_kinetic_defaults_service().get_builtin_params(phase), **changes)


def old_glass(phase, **changes):
    """As the old editor saved it, with the loss on ignition cut to 1."""
    return builtin(phase, diffusionRateConstEarly=OLD_RATE,
                   diffusionRateConstLate=OLD_RATE, loi=1.0, **changes)


def test_defaults_saved_before_alpha5(make):
    prefs = make({
        'CA2S(am)': old_glass('CA2S(am)'),                    # untouched copy
        'CAS2(am)': old_glass('CAS2(am)', activationEnergy=5e4),  # edited
        'Quartz': builtin('Quartz', siexp=2.0),   # built-in never changed
        'Calcite': {'type': 'Thermodynamic'},     # same as built-in
    })
    found = {o.phase: o.is_old_builtin for o in prefs.find_outdated()}
    assert found == {'CA2S(am)': True, 'CAS2(am)': False}
    assert prefs.get_user_default('Quartz')['siexp'] == 2.0


def test_unused_rate_constants_are_not_a_difference(make):
    old = builtin('Gypsum', diffusionRateConstEarly=5e-6,
                  diffusionRateConstLate=5e-6)
    prefs = make({'Gypsum': old, 'Calcite': {'type': 'Thermodynamic'}})
    assert prefs.find_outdated() == []
    used = kds.get_kinetic_defaults_service().get_kinetics_for_phase('Gypsum')
    assert used.to_dict() == builtin('Gypsum')
    assert type(used).from_dict(old) == used


@pytest.mark.parametrize('phase', ['Gypsum', 'CA2S(am)'])
def test_kinetics_of_an_older_run_still_load(make, phase):
    make()
    old = builtin(phase, diffusionRateConstEarly=3e-9,
                  diffusionRateConstLate=3e-9, siexp=2.0)
    used = kds.get_kinetic_defaults_service().get_kinetics_with_override(phase, old)
    kept = {'diffusionRateConstEarly': 3e-9} if phase == 'CA2S(am)' else {}
    assert used.to_dict() == builtin(phase, siexp=2.0, **kept)


def test_old_arcanite_copy_is_recognized(make):
    old = kds.KineticDefaultsService.ALKALI_SULFATE_STANDARD['Arcanite'].to_dict()
    found, = make({'Arcanite': old}).find_outdated()
    assert found.is_old_builtin and found.builtin == {'type': 'Thermodynamic'}


@pytest.mark.parametrize('use_new, rate', [(True, NEW_RATE), (False, OLD_RATE)])
def test_answer_is_applied_and_not_asked_again(make, use_new, rate):
    prefs = make({'CA2S(am)': old_glass('CA2S(am)')})
    prefs.find_outdated()
    prefs.resolve_outdated({'CA2S(am)': use_new})
    prefs = make()  # restart
    assert prefs.find_outdated() == []
    used = kds.get_kinetic_defaults_service().get_kinetics_for_phase('CA2S(am)')
    assert used.diffusionRateConstEarly == pytest.approx(rate)


def test_later_builtin_change_is_found(make, monkeypatch):
    prefs = make()
    prefs.set_user_default('Gypsum', builtin('Gypsum', siexp=2.0))
    assert prefs.find_outdated() == []
    old = kds.KineticDefaultsService.STANDARD_DEFAULTS
    monkeypatch.setattr(kds.KineticDefaultsService, 'STANDARD_DEFAULTS', dict(
        old, Gypsum=old['Gypsum'].with_override({'activationEnergy': 1.0e4})))
    monkeypatch.setattr(kds, '_kinetic_defaults_service', None)
    found, = make().find_outdated()
    assert (found.phase, found.is_old_builtin) == ('Gypsum', False)


def test_saving_the_builtin_values_stores_nothing(make):
    prefs = make()
    prefs.set_user_default('Gypsum', builtin('Gypsum', siexp=2.0))
    assert prefs.has_user_default('Gypsum')
    prefs.set_user_default('Gypsum', builtin('Gypsum'))
    assert not prefs.has_user_default('Gypsum')


def test_export_and_import_keep_the_record(make, tmp_path):
    prefs = make()
    prefs.set_user_default('Gypsum', builtin('Gypsum', siexp=2.0))
    out = tmp_path / 'export.json'
    prefs.export_to_file(out)
    prefs.clear_all_user_defaults()
    prefs.import_from_file(out, merge=False)
    assert prefs._builtin_when_saved['Gypsum'] == builtin('Gypsum')


def _pencil(phase, params):
    from app.windows.dialogs.phase_config_dialog import PhaseConfigurationDialog
    d = PhaseConfigurationDialog(Gtk.Window(), phase, current_kinetics=params,
                                 current_affinity=[], available_phases=['Alite'],
                                 has_csh_data=False, initial_tab='kinetics')
    return d, lambda: d._on_reset_kinetics(None), d.get_kinetics_data


def _edit(phase, params):
    from app.widgets.kinetic_model_editor import KineticModelEditorDialog
    d = KineticModelEditorDialog(Gtk.Window(), phase, current_params=params)
    return d, lambda: d.response(Gtk.ResponseType.REJECT), d.get_kinetic_parameters


@pytest.mark.parametrize('dialog', [_pencil, _edit])
@pytest.mark.parametrize('phase', ['CA2S(am)', 'Quartz', 'Gypsum', 'Alite'])
def test_dialogs_return_the_builtin_values(make, dialog, phase):
    """Unchanged after OK, and after Reset even with other values saved."""
    prefs = make()
    want = builtin(phase)
    d, reset, get = dialog(phase, want)
    assert kps.same_kinetics(get(), want)
    d.destroy()

    saved = dict(want, activationEnergy=12345.0)
    prefs.set_user_default(phase, saved)
    d, reset, get = dialog(phase, saved)
    assert get()['activationEnergy'] == 12345.0
    reset()
    assert kps.same_kinetics(get(), want)
    d.destroy()


@pytest.mark.parametrize('dialog', [_pencil, _edit])
def test_reset_changes_the_model_type(make, dialog):
    make()
    d, reset, get = dialog('Gypsum', {'type': 'Thermodynamic'})
    assert get() is None
    reset()
    assert kps.same_kinetics(get(), builtin('Gypsum'))
    d.destroy()


def test_question_checks_only_old_copies(make):
    from app.windows.dialogs.changed_kinetic_defaults_dialog import (
        ChangedKineticDefaultsDialog, describe_change)
    prefs = make({'CA2S(am)': old_glass('CA2S(am)'),
                  'CAS2(am)': old_glass('CAS2(am)', activationEnergy=5e4)})
    outdated = prefs.find_outdated()
    d = ChangedKineticDefaultsDialog(None, outdated)
    assert d.get_choices() == {'CA2S(am)': True, 'CAS2(am)': False}
    d.destroy()
    assert 'diffusion limit: 0.833 → 0.002' in describe_change(
        outdated[0].saved, outdated[0].builtin)


def run_kinetics(folder, phases, overrides=None):
    """Kinetics read back from a run folder; None means Thermodynamic."""
    from app.services.hydration_input_service import (
        HydrationInputConfig, HydrationInputService)
    entries = [dict({'gemphase_data': [{'gemphasename': name}]},
                    **({'kinetic_data': k} if k else {}))
               for name, k in phases.items()]
    if phases:
        (folder / 'simparams.json').write_text(
            json.dumps({'microstructure': {'phases': entries}}))
    config = HydrationInputConfig.from_dict({'kinetic_overrides': overrides or {}})
    return HydrationInputService.load_run_kinetics(folder, config)


def test_loaded_run_without_recorded_defaults(make, tmp_path):
    prefs = make()
    unscaled = {k: v * 1e6 if 'RateConst' in k else v
                for k, v in builtin('Gypsum').items() if k != 'type'}
    used = run_kinetics(tmp_path, {
        'Alite': builtin('Alite'),                      # unchanged
        'CA2S(am)': old_glass('CA2S(am)'),              # old built-in
        'CAS2(am)': None,                               # ran Thermodynamic
        'Quartz': builtin('Quartz', siexp=2.0),         # edited
        'Gypsum': dict(unscaled, type='Standard'),      # faulty Reset
        'Portlandite': None,                            # still Thermodynamic
    })
    found = {o.phase: (o.is_old_builtin, bool(o.note)) for o in prefs.compare_run(used)}
    assert found == {'CA2S(am)': (True, False), 'CAS2(am)': (True, False),
                     'Quartz': (False, False), 'Gypsum': (True, True)}


def test_deliberate_edits_are_not_questioned(make):
    """Recorded defaults separate edits from defaults that changed."""
    prefs = make()
    used = {'Quartz': builtin('Quartz', siexp=2.0),
            'CA2S(am)': old_glass('CA2S(am)')}
    then = {'Quartz': builtin('Quartz'), 'CA2S(am)': old_glass('CA2S(am)')}
    found, = prefs.compare_run(used, then)
    assert (found.phase, found.is_old_builtin) == ('CA2S(am)', True)


def test_loaded_run_is_compared_with_the_users_own_default(make):
    prefs = make()
    mine = builtin('Quartz', siexp=2.0)
    prefs.set_user_default('Quartz', mine)
    assert prefs.compare_run({'Quartz': mine}) == []
    found, = prefs.compare_run({'Quartz': builtin('Quartz')})
    assert found.builtin == mine and not found.is_old_builtin


def test_run_without_simparams_uses_its_configuration(tmp_path):
    overrides = {'Quartz': builtin('Quartz'), 'Gypsum': {'type': None}}
    assert run_kinetics(tmp_path, {}, overrides) == {'Quartz': builtin('Quartz')}


def test_recorded_defaults_survive_saving():
    from app.services.hydration_input_service import HydrationInputConfig
    config = HydrationInputConfig.from_dict(
        {'kinetic_defaults_at_run': {'Gypsum': builtin('Gypsum')}})
    again = HydrationInputConfig.from_dict(json.loads(json.dumps(config.to_dict())))
    assert again.kinetic_defaults_at_run == {'Gypsum': builtin('Gypsum')}
