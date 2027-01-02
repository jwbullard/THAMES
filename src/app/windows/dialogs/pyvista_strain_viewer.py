#!/usr/bin/env python3
"""
3D view of the elastic strain energy.

Shows the strain energy density of every voxel, as written to energy.img by an
elastic moduli calculation, colored from low to high energy. The 3D window and
its view, zoom and cross-section buttons come from the microstructure viewer.
"""

import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, GLib

import logging
from typing import Optional

import matplotlib
import numpy as np

from vtkmodules.vtkCommonCore import vtkLookupTable, vtkPoints
from vtkmodules.vtkCommonDataModel import vtkPolyData
from vtkmodules.vtkFiltersSources import vtkCubeSource
from vtkmodules.vtkRenderingCore import vtkActor, vtkGlyph3DMapper
from vtkmodules.util import numpy_support

from app.visualization.pyvista_3d_viewer import PyVistaViewer3D

# Before this backend version, energy.img held only one of the shear terms.
FIRST_CORRECT_BACKEND = (6, 0, 13)

# Each redraw waits this long, so that dragging a slider does not queue up many.
REDRAW_DELAY_MS = 150


class StrainEnergyView(PyVistaViewer3D):
    """The microstructure viewer's 3D window, drawing strain energy instead of phases."""

    draw = None  # the function that draws the voxels, set by the dialog

    def __init__(self):
        super().__init__()

        # These controls act on phases, which this view does not have.
        for name in ("Rendering:", "Measure:", "Phase Data", "Connectivity", "Cleanup Memory"):
            self._remove_control(self.control_panel, name)
        self.mode_combo.get_parent().remove(self.mode_combo)

    def _remove_control(self, container, text):
        """Remove the label or button that shows this text."""
        for child in container.get_children():
            if isinstance(child, Gtk.Label):
                found = child.get_text() == text
            elif isinstance(child, Gtk.Button):
                found = child.get_label() == text
            else:
                found = False
            if found:
                container.remove(child)
            elif isinstance(child, Gtk.Box):
                self._remove_control(child, text)

    def _update_visualization(self):
        """Redraw. The cross-section controls of the base class call this."""
        if self.draw:
            self.draw()


