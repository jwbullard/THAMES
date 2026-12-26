#!/usr/bin/env python3
"""
Tests for saving a material and for the phase list of the material dialog.

A save must store everything or nothing, and must check the new phases, not
the stored ones: a material stored with a bad total used to be unsaveable.

Uses a temporary copy of the seed database, never the user's own.

Run with: python -m pytest tests/test_material_save.py -v
"""

import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))

import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gdk, Gtk
from sqlalchemy import text

from app.database.config import DatabaseConfig
from app.database.service import DatabaseService
from app.models import MaterialCreate, MaterialUpdate
from app.services.base_service import ServiceError
from app.services.material_service import MaterialService
from app.widgets.phase_composition_editor import PhaseCompositionEditor
from app.windows.dialogs.thames_material_dialog import MaterialDialog

GOOD = [('Alite', 0.6), ('Belite', 0.2), ('Ferrite', 0.1), ('Aluminate', 0.1)]
SURFACE = {'c3s': 0.6, 'c2s': 0.2, 'c3a': 0.1, 'c4af': 0.1, 'k2so4': 0.0, 'na2so4': 0.0}
HAS_DISPLAY = Gtk.init_check()[0]


def compositions(phases):
    return [{'gem_phase_name': n, 'mass_fraction': f} for n, f in phases]


def pump():
    while Gtk.events_pending():
        Gtk.main_iteration()


class DatabaseCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        config = DatabaseConfig()
        config.db_path = Path(self.tmp.name) / "thames.db"
        shutil.copy(ROOT / "src/data/database/thames.db", config.db_path)
        self.db = DatabaseService(config)
        self.addCleanup(lambda: self.db.engine.dispose())
        self.service = MaterialService(self.db, ROOT / "src/data/gems")
        self.id = self.service.create(
            MaterialCreate(name="TestMat", psd_mode='log_normal', psd_median=10.0, psd_spread=1.0),
            phase_compositions=compositions(GOOD)
        ).id

    def sql(self, statement, **params):
        with self.db.get_session() as session:
            result = session.execute(text(statement), params)
            return result.fetchall() if result.returns_rows else None

    def phases(self, material_id=None):
        return dict(self.sql("select gem_phase_name, mass_fraction from material_phase "
                             "where material_id=:i", i=material_id or self.id))

    def count(self, table):
        return self.sql(f"select count(*) from {table}")[0][0]

    def make_stuck(self):
        self.sql("update material_phase set mass_fraction=0.197571 "
                 "where material_id=:i and gem_phase_name='Belite'", i=self.id)


