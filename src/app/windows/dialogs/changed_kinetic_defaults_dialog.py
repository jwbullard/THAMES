#!/usr/bin/env python3
"""
Asks about saved kinetic defaults whose built-in defaults have since changed.

Saved defaults take precedence over the built-in ones, so without this question
an improved built-in value would never reach a user who had saved the old one.
"""

import logging
from typing import Any, Callable, Dict, Optional

import gi
gi.require_version('Gtk', '3.0')
from gi.repository import GLib, Gtk, Pango

from app.services.kinetic_preferences_service import get_kinetic_preferences_service

RATE_CONSTANTS = {
    'dissolutionRateConst': 'dissolution rate',
    'diffusionRateConstEarly': 'early diffusion rate',
    'diffusionRateConstLate': 'late diffusion rate',
}


def describe_change(saved: Dict[str, Any], builtin: Dict[str, Any]) -> str:
    """One line per difference, saved value first."""
    if saved.get('type') != builtin.get('type'):
        return f"model: {saved.get('type')} → {builtin.get('type')}"

    lines = []
    for key, new in builtin.items():
        old = saved.get(key, new)
        if key == 'type' or abs(old - new) <= 1e-6 * abs(new):
            continue
        if key in RATE_CONSTANTS:
            lines.append(f"{RATE_CONSTANTS[key]}: {old * 1e6:.4g} → "
                         f"{new * 1e6:.4g} μmol/m²/s")
        else:
            lines.append(f"{key}: {old:.4g} → {new:.4g}")
    return "\n".join(lines)


SAVED_DEFAULTS_TEXT = (
    "THAMES has new built-in kinetics for the phases below, but your "
    "own saved defaults are being used instead.\n\n"
    "<b>Checked:</b> switch to the new default.   "
    "<b>Unchecked:</b> keep yours.\n\n"
    "Phases are checked if the saved values are just a copy of an old "
    "built-in default.")

LOADED_RUN_TEXT = (
    "The run you loaded used different kinetics from today's defaults for "
    "the phases below. Defaults you saved yourself count as today's "
    "defaults.\n\n"
    "<b>Checked:</b> use today's default.   "
    "<b>Unchecked:</b> keep the loaded run's values.\n\n"
    "Phases are checked if the run used an old built-in default or values "
    "known to be wrong. To keep all of the run's kinetics, click Keep All.")


class ChangedKineticDefaultsDialog(Gtk.Dialog):
    """One check box per phase: checked means switch to the new default."""

    def __init__(self, parent: Optional[Gtk.Window], outdated,
                 title: str = "Kinetic Defaults Have Changed",
                 text: str = SAVED_DEFAULTS_TEXT,
                 cancel_label: str = "Ask Me Later"):
        super().__init__(title=title, transient_for=parent, modal=True)
        self.add_button(cancel_label, Gtk.ResponseType.CANCEL)
        self.add_button("Apply", Gtk.ResponseType.OK)
        self.set_default_response(Gtk.ResponseType.OK)
        self.set_default_size(560, 420)

        box = self.get_content_area()
        box.set_spacing(10)
        for side in ('start', 'end', 'top', 'bottom'):
            getattr(box, f'set_margin_{side}')(15)

        label = Gtk.Label()
        label.set_markup(text)
        label.set_line_wrap(True)
        label.set_max_width_chars(70)
        label.set_xalign(0)
        box.pack_start(label, False, False, 0)

        rows = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.checks: Dict[str, Gtk.CheckButton] = {}
        for item in outdated:
            check = Gtk.CheckButton()
            text = Gtk.Label()
            text.set_markup(
                f"<b>{GLib.markup_escape_text(item.phase)}</b>\n<small>"
                + GLib.markup_escape_text(describe_change(item.saved, item.builtin))
                + (f"\n<b>{GLib.markup_escape_text(item.note)}</b>" if item.note else "")
                + "</small>")
            text.set_xalign(0)
            text.set_ellipsize(Pango.EllipsizeMode.END)
            check.add(text)
            check.set_active(item.is_old_builtin)
            self.checks[item.phase] = check
            rows.pack_start(check, False, False, 0)

        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scrolled.add(rows)
        box.pack_start(scrolled, True, True, 0)
        self.show_all()

    def get_choices(self) -> Dict[str, bool]:
        """Phase name -> True to use the new built-in default."""
        return {phase: c.get_active() for phase, c in self.checks.items()}


def review_changed_defaults(parent: Optional[Gtk.Window],
                            on_changed: Optional[Callable[[], None]] = None) -> None:
    """Show the dialog if any saved default is out of date."""
    prefs = get_kinetic_preferences_service()
    outdated = prefs.find_outdated()
    if not outdated:
        return

    logging.getLogger('THAMES.KineticPreferencesService').info(
        "Saved kinetic defaults with changed built-in values: "
        + ", ".join(item.phase for item in outdated))

    dialog = ChangedKineticDefaultsDialog(parent, outdated)
    response = dialog.run()
    choices = dialog.get_choices()
    dialog.destroy()
    if response == Gtk.ResponseType.OK:
        prefs.resolve_outdated(choices)
        if on_changed and any(choices.values()):
            on_changed()


def ask_about_loaded_run(parent: Optional[Gtk.Window], changed) -> Dict[str, bool]:
    """Ask, per phase, whether to replace a loaded run's kinetics by today's.

    Returns:
        Phase name -> True to use today's default; all False for Keep All
    """
    dialog = ChangedKineticDefaultsDialog(
        parent, changed, title="Loaded Run Used Different Kinetics",
        text=LOADED_RUN_TEXT, cancel_label="Keep All")
    response = dialog.run()
    choices = dialog.get_choices()
    dialog.destroy()
    if response != Gtk.ResponseType.OK:
        return {phase: False for phase in choices}
    return choices
