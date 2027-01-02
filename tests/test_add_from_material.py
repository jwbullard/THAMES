#!/usr/bin/env python3
"""
Tests for Add from Material and for the clinker data that a mix needs.

A material made from a cement must carry the cement's clinker data. Without it,
micgen leaves all of the clinker as Alite, so Create Mix has to stop. Phases that
were never part of a cement become separate particles instead.

Uses temporary copies of the seed database, never the user's own.

Run with: python -m pytest tests/test_add_from_material.py -v
"""

import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

from sqlalchemy import text

from app.database.migrations import MigrationManager
from app.models import MaterialCreate
from app.services.base_service import ServiceError
from app.services.micgen_input_service import MicgenInputGenerationError, MicgenInputService
from app.services.psd_data_service import PSDDataService
from test_material_transfer import Computer

import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk
HAS_DISPLAY = Gtk.init_check()[0]


class AddFromMaterialCase(unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.computer = Computer(self.folder, "db")
        self.service = self.computer.materials
        self.generator = MicgenInputService(self.service, PSDDataService(self.computer.db))

    def sql(self, statement, **values):
        with self.computer.db.get_session() as session:
            session.execute(text(statement), values)

    def input_lines(self, *parts):
        """Lines of the micgen input for a mix of (material name, mass fraction) pairs."""
        components = []
        for name, fraction in parts:
            m = self.service.get_by_name(name)
            components.append(dict(material_id=m.id, material_name=name, mass_fraction=fraction,
                                   specific_gravity=m.specific_gravity,
                                   volume_fraction=fraction / m.specific_gravity))
        mix = SimpleNamespace(
            name='mix', components=components, water_binder_ratio=0.45, random_seed=-1,
            dispersion_factor=0, flocculation_enabled=False, flocculation_degree=0,
            resolution=1.0, system_size_x=100, system_size_y=100, system_size_z=100)
        path = self.folder / 'input.txt'
        self.generator.generate_input_file(mix, path, shape_database_path=self.folder)
        return path.read_text().splitlines()

    def distribution(self, lines):
        """Volume and surface values of the clinker phases in the DISTRIB step."""
        start = next(i for i in range(len(lines) - 1)
                     if lines[i] == '6' and lines[i + 1].startswith(str(self.folder)))
        values = [float(v) for v in lines[start + 2:start + 14]]
        return values[::2], values[1::2]


class TestPhaseVolumes(AddFromMaterialCase):
    """Materials store mass fractions, but a microstructure is made of volumes."""

    def test_volumes_give_back_the_masses(self):
        material = self.service.get_by_name('cement133')
        volumes = self.service.get_phase_volume_fractions(material)
        masses = {p.gem_phase_name: p.mass_fraction for p in material.phases}
        self.assertAlmostEqual(sum(volumes.values()), sum(masses.values()))
        weights = {n: v * self.service.gems_parser.get_phase_density(n) for n, v in volumes.items()}
        for name, weight in weights.items():
            self.assertAlmostEqual(weight / sum(weights.values()),
                                   masses[name] / sum(masses.values()))
        self.assertGreater(volumes['Gypsum'], 1.3 * masses['Gypsum'])
        self.assertLess(volumes['Ferrite'], 0.9 * masses['Ferrite'])

    def test_micgen_gets_volumes(self):
        volumes = self.service.get_phase_volume_fractions(self.service.get_by_name('cement133'))
        lines = self.input_lines(('cement133', 1.0))
        self.assertIn(f"{volumes['Gypsum'] / sum(volumes.values()):.6f}", lines)
        self.assertAlmostEqual(self.distribution(lines)[0][3], volumes['Ferrite'], places=4)

    def test_unknown_density_is_refused(self):
        material = self.service.get_by_name('cement133')
        self.service.gems_parser = None
        with self.assertRaises(ServiceError):
            self.service.get_phase_volume_fractions(material)


class TestCreateMixChecks(AddFromMaterialCase):

    def make(self, name, phases):
        return self.service.create(
            MaterialCreate(name=name, specific_gravity=3.1, psd_mode='log_normal',
                           psd_median=10.0, psd_spread=1.0),
            phase_compositions=[{'gem_phase_name': p, 'mass_fraction': f} for p, f in phases])

    def note(self, *names):
        return self.generator.check_clinker_data(
            [{'material_id': self.service.get_by_name(n).id} for n in names])

    def test_phases_without_clinker_data_are_separate_particles(self):
        self.make('typed', [('Alite', 0.7), ('Belite', 0.2), ('Calcite', 0.1)])
        lines = self.input_lines(('typed', 1.0))
        self.assertEqual(lines[lines.index('4') + 2], '0.000000')    # no clinker to divide
        alite = self.service.get_phase_volume_fractions(self.service.get_by_name('typed'))['Alite']
        self.assertEqual(lines[lines.index('4') + 6:][:3], ['3', '2', f'{alite:.6f}'])
        self.assertFalse([l for l in lines if l.startswith(str(self.folder))])
        self.assertIn("Alite and Belite in 'typed' will be placed as separate", self.note('typed'))

    def test_one_clinker_phase_needs_no_note(self):
        self.make('pure', [('Alite', 1.0)])
        self.assertIsNone(self.note('pure', 'NormalLimestone'))
        self.input_lines(('pure', 0.9), ('NormalLimestone', 0.1))

    def test_separate_phases_from_two_materials(self):
        self.make('pure alite', [('Alite', 1.0)])
        self.make('pure belite', [('Belite', 1.0)])
        self.assertIsNone(self.note('pure alite', 'pure belite'))
        self.input_lines(('pure alite', 0.6), ('pure belite', 0.4))

    def test_separate_phases_with_a_cement_are_refused(self):
        self.make('pure belite', [('Belite', 1.0)])
        with self.assertRaises(MicgenInputGenerationError) as caught:
            self.input_lines(('cement133', 0.9), ('pure belite', 0.1))
        self.assertIn("same mix as a cement or clinker ('cement133')", str(caught.exception))

    def test_cement_that_lost_its_data_is_refused(self):
        self.make('lost', [('Alite', 0.7), ('Belite', 0.3)])
        self.sql("UPDATE material SET has_clinker=1 WHERE name='lost'")
        with self.assertRaises(MicgenInputGenerationError) as caught:
            self.input_lines(('lost', 1.0))
        self.assertIn("'lost' is a cement or clinker, but", str(caught.exception))

    def test_missing_correlation_data_is_refused(self):
        self.sql("UPDATE clinker_extension SET correlation_sil=NULL")
        with self.assertRaises(MicgenInputGenerationError) as caught:
            self.input_lines(('cement133', 1.0))
        self.assertIn("'sil' correlation data", str(caught.exception))

    def test_blank_surface_fractions_are_refused(self):
        self.sql("UPDATE clinker_extension SET c3s_surface_fraction=NULL, c2s_surface_fraction=NULL, "
                 "c3a_surface_fraction=NULL, c4af_surface_fraction=NULL, k2so4_surface_fraction=NULL, "
                 "na2so4_surface_fraction=NULL")
        with self.assertRaises(MicgenInputGenerationError) as caught:
            self.input_lines(('ma157', 1.0))
        self.assertIn("'ma157' is a cement or clinker, but it does not have surface fractions", str(caught.exception))

    def test_every_shipped_material_is_accepted(self):
        for material in self.service.get_all():
            with self.subTest(material.name):
                self.assertIsNone(self.note(material.name))

    def test_linked_material_still_works(self):
        """Older materials have only a link to the clinker they came from."""
        source = self.service.get_by_name('cement152')
        self.make('linked', [('Alite', 0.7), ('Belite', 0.3)])
        self.sql("UPDATE material SET has_clinker=1, clinker_source_id=:s WHERE name='linked'", s=source.id)
        _, surface = self.distribution(self.input_lines(('linked', 1.0)))
        self.assertAlmostEqual(sum(surface), 1.0, places=2)
        # Its clinker data would be lost with the source.
        self.sql("UPDATE material SET immutable=0 WHERE id=:s", s=source.id)
        with self.assertRaises(ServiceError) as caught:
            self.service.delete(source.id)
        self.assertIn('used by: linked', str(caught.exception))

    def test_linked_material_is_exported_with_its_clinker_data(self):
        source = self.service.get_by_name('cement152')
        made = self.make('linked', [('Alite', 0.7), ('Belite', 0.3)])
        self.sql("UPDATE material SET has_clinker=1, clinker_source_id=:s WHERE name='linked'", s=source.id)
        path = self.folder / 'linked.json'
        self.computer.transfer.export_materials([made.id], path)
        other = Computer(self.folder, "other")
        other.transfer.import_materials(path)
        imported = other.materials.get_by_name('linked')
        self.assertIsNone(imported.clinker_source_id)
        self.assertEqual(other.materials.get_clinker_surface_fractions(imported.id),
                         self.service.get_clinker_surface_fractions(source.id))
        self.assertEqual(other.materials.get_clinker_data_owner_id(imported.id), imported.id)

    def test_older_particle_size_format_is_exported(self):
        made = self.make('old', [('Calcite', 1.0)])
        self.sql("UPDATE psd_data SET psd_mode='custom', psd_custom_points=:p WHERE id=:i",
                 i=made.psd_data_id,
                 p='[{"diameter": 0.5, "mass_fraction": 0.4}, {"diameter": 2.0, "mass_fraction": 0.6}]')
        path = self.folder / 'old.json'
        self.computer.transfer.export_materials([made.id], path)
        other = Computer(self.folder, "other")
        other.transfer.import_materials(path)
        self.assertEqual(other.contents('old')['points'], [[0.5, 0.4], [2.0, 0.6]])

    def test_migration_fills_only_blank_ma157_values(self):
        columns = [f"{p}_surface_fraction" for p in ('c3s', 'c2s', 'c3a', 'c4af', 'k2so4', 'na2so4')]
        rows = f"SELECT material_id, {', '.join(columns)} FROM clinker_extension ORDER BY material_id"
        expected = self.computer.rows(rows)
        ma157 = self.service.get_by_name('ma157').id
        blank = "UPDATE clinker_extension SET " + ', '.join(f"{c}=NULL" for c in columns)
        self.sql(blank + " WHERE material_id=:i", i=ma157)
        self.assertNotEqual(self.computer.rows(rows), expected)
        manager = MigrationManager(self.computer.db)
        manager._apply_ma157_surface_fractions_migration()
        self.assertEqual(self.computer.rows(rows), expected)
        # A value that the user entered stays.
        self.sql("DELETE FROM migrations WHERE version='20270101_01_ma157_surface_fractions'")
        self.sql("UPDATE clinker_extension SET c3s_surface_fraction=0.9 WHERE material_id=:i", i=ma157)
        manager._apply_ma157_surface_fractions_migration()
        self.assertEqual(self.service.get_clinker_surface_fractions(ma157)['c3s'], 0.9)


@unittest.skipUnless(HAS_DISPLAY, "needs a display")
class TestAddFromMaterial(AddFromMaterialCase):

    def dialog(self, mode='create', material=None):
        from app.windows.dialogs.thames_material_dialog import MaterialDialog
        dialog = MaterialDialog(None, self.service, mode=mode, material=material)
        self.addCleanup(dialog.destroy)
        self.errors = []
        dialog._show_error = self.errors.append
        dialog.phase_editor._show_error = self.errors.append
        return dialog

    def add(self, dialog, name, fraction):
        dialog.phase_editor.add_phases_from_material(self.service.get_by_name(name), fraction)

    def make_blend(self):
        dialog = self.dialog()
        dialog.name_entry.set_text('blend')
        self.add(dialog, 'cement133', 0.9)
        self.add(dialog, 'NormalLimestone', 0.1)
        self.assertTrue(dialog._save_material(), self.errors)
        return self.service.get_by_name('blend')

    def test_blend_from_a_cement_has_its_clinker_data(self):
        blend = self.make_blend()
        cement = self.service.get_by_name('cement133')
        self.assertTrue(blend.has_clinker)
        self.assertEqual(self.service.get_clinker_surface_fractions(blend.id),
                         self.service.get_clinker_surface_fractions(cement.id))
        self.assertEqual(self.service.get_all_clinker_correlations(blend.id),
                         self.service.get_all_clinker_correlations(cement.id))
        self.assertAlmostEqual(sum(p.mass_fraction for p in blend.phases), 1.0, places=6)
        lime = self.service.get_by_name('NormalLimestone')
        self.assertAlmostEqual(1 / blend.specific_gravity,
                               0.9 / cement.specific_gravity + 0.1 / lime.specific_gravity, places=3)

    def test_blend_divides_clinker_like_the_cement(self):
        self.make_blend()
        volume, surface = self.distribution(self.input_lines(('blend', 1.0)))
        volume0, surface0 = self.distribution(self.input_lines(('cement133', 1.0)))
        self.assertEqual(surface, surface0)
        for a, b in zip(volume, volume0):
            # micgen divides by the sums, so only the proportions matter
            self.assertAlmostEqual(a / sum(volume), b / sum(volume0), places=5)

    def test_blend_does_not_depend_on_its_source(self):
        dialog = self.dialog()
        dialog.name_entry.set_text('first')
        self.add(dialog, 'cement133', 1.0)
        self.assertTrue(dialog._save_material(), self.errors)
        dialog = self.dialog()
        dialog.name_entry.set_text('second')
        self.add(dialog, 'first', 1.0)
        self.assertTrue(dialog._save_material(), self.errors)
        self.service.delete(self.service.get_by_name('first').id)
        _, surface = self.distribution(self.input_lines(('second', 1.0)))
        self.assertAlmostEqual(sum(surface), 1.0, places=2)

    def test_reopening_and_saving_changes_nothing(self):
        before = self.make_blend()
        phases = {p.gem_phase_name: p.mass_fraction for p in before.phases}
        contents = self.computer.contents('blend')
        dialog = self.dialog('edit', before)
        self.assertTrue(dialog._save_material(), self.errors)
        after = self.service.get_by_name('blend')
        self.assertEqual({p.gem_phase_name: p.mass_fraction for p in after.phases}, phases)
        self.assertEqual(self.computer.contents('blend')['clinker'], contents['clinker'])
        self.assertEqual(after.clinker_source_id, before.clinker_source_id)

    def test_second_clinker_is_refused(self):
        dialog = self.dialog()
        self.add(dialog, 'cement133', 0.5)
        before = [dict(p) for p in dialog.phase_editor.phases]
        self.add(dialog, 'cement151', 0.5)
        self.assertIn('only one source', self.errors[0])
        self.assertEqual(dialog.phase_editor.phases, before)
        self.add(dialog, 'cement133', 0.5)
        self.assertEqual(len(self.errors), 1)
        self.assertAlmostEqual(dialog.phase_editor.get_total_mass_fraction(), 1.0, places=6)

    def test_removing_the_clinker_removes_its_data(self):
        dialog = self.dialog()
        dialog.name_entry.set_text('limestone only')
        self.add(dialog, 'cement133', 0.5)
        for phase in [p['phase_name'] for p in dialog.phase_editor.phases]:
            dialog.phase_editor.remove_phase(phase)
        self.add(dialog, 'NormalLimestone', 1.0)
        self.assertTrue(dialog._save_material(), self.errors)
        saved = self.service.get_by_name('limestone only')
        self.assertFalse(saved.has_clinker)
        self.assertIsNone(self.service.get_clinker_extension(saved.id))


if __name__ == '__main__':
    unittest.main()