class TestServiceSave(DatabaseCase):
    def test_failed_update_changes_nothing(self):
        before = self.sql("select * from material where id=:i", i=self.id)
        psd_before = self.sql("select * from psd_data")
        with self.assertRaises(ServiceError):
            self.service.update(
                self.id,
                MaterialUpdate(name="Renamed", tags=["brandnewtag"], specific_gravity=2.0,
                               psd_mode='fuller', psd_exponent=0.5),
                phase_compositions=compositions([('Alite', 0.6), ('Belite', 0.3976)]))
        self.assertEqual(self.sql("select * from material where id=:i", i=self.id), before)
        self.assertEqual(self.sql("select * from psd_data"), psd_before)
        self.assertEqual(self.phases(), dict(GOOD))
        self.assertEqual(self.sql("select * from tag where name='brandnewtag'"), [])

    def test_stuck_material_can_be_repaired(self):
        self.make_stuck()
        self.service.update(self.id, MaterialUpdate(name="TestMat"),
                            phase_compositions=compositions(GOOD))
        self.assertEqual(self.phases(), dict(GOOD))

    def test_failed_create_stores_nothing(self):
        tables = ('material', 'psd_data', 'material_phase', 'tag', 'clinker_extension')
        before = [self.count(t) for t in tables]
        for phases, surface in (([('Alite', 0.5)], SURFACE), (GOOD, dict(SURFACE, c3s=0.1))):
            with self.assertRaises(ServiceError):
                self.service.create(
                    MaterialCreate(name="Bad", tags=["brandnewtag"], psd_mode='fuller',
                                   psd_exponent=0.5, is_clinker=True),
                    phase_compositions=compositions(phases),
                    clinker_surface_fractions=surface)
        self.assertEqual([self.count(t) for t in tables], before)

    def test_clinker_data_is_saved(self):
        new = self.service.create(
            MaterialCreate(name="Clk", psd_mode='fuller', psd_exponent=0.5, is_clinker=True),
            phase_compositions=compositions(GOOD), clinker_surface_fractions=SURFACE,
            clinker_correlations={'sil': b'abc'})
        self.service.update(new.id, MaterialUpdate(name="Clk"),
                            clinker_surface_fractions=dict(SURFACE, c3s=0.5, c2s=0.3),
                            clinker_correlations={'c3s': b'xyz'})
        self.assertEqual(self.service.get_clinker_surface_fractions(new.id)['c2s'], 0.3)
        self.assertEqual(self.service.get_clinker_correlation(new.id, 'sil'), b'abc')
        self.assertEqual(self.service.get_clinker_correlation(new.id, 'c3s'), b'xyz')

    def test_shared_psd_record_is_not_changed(self):
        psd = self.sql("select psd_data_id from material where id=:i", i=self.id)[0][0]
        other = self.service.create(MaterialCreate(name="Other", psd_data_id=psd),
                                    phase_compositions=compositions(GOOD))
        self.service.update(self.id, MaterialUpdate(psd_median=20.0))
        self.assertEqual(self.service.get_by_id(other.id).psd_data.psd_median, 10.0)
        self.assertEqual(self.service.get_by_id(self.id).psd_data.psd_median, 20.0)


@unittest.skipUnless(HAS_DISPLAY, "needs a display")
class TestDialogSave(DatabaseCase):
    def dialog(self):
        dialog = MaterialDialog(None, self.service, mode='edit',
                                material=self.service.get_by_id(self.id))
        self.addCleanup(dialog.destroy)
        self.errors = []
        dialog._show_error = self.errors.append
        dialog.phase_editor._show_error = self.errors.append
        return dialog

    def set_fraction(self, editor, name, value):
        row = [r[0] for r in editor.store].index(name)
        editor._on_fraction_edited(None, str(row), str(value))

    def test_blocked_save_then_corrected_save(self):
        dialog = self.dialog()
        psds = self.count('psd_data')
        for bad in (0.1, 0.1976):  # Far off, and inside the old 0.01 dialog tolerance
            self.set_fraction(dialog.phase_editor, 'Belite', bad)
            self.assertFalse(dialog._save_material())
            self.assertEqual(self.phases(), dict(GOOD))
        self.set_fraction(dialog.phase_editor, 'Belite', 0.25)
        self.set_fraction(dialog.phase_editor, 'Alite', 0.55)
        self.assertTrue(dialog._save_material(), self.errors)
        self.assertEqual(self.phases()['Belite'], 0.25)
        self.assertEqual(self.count('psd_data'), psds)

    def test_stuck_material_normalized_and_saved(self):
        self.make_stuck()
        dialog = self.dialog()
        self.assertFalse(dialog._save_material())
        dialog.phase_editor.normalize_btn.clicked()
        self.assertTrue(dialog._save_material(), self.errors)
        self.assertAlmostEqual(sum(self.phases().values()), 1.0, places=12)

    def test_removing_all_phases_is_saved(self):
        dialog = self.dialog()
        for name, _ in GOOD:
            dialog.phase_editor.remove_phase(name)
        self.assertTrue(dialog._save_material(), self.errors)
        self.assertEqual(self.phases(), {})


