#!/usr/bin/env python3
"""
Export materials to a file, and import them into another copy of THAMES.

The file is JSON and holds everything THAMES stores about a material: its
properties, tags, phase composition, particle size distribution and, for
materials with clinker, the surface fractions and correlation data.

Kinetic parameters are not in the file, because they do not belong to a
material: they are set for each hydration run.
"""

import base64
import binascii
import json
import logging
import math
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

from pydantic import ValidationError

from app.models import MaterialCreate
from app.models.material import PHASE_FRACTION_TOLERANCE
from app.resources.app_info import APP_VERSION
from app.services.base_service import ServiceError
from app.services.material_service import MaterialService
from app.utils.operation_names import unique_name

FILE_FORMAT = 'THAMES materials'
# Raise this when a change to the file would mislead older versions of THAMES.
FORMAT_VERSION = 1

MATERIAL_FIELDS = ('name', 'description', 'source', 'notes', 'specific_gravity',
                   'specific_surface_area', 'is_clinker', 'has_clinker',
                   'particle_shape_type', 'particle_shape_set')
# The PSD table is exported as a list, so psd_custom_points is handled separately.
PSD_FIELDS = ('psd_mode', 'psd_d50', 'psd_n', 'psd_dmax', 'psd_median',
              'psd_spread', 'psd_exponent')
SURFACE_PHASES = ('c3s', 'c2s', 'c3a', 'c4af', 'k2so4', 'na2so4')
CORRELATION_NAMES = ('sil', 'c3s', 'alu', 'c3a', 'c4af', 'k2o', 'n2o')
# Names are used to name files, so these characters are replaced on import.
FORBIDDEN_IN_NAMES = '/\\:*?"<>|'


@dataclass
class ImportResult:
    """What an import did."""
    imported: List[str] = field(default_factory=list)
    renamed: List[Tuple[str, str]] = field(default_factory=list)   # (name in file, name given)
    notes: List[str] = field(default_factory=list)


@dataclass
class _CheckedMaterial:
    """A material from a file, checked and ready to store."""
    name_in_file: str
    data: MaterialCreate
    phases: List[Dict[str, float]]
    surface_fractions: Optional[Dict[str, float]]
    correlations: Dict[str, bytes]


