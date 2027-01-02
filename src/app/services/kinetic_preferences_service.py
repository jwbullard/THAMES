#!/usr/bin/env python3
"""
Kinetic Preferences Service for THAMES

Manages user-configurable default kinetic parameters for GEM phases.
User preferences are stored in a JSON file and merged with built-in defaults.
"""

import json
import logging
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional, Any, List

from app.models.kinetic_parameters import (
    drop_unused,
    ParrotKillohKinetics,
    StandardKinetics,
    PozzolanicKinetics,
    KineticParameters,
)


@dataclass
class OutdatedDefault:
    """A saved default whose built-in default has changed since it was saved."""
    phase: str
    saved: Dict[str, Any]
    builtin: Dict[str, Any]
    is_old_builtin: bool  # saved values are only a copy of an old built-in
    note: str = ""  # shown to the user with the differences


def same_kinetics(a: Dict[str, Any], b: Dict[str, Any],
                  old_loi_limit: bool = False) -> bool:
    """Whether two kinetic parameter dicts describe the same model.

    Args:
        old_loi_limit: The editors used to cut the loss on ignition to 1, so
            treat larger values as 1 when comparing defaults saved back then.
    """
    if a.get('type') != b.get('type'):
        return False
    a, b = drop_unused(a), drop_unused(b)
    for key in (set(a) | set(b)) - {'type'}:
        if key not in a or key not in b:
            return False
        x, y = float(a[key]), float(b[key])
        if key == 'loi' and old_loi_limit:
            x, y = min(x, 1.0), min(y, 1.0)
        if not math.isclose(x, y, rel_tol=1e-6):
            return False
    return True


