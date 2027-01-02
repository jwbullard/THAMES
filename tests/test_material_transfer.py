#!/usr/bin/env python3
"""
Tests for exporting materials to a file and importing them elsewhere.

An import must rebuild the whole material, must not change existing ones, and
must store nothing at all when something in the file is wrong.

Uses temporary copies of the seed database, never the user's own.

Run with: python -m pytest tests/test_material_transfer.py -v
"""

import copy
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))

from sqlalchemy import text

from app.database.config import DatabaseConfig
from app.database.service import DatabaseService
from app.services.base_service import ServiceError
from app.services.material_service import MaterialService
from app.services.material_transfer_service import MaterialTransferService

MATERIAL_COLUMNS = ("specific_gravity, specific_surface_area, description, source, notes, "
                    "is_clinker, has_clinker, particle_shape_type, particle_shape_set")
PSD_COLUMNS = "psd_mode, psd_d50, psd_n, psd_dmax, psd_median, psd_spread, psd_exponent"
CLINKER_COLUMNS = ("c3s_surface_fraction, c2s_surface_fraction, c3a_surface_fraction, "
                   "c4af_surface_fraction, k2so4_surface_fraction, na2so4_surface_fraction, "
                   "correlation_sil, correlation_c3s, correlation_alu, correlation_c3a, "
                   "correlation_c4af, correlation_k2o, correlation_n2o")


class Computer:
    """A THAMES database of its own, standing in for one computer."""

    def __init__(self, folder: Path, name: str):
        config = DatabaseConfig()
        config.db_path = folder / f"{name}.db"
        shutil.copy(ROOT / "src/data/database/thames.db", config.db_path)
        self.db = DatabaseService(config)
        self.materials = MaterialService(self.db, ROOT / "src/data/gems")
        self.transfer = MaterialTransferService(self.materials, {'cement133'})

    def rows(self, sql, **values):
        with self.db.get_read_only_session() as session:
            return [tuple(r) for r in session.execute(text(sql), values)]

    def count(self):
        return self.rows("SELECT COUNT(*) FROM material")[0][0]

    def contents(self, name):
        """Everything stored about a material, read straight from the tables."""
        (key, psd_id), = self.rows("SELECT id, psd_data_id FROM material WHERE name=:n", n=name)
        points, = self.rows("SELECT psd_custom_points FROM psd_data WHERE id=:i", i=psd_id)[0]
        clinker = self.rows(f"SELECT {CLINKER_COLUMNS} FROM clinker_extension WHERE material_id=:i", i=key)
        return {
            'material': self.rows(f"SELECT {MATERIAL_COLUMNS} FROM material WHERE id=:i", i=key),
            'psd': self.rows(f"SELECT {PSD_COLUMNS} FROM psd_data WHERE id=:i", i=psd_id),
            'points': json.loads(points) if points else None,
            'phases': sorted(self.rows("SELECT gem_phase_name, mass_fraction FROM material_phase "
                                       "WHERE material_id=:i", i=key)),
            'tags': sorted(self.rows("SELECT tag FROM material_tags WHERE material_id=:i", i=key)),
            # An empty correlation and a missing one mean the same.
            'clinker': [tuple(v or None for v in row) for row in clinker],
        }