@unittest.skipUnless(HAS_DISPLAY, "needs a display")
class TestPhaseList(unittest.TestCase):
    def setUp(self):
        self.editor = PhaseCompositionEditor(mock.Mock())
        self.errors = []
        self.editor._show_error = self.errors.append
        self.window = Gtk.Window()
        self.addCleanup(self.window.destroy)
        self.window.add(self.editor)

    def fill(self, phases):
        self.editor.set_composition([{'phase_name': n, 'mass_fraction': f} for n, f in phases])

    def check_list_matches(self):
        shown = {r[0]: r[1] for r in self.editor.store}
        self.assertEqual(shown, {p['phase_name']: p['mass_fraction'] for p in self.editor.phases})
        return shown

    def test_edit_in_sorted_list_changes_the_right_phase(self):
        self.fill(GOOD)
        self.editor.store.set_sort_column_id(1, Gtk.SortType.ASCENDING)
        row = [r[0] for r in self.editor.store].index('Belite')
        self.editor._on_fraction_edited(None, str(row), '0.05')
        self.assertEqual(self.check_list_matches(), dict(GOOD, Belite=0.05))

    def start_edit(self, new_text):
        self.window.show_all()
        pump()
        column, entries = self.editor.treeview.get_column(1), []
        column.get_cells()[0].connect('editing-started', lambda r, e, p: entries.append(e))
        self.editor.treeview.set_cursor(Gtk.TreePath(0), column, True)
        entries[0].set_text(new_text)
        return entries[0]

    @staticmethod
    def click_away(entry):
        # Sent directly: a test window does not get the keyboard focus
        event = Gdk.Event.new(Gdk.EventType.FOCUS_CHANGE)
        event.focus_change.window = entry.get_window()
        event.focus_change.in_ = 0
        entry.event(event)

    def test_click_away_keeps_typed_value(self):
        self.fill([('Alite', 0.6), ('Belite', 0.25)])
        self.click_away(self.start_edit('0.75'))
        # Before the main loop runs again, as when Save is clicked at once
        self.assertTrue(self.editor.is_valid_composition()[0])
        pump()
        self.assertEqual(self.check_list_matches(), {'Alite': 0.75, 'Belite': 0.25})
        self.assertEqual(self.errors, [])

    def test_escape_discards_typed_value(self):
        self.fill([('Alite', 0.6)])
        entry = self.start_edit('0.75')
        entry.set_property('editing-canceled', True)
        entry.editing_done()
        entry.remove_widget()
        pump()
        self.assertEqual(self.check_list_matches(), {'Alite': 0.6})

    def test_invalid_text_reports_once(self):
        self.fill([('Alite', 0.6)])
        self.click_away(self.start_edit('nan'))
        pump()
        self.assertEqual(len(self.errors), 1)
        self.assertEqual(self.check_list_matches(), {'Alite': 0.6})

    def test_normalize_keeps_ratios(self):
        self.fill([('Alite', 0.59), ('Belite', 0.2), ('Ferrite', 0.1), ('Aluminate', 0.09)])
        self.editor.set_clinker_source(1, "clk", ['Alite', 'Belite'])
        self.editor.store.set_sort_column_id(1, Gtk.SortType.DESCENDING)
        self.editor.normalize_btn.clicked()  # 0.98: no confirmation
        shown = self.check_list_matches()
        self.assertAlmostEqual(sum(shown.values()), 1.0, places=12)
        self.assertAlmostEqual(shown['Alite'] / shown['Aluminate'], 0.59 / 0.09, places=9)
        self.assertAlmostEqual(self.editor.clinker_fraction_spinner.get_value(), 0.79 / 0.98, places=9)

    def test_normalize_far_from_one_asks(self):
        for answer, expected in ((Gtk.ResponseType.NO, 0.8), (Gtk.ResponseType.YES, 1.0)):
            self.fill([('Alite', 0.6), ('Belite', 0.2)])
            with mock.patch.object(Gtk.MessageDialog, 'run', return_value=answer) as run:
                self.editor.normalize_btn.clicked()
            run.assert_called_once()
            self.assertAlmostEqual(self.editor.get_total_mass_fraction(), expected, places=12)

    def test_normalize_empty_list(self):
        self.editor.normalize_btn.clicked()
        self.assertEqual(len(self.errors), 1)

    def test_read_only(self):
        self.assertFalse(PhaseCompositionEditor(mock.Mock(), editable=False).normalize_btn.get_sensitive())


if __name__ == '__main__':
    unittest.main()