class KineticPreferencesService:
    """
    Service for managing user-defined kinetic defaults.

    User preferences are stored in:
    ~/Library/Application Support/THAMES/preferences/kinetic_defaults.json (macOS)
    %LOCALAPPDATA%/THAMES/preferences/kinetic_defaults.json (Windows)
    ~/.local/share/THAMES/preferences/kinetic_defaults.json (Linux)

    Preferences override the built-in defaults in KineticDefaultsService.
    """

    PREFERENCES_FILENAME = "kinetic_defaults.json"

    def __init__(self, preferences_dir: Optional[Path] = None):
        """
        Initialize the KineticPreferencesService.

        Args:
            preferences_dir: Optional path to preferences directory.
                           If None, uses default user data directory.
        """
        self.logger = logging.getLogger('THAMES.KineticPreferencesService')

        if preferences_dir:
            self.preferences_dir = Path(preferences_dir)
        else:
            self.preferences_dir = self._get_default_preferences_dir()

        self.preferences_file = self.preferences_dir / self.PREFERENCES_FILENAME

        # Cache of user preferences: {phase_name: kinetic_dict}
        self._user_defaults: Dict[str, Dict[str, Any]] = {}

        # Built-in default of each saved phase at the time it was saved, to
        # detect later changes. Missing for defaults saved before alpha-5.
        self._builtin_when_saved: Dict[str, Dict[str, Any]] = {}

        # Load preferences on init
        self._load_preferences()

    def _get_default_preferences_dir(self) -> Path:
        """Get the default preferences directory based on platform."""
        import sys

        if sys.platform == 'darwin':
            # macOS
            base = Path.home() / "Library" / "Application Support" / "THAMES"
        elif sys.platform == 'win32':
            # Windows
            import os
            base = Path(os.environ.get('LOCALAPPDATA', Path.home())) / "THAMES"
        else:
            # Linux and others
            base = Path.home() / ".local" / "share" / "THAMES"

        return base / "preferences"

    def _load_preferences(self) -> None:
        """Load user preferences from JSON file."""
        if not self.preferences_file.exists():
            self.logger.info(f"No user kinetic preferences file found at {self.preferences_file}")
            self._user_defaults = {}
            self._builtin_when_saved = {}
            return

        try:
            with open(self.preferences_file, 'r') as f:
                data = json.load(f)

            self._user_defaults = data.get('kinetic_defaults', {})
            self._builtin_when_saved = data.get('builtin_when_saved', {})
            self.logger.info(f"Loaded {len(self._user_defaults)} user kinetic defaults")

        except Exception as e:
            self.logger.error(f"Error loading kinetic preferences: {e}")
            self._user_defaults = {}
            self._builtin_when_saved = {}

    @staticmethod
    def _builtin(phase_name: str) -> Dict[str, Any]:
        """Current built-in default (imported here to avoid an import cycle)."""
        from app.services.kinetic_defaults_service import get_kinetic_defaults_service
        return get_kinetic_defaults_service().get_builtin_params(phase_name)

    def _file_contents(self) -> Dict[str, Any]:
        """What is written to the preferences file and to exports."""
        return {
            'version': 2,
            'kinetic_defaults': self._user_defaults,
            'builtin_when_saved': {
                phase: params for phase, params in self._builtin_when_saved.items()
                if phase in self._user_defaults}
        }

    def find_outdated(self) -> List[OutdatedDefault]:
        """
        Find saved defaults that hide a built-in default changed since then.

        Defaults saved before alpha-5 did not record the built-in value. They
        count as outdated only for phases whose built-in default is known to
        have changed; for the others today's value is recorded.
        """
        from app.services.kinetic_defaults_service import get_kinetic_defaults_service
        defaults = get_kinetic_defaults_service()

        outdated = []
        recorded = False
        for phase, saved in self._user_defaults.items():
            builtin = defaults.get_builtin_params(phase)
            before = self._builtin_when_saved.get(phase)
            if before is not None and same_kinetics(before, builtin):
                continue
            if not same_kinetics(saved, builtin):
                former = defaults.get_former_builtin_params(phase)
                if before is not None:
                    outdated.append(OutdatedDefault(phase, saved, builtin, False))
                    continue
                if former:
                    outdated.append(OutdatedDefault(
                        phase, saved, builtin,
                        any(same_kinetics(saved, f, old_loi_limit=True)
                            for f in former)))
                    continue
            self._builtin_when_saved[phase] = builtin
            recorded = True

        if recorded:
            self._save_preferences()
        return outdated

    def compare_run(
        self, used: Dict[str, Dict[str, Any]],
        defaults_at_run: Optional[Dict[str, Dict[str, Any]]] = None
    ) -> List[OutdatedDefault]:
        """
        Find phases for which an earlier run used other kinetics than a new
        run would by default.

        Args:
            used: Phase name -> kinetic parameters of the earlier run
            defaults_at_run: Defaults when that run was set up, if recorded.
                A phase whose default is still the same is left out: its
                values were chosen by the user.

        Returns:
            The differing phases; ``builtin`` holds today's default, which is
            the user's saved one if there is one
        """
        from app.services.kinetic_defaults_service import get_kinetic_defaults_service
        defaults = get_kinetic_defaults_service()
        rates = ('dissolutionRateConst', 'diffusionRateConstEarly')

        changed = []
        for phase, params in used.items():
            today = defaults.get_default_params(phase)
            if params.get('type') == today['type']:
                params = {**today, **params}  # a run may lack newer parameters
            if same_kinetics(params, today):
                continue

            # Through alpha-4.7, Reset to Defaults could pass on rate constants
            # in umol/m2/s as if they were mol/m2/s
            builtin = defaults.get_builtin_params(phase)
            former = defaults.get_former_builtin_params(phase)
            unscaled = any(
                rates[0] in b and rates[0] in params
                and all(math.isclose(params[r], b[r] * 1e6, rel_tol=1e-3)
                        for r in rates if r in b)
                for b in [builtin] + former)
            then = (defaults_at_run or {}).get(phase)
            if then is not None:
                if same_kinetics(then, today) and not unscaled:
                    continue
                former = [then]
            elif same_kinetics(today, builtin):
                former = former + [builtin]  # differs only by the old LOI limit
            changed.append(OutdatedDefault(
                phase, params, today,
                unscaled or any(same_kinetics(params, f, old_loi_limit=True)
                                for f in former),
                "Rates a million times too large, caused by an error in "
                "Reset to Defaults" if unscaled else ""))
        return changed

    def resolve_outdated(self, choices: Dict[str, bool]) -> bool:
        """
        Apply the user's answers about outdated defaults.

        Args:
            choices: Phase name -> True to use the new built-in default (the
                saved one is removed), False to keep the saved one
        """
        for phase, use_builtin in choices.items():
            if use_builtin:
                self._user_defaults.pop(phase, None)
                self._builtin_when_saved.pop(phase, None)
            else:
                self._builtin_when_saved[phase] = self._builtin(phase)
            self.logger.info(
                f"Kinetic default for {phase}: "
                f"{'new built-in default' if use_builtin else 'kept saved default'}")
        return self._save_preferences()

    def _save_preferences(self) -> bool:
        """
        Save user preferences to JSON file.

        Returns:
            True if saved successfully, False otherwise
        """
        try:
            # Ensure directory exists
            self.preferences_dir.mkdir(parents=True, exist_ok=True)

            data = self._file_contents()

            with open(self.preferences_file, 'w') as f:
                json.dump(data, f, indent=2)

            self.logger.info(f"Saved {len(self._user_defaults)} user kinetic defaults")
            return True

        except Exception as e:
            self.logger.error(f"Error saving kinetic preferences: {e}")
            return False

    def get_user_default(self, phase_name: str) -> Optional[Dict[str, Any]]:
        """
        Get user-defined default kinetics for a phase.

        Args:
            phase_name: GEM phase name

        Returns:
            Kinetic parameters dict if user has defined defaults, None otherwise
        """
        return self._user_defaults.get(phase_name)

    def set_user_default(self, phase_name: str, kinetics: Dict[str, Any]) -> bool:
        """
        Set user-defined default kinetics for a phase.

        Values equal to the built-in default are not stored (and replace any
        earlier saved ones), so the phase follows later built-in changes.

        Args:
            phase_name: GEM phase name
            kinetics: Kinetic parameters dict (must include 'type' field)

        Returns:
            True if saved successfully
        """
        if 'type' not in kinetics:
            self.logger.error(f"Kinetics dict must include 'type' field")
            return False

        builtin = self._builtin(phase_name)
        if same_kinetics(kinetics, builtin):
            return self.remove_user_default(phase_name)

        self._user_defaults[phase_name] = kinetics
        self._builtin_when_saved[phase_name] = builtin
        self.logger.info(f"Set user default for {phase_name}: {kinetics.get('type')}")
        return self._save_preferences()

    def remove_user_default(self, phase_name: str) -> bool:
        """
        Remove user-defined default for a phase (revert to built-in default).

        Args:
            phase_name: GEM phase name

        Returns:
            True if removed and saved successfully
        """
        if phase_name in self._user_defaults:
            del self._user_defaults[phase_name]
            self._builtin_when_saved.pop(phase_name, None)
            self.logger.info(f"Removed user default for {phase_name}")
            return self._save_preferences()
        return True

    def get_all_user_defaults(self) -> Dict[str, Dict[str, Any]]:
        """
        Get all user-defined kinetic defaults.

        Returns:
            Dict mapping phase names to kinetic parameters
        """
        return dict(self._user_defaults)

    def has_user_default(self, phase_name: str) -> bool:
        """
        Check if a phase has a user-defined default.

        Args:
            phase_name: GEM phase name

        Returns:
            True if user has defined a default for this phase
        """
        return phase_name in self._user_defaults

    def get_phases_with_user_defaults(self) -> List[str]:
        """
        Get list of phase names that have user-defined defaults.

        Returns:
            List of phase names
        """
        return list(self._user_defaults.keys())

    def clear_all_user_defaults(self) -> bool:
        """
        Clear all user-defined defaults.

        Returns:
            True if cleared and saved successfully
        """
        self._user_defaults = {}
        self._builtin_when_saved = {}
        return self._save_preferences()

    def export_to_file(self, export_path: Path) -> bool:
        """
        Export user preferences to a specified file.

        Args:
            export_path: Path to export file

        Returns:
            True if exported successfully
        """
        try:
            data = self._file_contents()

            with open(export_path, 'w') as f:
                json.dump(data, f, indent=2)

            self.logger.info(f"Exported kinetic preferences to {export_path}")
            return True

        except Exception as e:
            self.logger.error(f"Error exporting kinetic preferences: {e}")
            return False

    def import_from_file(self, import_path: Path, merge: bool = True) -> bool:
        """
        Import user preferences from a file.

        Args:
            import_path: Path to import file
            merge: If True, merge with existing; if False, replace all

        Returns:
            True if imported successfully
        """
        try:
            with open(import_path, 'r') as f:
                data = json.load(f)

            imported_defaults = data.get('kinetic_defaults', {})

            if merge:
                self._user_defaults.update(imported_defaults)
            else:
                self._user_defaults = imported_defaults
                self._builtin_when_saved = {}

            # The imported file's record applies to its entries, even if absent
            for phase in imported_defaults:
                self._builtin_when_saved.pop(phase, None)
            self._builtin_when_saved.update(data.get('builtin_when_saved', {}))

            self.logger.info(f"Imported {len(imported_defaults)} kinetic defaults from {import_path}")
            return self._save_preferences()

        except Exception as e:
            self.logger.error(f"Error importing kinetic preferences: {e}")
            return False


# Module-level singleton
_kinetic_preferences_service: Optional[KineticPreferencesService] = None


def get_kinetic_preferences_service() -> KineticPreferencesService:
    """Get the singleton KineticPreferencesService instance."""
    global _kinetic_preferences_service
    if _kinetic_preferences_service is None:
        _kinetic_preferences_service = KineticPreferencesService()
    return _kinetic_preferences_service