class MaterialTransferTest(unittest.TestCase):

    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder)
        self.here = Computer(self.folder, "here")
        self.there = Computer(self.folder, "there")
        self.file = self.folder / "materials.json"

    def export(self, *names):
        ids = [self.here.materials.get_by_name(n).id for n in names]
        self.here.transfer.export_materials(ids, self.file)
        return json.loads(self.file.read_text(encoding='utf-8'))

    def assert_refused(self, content, message):
        self.file.write_text(content if isinstance(content, str) else json.dumps(content), encoding='utf-8')
        before = self.there.count()
        with self.assertRaises(ServiceError) as caught:
            self.there.transfer.import_materials(self.file)
        self.assertIn(message, str(caught.exception))
        self.assertEqual(self.there.count(), before)

    def test_every_material_arrives_complete(self):
        names = [m.name for m in self.here.materials.get_all()]
        self.assertGreater(len(names), 30)
        self.export(*names)
        with self.there.db.get_session() as session:
            session.execute(text("UPDATE material SET name = 'old ' || name"))
        result = self.there.transfer.import_materials(self.file)
        self.assertEqual(sorted(result.imported), sorted(names))
        self.assertEqual(result.renamed, [])
        for name in names:
            with self.subTest(name):
                self.assertEqual(self.there.contents(name), self.here.contents(name))

    def test_taken_name_gets_a_suffix_and_original_is_unchanged(self):
        self.export('cement133')
        before = self.there.contents('cement133')
        first = self.there.transfer.import_materials(self.file)
        second = self.there.transfer.import_materials(self.file)
        self.assertEqual(first.renamed, [('cement133', 'cement133-01')])
        self.assertEqual(second.imported, ['cement133-02'])
        self.assertEqual(self.there.contents('cement133'), before)
        self.assertEqual(self.there.contents('cement133-02'), before)

    def test_imported_material_is_editable_and_has_its_own_psd(self):
        self.export('cement133')
        self.assertTrue(self.there.materials.get_by_name('cement133').immutable)
        self.there.transfer.import_materials(self.file)
        original = self.there.materials.get_by_name('cement133')
        imported = self.there.materials.get_by_name('cement133-01')
        self.assertFalse(imported.immutable)
        self.assertNotEqual(imported.psd_data_id, original.psd_data_id)

    def test_same_name_twice_in_a_file_and_names_differing_in_case(self):
        content = self.export('cement133')
        for name in ('New', 'New', 'new'):
            content['materials'].append({**content['materials'][0], 'name': name})
        del content['materials'][0]
        self.file.write_text(json.dumps(content), encoding='utf-8')
        result = self.there.transfer.import_materials(self.file)
        self.assertEqual(result.imported, ['New', 'New-01', 'new-02'])

    def test_name_cannot_lead_to_another_folder(self):
        content = self.export('cement133')
        for name, expected in (('../../evil', '-.-..-evil'), ('Slag 50/50', 'Slag 50-50'),
                               ('a\\b:c', 'a-b-c')):
            content['materials'][0]['name'] = name
            self.file.write_text(json.dumps(content), encoding='utf-8')
            result = self.there.transfer.import_materials(self.file)
            self.assertEqual(result.renamed, [(name, expected)])
        content['materials'][0]['particle_shape_set'] = '../secret'
        self.assert_refused(content, "particle shape set")

    def test_missing_shape_set_is_reported(self):
        content = self.export('cement133')
        content['materials'][0]['particle_shape_set'] = 'cement133'
        self.file.write_text(json.dumps(content), encoding='utf-8')
        self.assertEqual(self.there.transfer.import_materials(self.file).notes, [])
        content['materials'][0]['particle_shape_set'] = 'mySand'
        self.file.write_text(json.dumps(content), encoding='utf-8')
        self.assertIn('mySand', self.there.transfer.import_materials(self.file).notes[0])

    def test_one_bad_material_stops_the_whole_import(self):
        content = self.export('cement133', 'cement151')
        content['materials'][1]['phases'][0]['mass_fraction'] += 0.1
        self.assert_refused(content, "'cement151': the phase mass fractions sum to 1.1")

    def test_bad_content_is_refused(self):
        good = self.export('cement133')

        def changed(change):
            content = copy.deepcopy(good)
            change(content['materials'][0])
            return content

        cases = [
            (lambda m: m['phases'][0].update(gem_phase_name='Unobtainium'), 'Unobtainium'),
            (lambda m: m['phases'].append(m['phases'][0]), 'listed twice'),
            (lambda m: m.update(phases=[]), 'phase composition is missing'),
            (lambda m: m['phases'][0].pop('mass_fraction'), 'missing or has the wrong type'),
            (lambda m: m['phases'][0].update(mass_fraction='0.5'), 'not a number'),
            (lambda m: m.pop('psd'), 'size distribution is missing'),
            (lambda m: m['psd'].update(points_um_mass_fraction=[[1.0, -0.1]]), 'negative'),
            (lambda m: m['psd'].update(points_um_mass_fraction=[[1.0]]), 'not valid'),
            (lambda m: m['psd'].update(points_um_mass_fraction=[[1.0, 0]]), 'no mass'),
            (lambda m: m.update(specific_gravity=50), 'specific_gravity'),
            (lambda m: m.update(tags=[1]), 'missing or has the wrong type'),
            (lambda m: m.update(name='  '), 'name is missing'),
            (lambda m: m['clinker']['surface_fractions'].update(c3s=0.0), 'surface fractions sum'),
            (lambda m: m['clinker']['correlations_base64'].update(sil='????'), 'damaged'),
            (lambda m: m['clinker']['correlations_base64'].update(sil='NQowIDEK'), 'damaged'),
            (lambda m: m['clinker']['correlations_base64'].update(passwd='MQ=='), 'unknown correlation'),
        ]
        for change, message in cases:
            with self.subTest(message):
                self.assert_refused(changed(change), message)

    def test_other_files_are_refused(self):
        good = self.export('cement133')
        self.assert_refused("not json", "damaged")
        self.assert_refused(json.dumps(good).replace('3.', 'NaN, "x": 3.', 1), "damaged")
        self.assert_refused('[{"name": "cement133"}]', "alpha.4.7")
        self.assert_refused({**good, 'format_version': 2}, "newer version")
        self.assert_refused({**good, 'format_version': 'x'}, "no valid format version")
        self.assert_refused({**good, 'materials': []}, "no materials")
        with self.assertRaises(ServiceError):
            self.there.transfer.import_materials(self.folder / "missing.json")

    def test_a_material_that_could_not_be_imported_is_not_exported(self):
        with self.here.db.get_session() as session:
            session.execute(text("UPDATE material_phase SET mass_fraction = mass_fraction * 0.9"))
        with self.assertRaises(ServiceError) as caught:
            self.export('cement133')
        self.assertIn("'cement133' cannot be exported", str(caught.exception))
        self.assertFalse(self.file.exists())


if __name__ == '__main__':
    unittest.main()