class PyVistaStrainViewer(Gtk.Dialog):
    """Dialog for viewing the strain energy of an elastic moduli calculation."""

    def __init__(self, parent_window, operation_name: str, img_file_path: Optional[str] = None):
        """
        Args:
            parent_window: Parent window
            operation_name: Name of the elastic operation
            img_file_path: Path to the energy.img file
        """
        super().__init__(
            title=f"3D Strain Energy Visualization - {operation_name}",
            parent=parent_window,
            modal=False,
            destroy_with_parent=False
        )

        self.logger = logging.getLogger('THAMES.StrainEnergyViewer')

        self.strain_data = None     # energies, indexed [x, y, z]
        self.percentiles = None     # energy at 0.0, 0.1, ... 100.0 % of the voxels
        self.voxel_size = 1.0       # micrometers
        self.backend_version = None
        self.camera_is_set = False
        self.redraw_timer = None

        self.set_default_size(1400, 900)
        self.set_border_width(10)
        self._setup_ui()
        self.add_button("Close", Gtk.ResponseType.CLOSE)
        self.connect('destroy', self._on_destroy)
        self.show_all()
        # show_all also shows the phase list, which is empty here
        self.view.phase_control_panel.hide()
        self.warning_label.hide()

        if img_file_path:
            self._load_strain_data(img_file_path)

    def _setup_ui(self):
        """Build the controls on the left and the 3D window on the right."""
        main_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.get_content_area().pack_start(main_box, True, True, 0)

        controls_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        controls_box.set_size_request(300, -1)
        main_box.pack_start(controls_box, False, False, 0)

        self.warning_label = self._wrapped_label()
        controls_box.pack_start(self.warning_label, False, False, 0)

        # Colors
        color_box = self._framed_box(controls_box, "Colors")
        cmap_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        cmap_box.pack_start(Gtk.Label(label="Colormap:"), False, False, 0)
        self.cmap_combo = Gtk.ComboBoxText()
        for name in ['hot', 'viridis', 'plasma', 'inferno', 'magma', 'coolwarm', 'jet', 'turbo']:
            self.cmap_combo.append_text(name)
        self.cmap_combo.set_active(0)
        self.cmap_combo.connect('changed', lambda combo: self._draw())
        cmap_box.pack_start(self.cmap_combo, True, True, 0)
        color_box.pack_start(cmap_box, False, False, 0)
        self.range_label = self._wrapped_label()
        color_box.pack_start(self.range_label, False, False, 0)

        # Which voxels to show
        range_box = self._framed_box(controls_box, "Voxels Shown, Ranked by Energy (%)")
        self.min_scale = self._add_scale(range_box, "From:", 0.0)
        self.max_scale = self._add_scale(range_box, "To:", 100.0)
        for label, lowest, highest in [
            ("All Voxels", 0.0, 100.0),
            ("Highest 5 %", 95.0, 100.0),
            ("Highest 1 %", 99.0, 100.0),
        ]:
            button = Gtk.Button(label=label)
            button.connect('clicked', lambda b, lo=lowest, hi=highest: self._show_range(lo, hi))
            range_box.pack_start(button, False, False, 0)

        # Statistics
        stats_box = self._framed_box(controls_box, "Strain Energy Statistics")
        self.stats_label = self._wrapped_label()
        self.stats_label.set_text("No data loaded")
        stats_box.pack_start(self.stats_label, False, False, 0)

        # 3D window
        viewer_frame = Gtk.Frame(label="3D Strain Energy")
        main_box.pack_start(viewer_frame, True, True, 0)
        self.view = StrainEnergyView()
        self.view.draw = self._draw
        viewer_frame.add(self.view)

    def _framed_box(self, parent, title):
        """Add a titled frame to parent and return the box inside it."""
        frame = Gtk.Frame(label=title)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.set_border_width(10)
        frame.add(box)
        parent.pack_start(frame, False, False, 0)
        return box

    def _wrapped_label(self):
        """Return a left-aligned label that wraps instead of widening the column."""
        label = Gtk.Label()
        label.set_line_wrap(True)
        label.set_max_width_chars(38)
        label.set_xalign(0.0)
        return label

    def _add_scale(self, parent, text, value):
        """Add a labeled slider from 0 to 100 % and return it."""
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        label = Gtk.Label(label=text)
        label.set_size_request(50, -1)
        label.set_xalign(0.0)
        scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0.0, 100.0, 0.1)
        scale.set_digits(1)
        scale.set_value(value)
        scale.connect('value-changed', lambda s: self._redraw_soon())
        box.pack_start(label, False, False, 0)
        box.pack_start(scale, True, True, 0)
        parent.pack_start(box, False, False, 0)
        return scale

    def _show_range(self, lowest, highest):
        """Move both sliders. They redraw the view."""
        self.min_scale.set_value(lowest)
        self.max_scale.set_value(highest)

    def _redraw_soon(self):
        """Redraw once the sliders have stopped moving for a moment."""
        if self.redraw_timer:
            GLib.source_remove(self.redraw_timer)
        self.redraw_timer = GLib.timeout_add(REDRAW_DELAY_MS, self._on_redraw_timer)

    def _on_redraw_timer(self):
        self.redraw_timer = None
        self._draw()
        return False  # run once

    def _on_destroy(self, widget):
        if self.redraw_timer:
            GLib.source_remove(self.redraw_timer)
            self.redraw_timer = None

    def _load_strain_data(self, img_file_path: str) -> bool:
        """Read energy.img, then draw it. Returns False if it can't be read."""
        try:
            header = {}
            with open(img_file_path, 'r') as f:
                line = f.readline()
                # Header lines look like "#THAMES:X_Size: 100" (or "X_Size: 100")
                while ':' in line or line.startswith('#'):
                    key, _, value = line.strip().removeprefix('#THAMES:').partition(':')
                    header[key.strip()] = value.strip()
                    line = f.readline()
                values = np.array((line + f.read()).split(), dtype=np.float32)

            nx, ny, nz = (int(header[key]) for key in ('X_Size', 'Y_Size', 'Z_Size'))
            if values.size != nx * ny * nz:
                raise ValueError(f"expected {nx * ny * nz:,} values but found {values.size:,}")

            # The backend writes this file with z changing fastest, unlike the
            # microstructure files, where x changes fastest.
            self.strain_data = values.reshape(nx, ny, nz)
            self.voxel_size = float(header.get('Image_Resolution', 1.0))
            self.backend_version = header.get('Version')
            self.percentiles = np.percentile(values, np.linspace(0.0, 100.0, 1001))
        except (OSError, KeyError, ValueError) as e:
            self.logger.error(f"Could not read {img_file_path}: {e}")
            self.stats_label.set_text(f"The strain energy file could not be read: {e}")
            return False

        self.logger.info(f"Loaded strain energy, {nx} x {ny} x {nz} voxels: {img_file_path}")
        self._update_statistics()
        self._warn_if_old()
        self._draw()
        return True

    def _warn_if_old(self):
        """Say so if the file comes from a backend that left out most of the energy."""
        try:
            version = tuple(int(part) for part in self.backend_version.split('.'))
        except (AttributeError, ValueError):
            return  # no readable version, so nothing can be said
        if version < FIRST_CORRECT_BACKEND:
            self.warning_label.set_markup(
                "<b>These energies are not correct.</b> They were calculated by backend "
                f"{self.backend_version}, which counted only part of the strain energy. Run the "
                "elastic calculation again to correct them. The elastic moduli are not affected.")
            self.warning_label.show()

    def _update_statistics(self):
        """Show the size of the image and the range of energies."""
        data = self.strain_data
        nx, ny, nz = data.shape
        self.stats_label.set_text(
            f"Size: {nx} × {ny} × {nz} voxels of {self.voxel_size:g} μm\n"
            f"Voxels with no energy: {100.0 * np.mean(data == 0.0):.1f} %\n\n"
            "Energy density (GJ/m³):\n"
            f"Mean: {np.mean(data, dtype=np.float64):.3g}\n"
            f"Median: {self.percentiles[500]:.3g}\n"
            f"99 % of voxels are below: {self.percentiles[990]:.3g}\n"
            f"Maximum: {self.percentiles[1000]:.3g}")

    def _voxels_to_draw(self, lowest, highest):
        """
        Return the mask of voxels in the energy range and inside the cuts, and the
        mask of those at a surface. Voxels hidden behind others need not be drawn.
        """
        shown = (self.strain_data >= lowest) & (self.strain_data <= highest)

        # Like the microstructure viewer, a cut removes the side nearer the origin.
        for axis, name in enumerate('xyz'):
            if self.view.cross_section_enabled[name]:
                cut = round(self.view.cross_section_positions[name] * shown.shape[axis])
                removed = [slice(None)] * 3
                removed[axis] = slice(0, cut)
                shown[tuple(removed)] = False

        # A voxel is buried if all six of its neighbors are shown. The padding
        # makes the voxels on the faces of the box count as being at a surface.
        padded = np.pad(shown, 1, constant_values=False)
        buried = shown.copy()
        for axis in range(3):
            for step in (-1, 1):
                buried &= np.roll(padded, step, axis=axis)[1:-1, 1:-1, 1:-1]
        return shown, shown & ~buried

    def _draw(self):
        """Draw the chosen voxels as cubes colored by their energy."""
        if self.strain_data is None:
            return

        renderer = self.view.renderer
        renderer.RemoveAllViewProps()

        lowest = self.percentiles[round(self.min_scale.get_value() * 10)]
        highest = self.percentiles[round(self.max_scale.get_value() * 10)]
        shown, surface = self._voxels_to_draw(lowest, highest)

        if surface.any():
            # A few voxels have energies far above the rest. Ending the colors at
            # the 99th percentile keeps them from making all the others look black.
            top_color = float(np.percentile(self.strain_data[shown], 99.0))
            if top_color <= lowest:
                top_color = max(float(highest), float(lowest) + 1.0e-12)
            renderer.AddActor(self._make_cubes(surface, float(lowest), top_color))
            self.range_label.set_text(
                f"{np.count_nonzero(shown):,} voxels shown.\n"
                f"Lowest color: {lowest:.3g} GJ/m³\n"
                f"Highest color: {top_color:.3g} GJ/m³ and above")
        else:
            self.range_label.set_text("No voxels are in this range.")

        size = [n * self.voxel_size for n in self.strain_data.shape]
        self.view.volume_bounds = (0, size[0], 0, size[1], 0, size[2])

        if self.camera_is_set:
            # Keep the user's rotation and zoom
            renderer.ResetCameraClippingRange()
            self.view._render_to_gtk()
        else:
            self.camera_is_set = True
            self.view._set_camera_view('isometric')  # this also renders

    def _make_cubes(self, surface, low_color, high_color):
        """Return an actor with one cube for each voxel in the mask."""
        centers = (np.argwhere(surface) + 0.5) * self.voxel_size
        points = vtkPoints()
        points.SetData(numpy_support.numpy_to_vtk(centers.astype(np.float32), deep=True))
        energies = numpy_support.numpy_to_vtk(self.strain_data[surface], deep=True)
        energies.SetName("strain_energy")
        cloud = vtkPolyData()
        cloud.SetPoints(points)
        cloud.GetPointData().SetScalars(energies)

        cube = vtkCubeSource()
        cube.SetXLength(self.voxel_size)
        cube.SetYLength(self.voxel_size)
        cube.SetZLength(self.voxel_size)

        colormap = matplotlib.colormaps[self.cmap_combo.get_active_text()]
        colors = vtkLookupTable()
        colors.SetNumberOfTableValues(256)
        for i in range(256):
            colors.SetTableValue(i, *colormap(i / 255.0))

        mapper = vtkGlyph3DMapper()
        mapper.SetInputData(cloud)
        mapper.SetSourceConnection(cube.GetOutputPort())
        mapper.ScalingOff()
        mapper.SetLookupTable(colors)
        mapper.SetScalarRange(low_color, high_color)
        mapper.ScalarVisibilityOn()

        actor = vtkActor()
        actor.SetMapper(mapper)
        return actor
