"""Show tooltips only near the visible content of labels and check buttons.

GTK shows a widget's tooltip anywhere inside its allocation. Labels, check
buttons and radio buttons are often stretched across a whole row or grid
cell, so resting the pointer in white space far from the text still raised
their tooltip. `tighten_tooltips` walks a widget tree and, for those widget
types, takes over the tooltip: it is shown only when the pointer is over the
widget's natural (content) size, placed by its alignment, plus a small margin.
"""

import logging

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

logger = logging.getLogger(__name__)

# Pixels of slack around the content, so the tooltip is not fussy to hit.
MARGIN_PX = 6

_TIGHTENED_TYPES = (Gtk.Label, Gtk.CheckButton)  # RadioButton is a CheckButton


def _span(alloc_size: int, natural: int, align: float) -> tuple:
    """Start and end of content of size `natural` aligned within `alloc_size`."""
    natural = min(natural, alloc_size)
    start = (alloc_size - natural) * align
    return start - MARGIN_PX, start + natural + MARGIN_PX


def _horizontal_align(widget: Gtk.Widget) -> float:
    if isinstance(widget, Gtk.Label):
        align = widget.get_xalign()
        # A right-to-left layout mirrors the alignment.
        if widget.get_direction() == Gtk.TextDirection.RTL:
            align = 1.0 - align
        return align
    # Check and radio buttons draw indicator + label from the start edge.
    return 1.0 if widget.get_direction() == Gtk.TextDirection.RTL else 0.0


def _vertical_align(widget: Gtk.Widget) -> float:
    if isinstance(widget, Gtk.Label):
        return widget.get_yalign()
    return 0.5


def _take_over(widget: Gtk.Widget) -> bool:
    """Move the widget's tooltip into our attribute; False if it has none.

    With no tooltip text left on the widget, GTK's own handler shows nothing,
    so returning False from our handler hides the tooltip.
    """
    markup = widget.get_tooltip_markup()
    text = widget.get_tooltip_text()
    if not markup and not text:
        return False
    if markup:
        widget.set_tooltip_markup(None)
        widget._thames_tooltip = (markup, True)
    else:
        widget.set_tooltip_text(None)
        widget._thames_tooltip = (text, False)
    widget.set_has_tooltip(True)
    return True


def _on_query_tooltip(widget, x, y, keyboard_mode, tooltip):
    # Code may set a new tooltip after we took the old one over: adopt it.
    _take_over(widget)
    text, is_markup = widget._thames_tooltip
    if not keyboard_mode:
        alloc = widget.get_allocation()
        nat_w = widget.get_preferred_width()[1]
        nat_h = widget.get_preferred_height_for_width(min(nat_w, alloc.width))[1]
        x0, x1 = _span(alloc.width, nat_w, _horizontal_align(widget))
        y0, y1 = _span(alloc.height, nat_h, _vertical_align(widget))
        if not (x0 <= x <= x1 and y0 <= y <= y1):
            return False
    if is_markup:
        tooltip.set_markup(text)
    else:
        tooltip.set_text(text)
    return True


def _tighten(widget: Gtk.Widget) -> None:
    if getattr(widget, "_thames_tooltip_tightened", False):
        return
    if not _take_over(widget):
        return
    widget.connect("query-tooltip", _on_query_tooltip)
    widget._thames_tooltip_tightened = True


def tighten_tooltips(root: Gtk.Widget) -> int:
    """Tighten tooltips on every label and check/radio button under `root`.

    A tooltip changed later by code is picked up the next time it is shown.
    Widgets created afterwards keep GTK's default behavior. Returns the
    number of widgets changed.
    """
    count = 0

    def visit(widget):
        nonlocal count
        if isinstance(widget, _TIGHTENED_TYPES) and not getattr(
                widget, "_thames_tooltip_tightened", False):
            if widget.get_tooltip_text() or widget.get_tooltip_markup():
                try:
                    _tighten(widget)
                    count += 1
                except Exception as e:  # never let a tooltip break a page
                    logger.debug(f"tighten_tooltips: skipped {widget}: {e}")
        if isinstance(widget, Gtk.Container):
            # forall also reaches internal children, e.g. a check button's label.
            widget.forall(visit)

    visit(root)
    return count