class MaterialTransferService:
    """Writes materials to a file and reads them back."""

    def __init__(self, material_service: MaterialService,
                 known_shape_sets: Optional[Iterable[str]] = None):
        """
        Args:
            material_service: Service that stores the materials
            known_shape_sets: Particle shape sets installed here. If given, the
                import notes any material that needs a set not in this list.
        """
        self.logger = logging.getLogger('THAMES.MaterialTransferService')
        self.material_service = material_service
        self.known_shape_sets: Optional[Set[str]] = (
            set(known_shape_sets) if known_shape_sets is not None else None)

    # ========== Export ==========

    def export_materials(self, material_ids: Iterable[int], file_path: Path) -> int:
        """Write the materials to file_path. Returns how many were written."""
        materials = [self._material_to_dict(i) for i in material_ids]
        if not materials:
            raise ServiceError("No materials to export")
        for material in materials:
            # Never write a file that THAMES could not import.
            try:
                self._check_material(material)
            except (ValueError, KeyError, TypeError, AttributeError) as e:
                raise ServiceError(f"'{material['name']}' cannot be exported: {self._explain(e)}") from e
        materials.sort(key=lambda m: m['name'].lower())
        content = {
            'format': FILE_FORMAT,
            'format_version': FORMAT_VERSION,
            'thames_version': APP_VERSION,
            'exported': datetime.now().strftime('%Y-%m-%d %H:%M'),
            'materials': materials,
        }
        # Build the text first, so that an error cannot leave half a file.
        text = json.dumps(content, indent=2, ensure_ascii=False, allow_nan=False)
        Path(file_path).write_text(text + '\n', encoding='utf-8')
        self.logger.info(f"Exported {len(materials)} materials to {file_path}")
        return len(materials)

    def _material_to_dict(self, material_id: int) -> Dict[str, Any]:
        material = self.material_service.get_by_id(material_id)
        if material is None:
            raise ServiceError(f"Material {material_id} no longer exists. Refresh the list and try again.")

        result = {name: getattr(material, name) for name in MATERIAL_FIELDS}
        result['tags'] = sorted(material.tag_names)
        result['phases'] = [
            {'gem_phase_name': p.gem_phase_name, 'mass_fraction': p.mass_fraction}
            for p in material.phases
        ]
        psd = {name: getattr(material.psd_data, name) for name in PSD_FIELDS}
        points = material.psd_data.psd_custom_points
        points = json.loads(points) if points else None
        if points and isinstance(points[0], dict):    # the form that old versions stored
            points = [[p['diameter'], p['mass_fraction']] for p in points]
        psd['points_um_mass_fraction'] = points
        result['psd'] = psd

        # The data of an older material can be with the clinker it was made from.
        owner_id = self.material_service.get_clinker_data_owner_id(material_id)
        if owner_id is not None:
            surface = self.material_service.get_clinker_surface_fractions(owner_id)
            correlations = self.material_service.get_all_clinker_correlations(owner_id)
            result['clinker'] = {
                'surface_fractions': surface,
                'correlations_base64': {
                    name: base64.b64encode(data).decode('ascii')
                    for name, data in correlations.items() if data
                },
            }
        return result

    # ========== Import ==========

    def import_materials(self, file_path: Path) -> ImportResult:
        """
        Add every material in the file to the database.

        The whole file is checked first; if anything is wrong, nothing is
        stored. An existing material is never changed: if its name is taken,
        the new one gets '-01', '-02', ... added to its name.

        Raises:
            ServiceError: with a message for the user, if the file is not usable
        """
        entries = self._read_file(Path(file_path))

        checked: List[_CheckedMaterial] = []
        problems: List[str] = []
        for number, entry in enumerate(entries, start=1):
            label = f"Material {number}"
            if isinstance(entry, dict) and isinstance(entry.get('name'), str) and entry['name'].strip():
                label = f"'{entry['name'].strip()}'"
            try:
                checked.append(self._check_material(entry))
            except (ValueError, KeyError, TypeError, AttributeError) as e:
                problems.append(f"{label}: {self._explain(e)}")
        if problems:
            raise ServiceError("Nothing was imported.\n\n" + "\n".join(problems))

        result = ImportResult()
        # Compare without case: on macOS and Windows, files named after
        # "Cement" and "cement" would be the same file.
        taken = {m.name.lower() for m in self.material_service.get_all()}
        for item in checked:
            original = item.name_in_file
            name = unique_name(item.data.name, lambda n: n.lower() in taken)
            data = item.data.model_copy(update={'name': name})
            try:
                self.material_service.create(
                    data, item.phases,
                    clinker_surface_fractions=item.surface_fractions,
                    clinker_correlations=item.correlations or None)
            except ServiceError as e:
                done = ", ".join(result.imported) or "none"
                raise ServiceError(f"'{original}' could not be saved: {e}\n\n"
                                   f"Materials imported before this error: {done}") from e
            taken.add(name.lower())
            result.imported.append(name)
            if name != original:
                result.renamed.append((original, name))
            shape_set = data.particle_shape_set
            if shape_set and self.known_shape_sets is not None and shape_set not in self.known_shape_sets:
                result.notes.append(f"'{name}' uses the particle shape set '{shape_set}', "
                                    f"which is not installed here.")
        self.logger.info(f"Imported {len(result.imported)} materials from {file_path}")
        return result

    def _read_file(self, file_path: Path) -> List[Any]:
        """Read the file and return its list of materials, not yet checked."""
        def reject_constant(text):
            raise ValueError(f"{text} is not a number")
        try:
            content = json.loads(file_path.read_text(encoding='utf-8-sig'),
                                 parse_constant=reject_constant)
        except OSError as e:
            raise ServiceError(f"The file could not be read: {e.strerror or e}") from e
        except (ValueError, RecursionError) as e:
            raise ServiceError("This is not a THAMES materials file, or it is damaged.") from e

        if not isinstance(content, dict) or content.get('format') != FILE_FORMAT:
            raise ServiceError(
                "This is not a THAMES materials file. Files exported by alpha.4.7 and "
                "earlier hold only a summary of each material and cannot be imported.")
        version = content.get('format_version')
        if not isinstance(version, int) or version < 1:
            raise ServiceError("This THAMES materials file is damaged: it has no valid format version.")
        if version > FORMAT_VERSION:
            raise ServiceError(f"This file was written by a newer version of THAMES "
                               f"({content.get('thames_version', 'unknown')}). Update THAMES to import it.")
        materials = content.get('materials')
        if not isinstance(materials, list) or not materials:
            raise ServiceError("This file contains no materials.")
        return materials

    def _check_material(self, entry: Any) -> _CheckedMaterial:
        """Check one material from a file. Raises ValueError if it is not usable."""
        if not isinstance(entry, dict):
            raise ValueError("not a material")
        name = self._safe_name(entry.get('name'))
        shape_set = entry.get('particle_shape_set')
        if shape_set is not None and self._safe_name(shape_set) != shape_set:
            raise ValueError(f"the particle shape set name '{shape_set}' is not valid")

        psd = entry.get('psd')
        if not isinstance(psd, dict):
            raise ValueError("the particle size distribution is missing")
        points = self._check_points(psd.get('points_um_mass_fraction'))
        if points is None and not psd.get('psd_mode'):
            raise ValueError("the particle size distribution is empty")

        fields = {k: entry[k] for k in MATERIAL_FIELDS if entry.get(k) is not None}
        fields.update({k: psd[k] for k in PSD_FIELDS if psd.get(k) is not None})
        fields['name'] = name
        fields['tags'] = list(dict.fromkeys(
            t.strip().lower() for t in entry.get('tags') or [] if t.strip()))
        fields['psd_custom_points'] = json.dumps(points) if points is not None else None
        fields['immutable'] = False    # an imported material can always be edited
        # Say so when a value is absent; otherwise the database fills in its
        # default of 3.15, which the exported material did not have.
        fields['specific_gravity'] = entry.get('specific_gravity')
        data = MaterialCreate(**fields)

        phases = self._check_phases(entry.get('phases'))
        surface, correlations = self._check_clinker(entry.get('clinker'))
        return _CheckedMaterial(entry['name'].strip(), data, phases, surface, correlations)

    @staticmethod
    def _safe_name(value: Any) -> str:
        """The name with any character that is not allowed in a file name replaced by '-'.

        THAMES names files after materials, so a name from a file must not be
        able to lead to another folder.
        """
        if not isinstance(value, str) or not value.strip():
            raise ValueError("the name is missing")
        name = ''.join('-' if c in FORBIDDEN_IN_NAMES or not c.isprintable() else c
                       for c in value.strip())
        return '-' + name[1:] if name.startswith('.') else name

    @staticmethod
    def _number(value: Any, what: str) -> float:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f"{what} is not a number")
        return float(value)

    def _check_points(self, points: Any) -> Optional[List[List[float]]]:
        """Check the table of (diameter in micrometers, mass fraction) pairs."""
        if points is None:
            return None
        if not isinstance(points, list) or not points:
            raise ValueError("the particle size table is not valid")
        result = []
        for point in points:
            if not isinstance(point, list) or len(point) != 2:
                raise ValueError("the particle size table is not valid")
            diameter = self._number(point[0], "a particle diameter")
            fraction = self._number(point[1], "a particle size fraction")
            if diameter <= 0 or fraction < 0:
                raise ValueError("the particle size table has a diameter of zero or a negative value")
            result.append([diameter, fraction])
        if sum(p[1] for p in result) <= 0:
            raise ValueError("the particle size table has no mass in it")
        return result

    def _check_phases(self, phases: Any) -> List[Dict[str, float]]:
        if not isinstance(phases, list) or not phases:
            raise ValueError("the phase composition is missing")
        result = []
        unknown = []
        for phase in phases:
            name = phase['gem_phase_name']
            fraction = self._number(phase['mass_fraction'], f"the mass fraction of {name}")
            if not 0 <= fraction <= 1:
                raise ValueError(f"the mass fraction of {name} is not between 0 and 1")
            if self.material_service.gems_parser and name not in self.material_service.gems_parser.phases:
                unknown.append(str(name))
            result.append({'gem_phase_name': name, 'mass_fraction': fraction})
        if unknown:
            raise ValueError("this version of THAMES does not have these phases: " + ", ".join(unknown))
        names = [p['gem_phase_name'] for p in result]
        if len(set(names)) != len(names):
            raise ValueError("a phase is listed twice")
        total = sum(p['mass_fraction'] for p in result)
        if abs(total - 1.0) > PHASE_FRACTION_TOLERANCE:
            raise ValueError(f"the phase mass fractions sum to {total:.4f}, not 1")
        return result

    def _check_clinker(self, clinker: Any) -> Tuple[Optional[Dict[str, float]], Dict[str, bytes]]:
        """Check the surface fractions and the correlation data."""
        if clinker is None:
            return None, {}
        if not isinstance(clinker, dict) or not isinstance(clinker.get('surface_fractions'), dict):
            raise ValueError("the clinker data is not valid")
        given = clinker['surface_fractions']
        surface = {}
        for phase in SURFACE_PHASES:
            value = given.get(phase)
            surface[phase] = self._number(0.0 if value is None else value, f"the surface fraction of {phase}")
            if not 0 <= surface[phase] <= 1:
                raise ValueError(f"the surface fraction of {phase} is not between 0 and 1")
        total = sum(surface.values())
        if abs(total - 1.0) > 0.01:    # the same limit as ClinkerExtension
            raise ValueError(f"the clinker surface fractions sum to {total:.4f}, not 1")

        correlations = {}
        for name, text in (clinker.get('correlations_base64') or {}).items():
            if name not in CORRELATION_NAMES:
                raise ValueError(f"unknown correlation data '{name}'")
            try:
                data = base64.b64decode(text, validate=True)
                # The data is a table of numbers: a count N, then N pairs.
                # The microstructure program reads it without further checks.
                values = [float(v) for v in data.split()]
            except (binascii.Error, TypeError, ValueError) as e:
                raise ValueError(f"the correlation data '{name}' is damaged") from e
            if (not values or not all(math.isfinite(v) for v in values)
                    or values[0] < 1 or len(values) != 2 * values[0] + 1):
                raise ValueError(f"the correlation data '{name}' is damaged")
            correlations[name] = data
        return surface, correlations

    @staticmethod
    def _explain(error: Exception) -> str:
        """A short message for the user."""
        if isinstance(error, ValidationError):
            return "; ".join(f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}" for e in error.errors())
        if isinstance(error, (KeyError, TypeError, AttributeError)):
            return "part of the data is missing or has the wrong type"
        return str(error)
