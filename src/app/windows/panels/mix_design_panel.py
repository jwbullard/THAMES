#!/usr/bin/env python3
"""
Mix Design Panel for THAMES

Provides comprehensive mix design interface with material selection, composition calculations,
water-binder ratio optimization, and real-time validation.

Based on VCCTL v10.0.0 with THAMES-specific extensions for dynamic phase ID mapping.
"""

import gi
import logging
import random
import os
import sys
import json
import subprocess
import threading
import numpy as np
from typing import TYPE_CHECKING, Optional, Dict, Any, List, Tuple
from decimal import Decimal
from datetime import timedelta, datetime
from pathlib import Path

gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, GObject, Pango, Gdk, GLib
from app.utils.icon_utils import create_icon_image
from app.help.panel_help_button import create_panel_help_button

if TYPE_CHECKING:
    from app.windows.main_window import VCCTLMainWindow

from app.services.service_container import get_service_container
from app.services.mix_service import MixService, MixComponent, MixDesign
from app.models.material_types import MaterialType
from app.services.microstructure_service import MicrostructureParams, PhaseType
from app.services.micgen_input_service import MicgenInputGenerationError, MicgenInputService
from app.services.material_service import MaterialService
from app.services.psd_data_service import PSDDataService
from app.services.phase_color_service import PhaseColorService
from app.services.phase_id_mapping_service import CLINKER_PHASES, PhaseIdMappingService
# Import centralized validation
from app.validation import MixDesignValidator, ComponentData
from app.widgets import GradingCurveWidget


class MixDesignPanel(Gtk.Box):
    """Mix design panel with comprehensive material composition and calculation capabilities."""
    
    def __init__(self, main_window: 'VCCTLMainWindow'):
        """Initialize the mix design panel."""
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        
        self.main_window = main_window
        self.logger = logging.getLogger('THAMES.MixDesignPanel')
        self.service_container = get_service_container()
        self.mix_service = MixService(self.service_container.database_service)
        self.microstructure_service = self.service_container.microstructure_service

        # Initialize material and PSD services for micgen input generation
        self.material_service = MaterialService(self.service_container.database_service)
        self.psd_service = PSDDataService(self.service_container.database_service)
        self.micgen_input_service = MicgenInputService(self.material_service, self.psd_service)
        self.phase_color_service = PhaseColorService()
        
        # Panel state
        self.current_mix = None
        self.component_rows = []
        self.auto_calculate_enabled = True
        self.validation_timer = None
        
        # Template loading state
        self.pending_grading_template = None  # Store template to load into next grading dialog
        
        # Track current grading template names
        self._fine_aggregate_grading_template_name = None
        self._coarse_aggregate_grading_template_name = None
        
        # Material lists cache
        self.material_lists = {}
        
        # Setup UI
        self._setup_ui()
        self._connect_signals()
        self._load_material_lists()
        self._apply_aggregate_gating()

        self.logger.info("Mix design panel initialized")
    
    def _setup_ui(self) -> None:
        """Setup the mix design panel UI."""
        # Create header
        self._create_header()
        
        # Create main content area
        self._create_content_area()
        
        # Create status and actions area
        self._create_actions_area()
    
    def _create_header(self) -> None:
        """Create the panel header."""
        header_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        header_box.set_margin_top(10)
        header_box.set_margin_bottom(10)
        header_box.set_margin_left(15)
        header_box.set_margin_right(15)
        
        # Title and description
        title_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)

        title_label = Gtk.Label()
        title_label.set_markup('<span size="large" weight="bold">Mix Design</span>')
        title_label.set_halign(Gtk.Align.START)
        title_box.pack_start(title_label, False, False, 0)

        # Add context-specific help button
        help_button = create_panel_help_button('MixDesignPanel', self.main_window)
        title_box.pack_start(help_button, False, False, 5)
        
        # Auto-calculate toggle
        self.auto_calc_switch = Gtk.Switch()
        self.auto_calc_switch.set_active(True)
        self.auto_calc_switch.set_tooltip_text("Enable real-time calculations")
        auto_calc_label = Gtk.Label("Auto-calculate")
        auto_calc_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5)
        auto_calc_box.pack_start(auto_calc_label, False, False, 0)
        auto_calc_box.pack_start(self.auto_calc_switch, False, False, 0)
        title_box.pack_end(auto_calc_box, False, False, 0)
        
        header_box.pack_start(title_box, False, False, 0)
        
        # Description
        desc_label = Gtk.Label()
        desc_label.set_markup('<span size="small">Design concrete mixes with real-time composition calculations and validation</span>')
        desc_label.set_halign(Gtk.Align.START)
        header_box.pack_start(desc_label, False, False, 0)
        
        # Mix name and basic controls
        controls_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        
        # Mix name entry
        name_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5)
        name_label = Gtk.Label("Mix Name:")
        name_label.set_size_request(80, -1)
        self.mix_name_entry = Gtk.Entry()
        self.mix_name_entry.set_placeholder_text("Enter mix design name...")
        self.mix_name_entry.set_size_request(250, -1)
        name_box.pack_start(name_label, False, False, 0)
        name_box.pack_start(self.mix_name_entry, False, False, 0)
        
        # Add validation status label
        self.mix_name_status_label = Gtk.Label()
        self.mix_name_status_label.set_markup("")
        name_box.pack_start(self.mix_name_status_label, False, False, 5)
        controls_box.pack_start(name_box, False, False, 0)
        
        # Action buttons
        action_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5)
        action_box.get_style_context().add_class("linked")
        
        self.new_button = Gtk.Button(label="New")
        new_icon = create_icon_image("add-alt", 16)
        self.new_button.set_image(new_icon)
        self.new_button.set_always_show_image(True)
        action_box.pack_start(self.new_button, False, False, 0)
        
        self.load_button = Gtk.Button(label="Load")
        load_icon = create_icon_image("folder--open", 16)
        self.load_button.set_image(load_icon)
        self.load_button.set_always_show_image(True)
        action_box.pack_start(self.load_button, False, False, 0)
        
        # Note: Save button removed - auto-save handles all saving automatically
        # Manual save was redundant since auto-save triggers before every operation
        
        # Reset button to restore defaults
        self.reset_button = Gtk.Button(label="Reset")
        reset_icon = create_icon_image("refresh", 16)
        self.reset_button.set_image(reset_icon)
        self.reset_button.set_always_show_image(True)
        self.reset_button.set_tooltip_text("Reset all parameters to default values")
        action_box.pack_start(self.reset_button, False, False, 0)
        
        controls_box.pack_end(action_box, False, False, 0)
        
        header_box.pack_start(controls_box, False, False, 0)
        
        self.pack_start(header_box, False, False, 0)
    
    def _create_content_area(self) -> None:
        """Create the main content area."""
        # Create scrolled window for all content
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_hexpand(True)
        scrolled.set_vexpand(True)
        
        # TEMP FIX: Changed from horizontal 3-column to vertical layout to fix window width
        main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=15)
        main_box.set_margin_top(15)
        main_box.set_margin_bottom(15)
        main_box.set_margin_left(15)
        main_box.set_margin_right(15)
        
        # Left column: Mix composition (existing)
        left_column = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=15)
        
        left_frame = Gtk.Frame(label="Binder Components")
        self._create_composition_section(left_frame)
        left_column.pack_start(left_frame, False, False, 0)
        
        # Add mortar/concrete composition parameters to left column
        self._create_composition_parameters_section(left_column)
        
        # Middle column: System parameters and advanced options
        middle_column = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=15)
        
        self._create_system_parameters_section(middle_column)
        self._create_flocculation_section(middle_column)
        self._create_advanced_section(middle_column)
        
        # Right column: Properties and calculations
        right_column = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=15)
        
        right_frame = Gtk.Frame(label="Mix Properties & Calculations")
        self._create_properties_section(right_frame)
        right_column.pack_start(right_frame, False, False, 0)
        
        # Pack columns
        main_box.pack_start(left_column, False, False, 0)
        main_box.pack_start(middle_column, False, False, 0)
        main_box.pack_start(right_column, False, False, 0)
        
        scrolled.add(main_box)
        self.pack_start(scrolled, True, True, 0)
    
    def _create_composition_section(self, parent: Gtk.Frame) -> None:
        """Create the mix composition section with separate Powder, Water, and Air sections."""
        comp_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        comp_box.set_margin_top(10)
        comp_box.set_margin_bottom(10)
        comp_box.set_margin_left(10)
        comp_box.set_margin_right(10)
        
        # Create two separate sections  
        self._create_powder_section(comp_box)
        self._create_water_section(comp_box)
        
        parent.add(comp_box)
    
    def _create_powder_section(self, parent: Gtk.Box) -> None:
        """Create the powder components section."""
        powder_frame = Gtk.Frame(label="Powder Components")
        powder_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        powder_box.set_margin_top(10)
        powder_box.set_margin_bottom(10)
        powder_box.set_margin_left(10)
        powder_box.set_margin_right(10)
        
        # Component table header
        header_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5)
        
        add_button = Gtk.Button(label="Add Component")
        add_icon = create_icon_image("add", 16)
        add_button.set_image(add_icon)
        add_button.set_always_show_image(True)
        add_button.connect('clicked', self._on_add_component_clicked)
        header_box.pack_start(add_button, False, False, 0)
        
        powder_box.pack_start(header_box, False, False, 0)
        
        # Scrolled window for components
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_size_request(-1, 200)
        
        # Components list container
        self.components_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
        scrolled.add(self.components_box)
        
        powder_box.pack_start(scrolled, True, True, 0)

        # Note: Particle shape selection has been moved to the Materials tab (per-material setting).
        # The cement_shape_combo is hidden but kept for database compatibility.
        # Create hidden cement_shape_combo for database compatibility
        self.cement_shape_combo = Gtk.ComboBoxText()
        shape_sets = self.microstructure_service.get_supported_shape_sets()
        for shape_id, shape_desc in shape_sets.items():
            self.cement_shape_combo.append(shape_id, shape_desc)
        self.cement_shape_combo.set_active(0)  # Default to spheres
        # Don't pack into UI - kept hidden for save/load compatibility
        
        powder_frame.add(powder_box)
        parent.pack_start(powder_frame, True, True, 0)
    
    def _create_water_section(self, parent: Gtk.Box) -> None:
        """Create the water content section."""
        water_frame = Gtk.Frame(label="Water Content")
        water_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        water_box.set_margin_top(10)
        water_box.set_margin_bottom(10)
        water_box.set_margin_left(10)
        water_box.set_margin_right(10)
        
        # Water content controls
        water_grid = Gtk.Grid()
        water_grid.set_row_spacing(5)
        water_grid.set_column_spacing(10)
        
        # Water-binder ratio
        wb_label = Gtk.Label("W/B Ratio:")
        wb_label.set_halign(Gtk.Align.END)
        wb_label.set_tooltip_text("Water/Binder ratio (Water mass / Powder mass)")
        water_grid.attach(wb_label, 0, 0, 1, 1)
        
        self.wb_ratio_spin = Gtk.SpinButton.new_with_range(0.1, 10000.0, 0.01)
        self.wb_ratio_spin.set_name("wb-ratio-input")  # Test ID for Playwright
        self.wb_ratio_spin.set_digits(3)
        self.wb_ratio_spin.set_value(0.40)
        self.wb_ratio_spin.set_tooltip_text("Enter W/B ratio to calculate water mass")
        water_grid.attach(self.wb_ratio_spin, 1, 0, 1, 1)
        
        # Water content
        water_label = Gtk.Label("Water Mass (kg):")
        water_label.set_halign(Gtk.Align.END)
        water_label.set_tooltip_text("Water mass in kg (W/B = Water mass / Binder mass, where Binder = all powders)")
        water_grid.attach(water_label, 0, 1, 1, 1)
        
        self.water_content_spin = Gtk.SpinButton.new_with_range(0.0, 100000.0, 0.001)
        self.water_content_spin.set_name("water-mass-input")  # Test ID for Playwright
        self.water_content_spin.set_value(0.40)  # Default to match W/B ratio
        self.water_content_spin.set_digits(3)
        self.water_content_spin.set_editable(True)  # Make it editable for user input
        self.water_content_spin.set_tooltip_text("Enter water mass to calculate W/B ratio")
        water_grid.attach(self.water_content_spin, 1, 1, 1, 1)
        
        water_box.pack_start(water_grid, False, False, 0)
        water_frame.add(water_box)
        
        parent.pack_start(water_frame, False, False, 0)
    
    def _create_properties_section(self, parent: Gtk.Frame) -> None:
        """Create the mix properties and calculations section."""
        props_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        props_box.set_margin_top(10)
        props_box.set_margin_bottom(10)
        props_box.set_margin_left(10)
        props_box.set_margin_right(10)
        
        # Calculated properties
        calc_frame = Gtk.Frame(label="Calculated Properties")
        calc_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
        calc_box.set_margin_top(10)
        calc_box.set_margin_bottom(10)
        calc_box.set_margin_left(10)
        calc_box.set_margin_right(10)
        
        self.properties_grid = Gtk.Grid()
        self.properties_grid.set_row_spacing(5)
        self.properties_grid.set_column_spacing(10)
        
        # Initialize property labels
        self._create_property_labels()
        
        calc_box.pack_start(self.properties_grid, False, False, 0)
        calc_frame.add(calc_box)
        props_box.pack_start(calc_frame, False, False, 0)
        
        # Validation results
        validation_frame = Gtk.Frame(label="Validation Results")
        validation_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
        validation_box.set_margin_top(10)
        validation_box.set_margin_bottom(10)
        validation_box.set_margin_left(10)
        validation_box.set_margin_right(10)
        
        # Validation scrolled window
        validation_scrolled = Gtk.ScrolledWindow()
        validation_scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        validation_scrolled.set_size_request(-1, 150)
        
        self.validation_textview = Gtk.TextView()
        self.validation_textview.set_editable(False)
        self.validation_textview.set_wrap_mode(Gtk.WrapMode.WORD)
        validation_scrolled.add(self.validation_textview)
        
        validation_box.pack_start(validation_scrolled, True, True, 0)
        validation_frame.add(validation_box)
        props_box.pack_start(validation_frame, True, True, 0)
        
        parent.add(props_box)
    
    def _create_property_labels(self) -> None:
        """Create property display labels."""
        properties = [
            ("Powder SG:", "powder_sg"),
            ("Powder Volume:", "powder_volume"),
            ("Water Volume:", "water_volume"),
            ("Paste Volume:", "paste_volume"),
            ("Air Volume:", "air_volume"),
            ("Total Aggregate:", "total_aggregate")
        ]
        
        self.property_labels = {}
        
        for i, (label_text, key) in enumerate(properties):
            label = Gtk.Label(label_text)
            label.set_halign(Gtk.Align.END)
            label.get_style_context().add_class("dim-label")
            self.properties_grid.attach(label, 0, i, 1, 1)
            
            value_label = Gtk.Label("—")
            value_label.set_halign(Gtk.Align.START)
            self.property_labels[key] = value_label
            self.properties_grid.attach(value_label, 1, i, 1, 1)
    
    def _create_actions_area(self) -> None:
        """Create the actions and status area."""
        actions_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        actions_box.set_margin_top(10)
        actions_box.set_margin_bottom(10)
        actions_box.set_margin_left(15)
        actions_box.set_margin_right(15)
        
        
        # Status label
        self.status_label = Gtk.Label()
        self.status_label.set_markup('<span size="small">Ready to design mix</span>')
        self.status_label.set_halign(Gtk.Align.START)
        actions_box.pack_start(self.status_label, True, True, 10)
        
        # Action buttons
        button_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5)
        button_box.get_style_context().add_class("linked")
        
        self.create_mix_button = Gtk.Button(label="Create Mix")
        self.create_mix_button.set_name("create-mix-button")  # Test ID for Playwright
        create_icon = create_icon_image("play", 16)
        self.create_mix_button.set_image(create_icon)
        self.create_mix_button.set_always_show_image(True)
        self.create_mix_button.set_tooltip_text("Generate 3D microstructure - creates input file and runs simulation automatically")
        self.create_mix_button.get_style_context().add_class("suggested-action")
        button_box.pack_start(self.create_mix_button, False, False, 0)
        
        self.validate_button = Gtk.Button(label="Validate")
        self.validate_button.set_name("validate-button")  # Test ID for Playwright
        validate_icon = create_icon_image("information", 16)
        self.validate_button.set_image(validate_icon)
        self.validate_button.set_always_show_image(True)
        button_box.pack_start(self.validate_button, False, False, 0)
        
        actions_box.pack_end(button_box, False, False, 0)
        
        self.pack_start(actions_box, False, False, 0)
    
    def refresh_material_lists(self) -> None:
        """Refresh material lists and update all dropdowns."""
        self._load_material_lists()
        # Refresh all existing MaterialSelector widgets
        for row_data in self.component_rows:
            material_selector = row_data.get('material_selector')
            if material_selector is not None:
                material_selector.refresh()
    
    def _load_material_lists(self) -> None:
        """Load available materials for each type."""
        try:
            for material_type in MaterialType:
                self.material_lists[material_type] = self.mix_service.get_compatible_materials(material_type)
            
            # This runs on every visit to the page, so keep the aggregates
            # that are already chosen.
            chosen_fine = self.fine_agg_combo.get_active_id()
            chosen_coarse = self.coarse_agg_combo.get_active_id()

            # Populate aggregate combo boxes with filtered lists
            # Fine aggregate combo - only fine aggregates (type = 2)
            self.fine_agg_combo.remove_all()
            self.fine_agg_combo.append("", "-- Select Fine Aggregate --")
            fine_aggregates = self.mix_service.get_fine_aggregates()
            for aggregate_name in sorted(fine_aggregates):
                self.fine_agg_combo.append(aggregate_name, aggregate_name)
            # Default to the placeholder. Auto-selecting a real aggregate
            # (previous behavior: last alphabetical entry) caused the
            # orphan-aggregate warning dialog to fire on every Portland-only
            # mix because fine_aggregate_name was persisted while mass = 0.
            # Users creating concrete mixes must now explicitly pick one.
            if not (chosen_fine and self.fine_agg_combo.set_active_id(chosen_fine)):
                self.fine_agg_combo.set_active(0)

            # Coarse aggregate combo - only coarse aggregates (type = 1)
            self.coarse_agg_combo.remove_all()
            self.coarse_agg_combo.append("", "-- Select Coarse Aggregate --")
            coarse_aggregates = self.mix_service.get_coarse_aggregates()
            for aggregate_name in sorted(coarse_aggregates):
                self.coarse_agg_combo.append(aggregate_name, aggregate_name)
            # Default to the placeholder; same rationale as fine aggregate above.
            if not (chosen_coarse and self.coarse_agg_combo.set_active_id(chosen_coarse)):
                self.coarse_agg_combo.set_active(0)
            
            self.logger.info("Loaded material lists for mix design")

        except Exception as e:
            self.logger.error(f"Failed to load material lists: {e}")
            self.main_window.update_status(f"Error loading materials: {e}", "error", 5)

    def refresh_shape_sets(self) -> None:
        """Refresh shape set dropdowns after extraction completes.

        Called by DirectoriesService after first-launch extraction completes.
        Refreshes the cement particle combo plus the fine/coarse aggregate
        combos — all three are populated at panel-creation time, before
        extraction has finished, so they otherwise show only "sphere" until
        the next app launch.
        """
        def _repopulate(combo, shape_sets):
            current = combo.get_active_id()
            combo.remove_all()
            for shape_id, shape_desc in shape_sets.items():
                combo.append(shape_id, shape_desc)
            if current and current in shape_sets:
                combo.set_active_id(current)
            elif len(shape_sets) > 0:
                combo.set_active(0)

        try:
            cement_shapes = self.microstructure_service.get_supported_shape_sets()
            _repopulate(self.cement_shape_combo, cement_shapes)

            fine_shapes = self.microstructure_service.get_fine_aggregate_shapes()
            _repopulate(self.fine_agg_shape_combo, fine_shapes)

            coarse_shapes = self.microstructure_service.get_coarse_aggregate_shapes()
            _repopulate(self.coarse_agg_shape_combo, coarse_shapes)

            self.logger.info(
                f"Refreshed shape combos: {len(cement_shapes)} cement, "
                f"{len(fine_shapes)} fine aggregate, {len(coarse_shapes)} coarse aggregate"
            )

        except Exception as e:
            self.logger.error(f"Failed to refresh shape sets: {e}")
            import traceback
            self.logger.error(traceback.format_exc())

    def _connect_signals(self) -> None:
        """Connect widget signals."""
        # Header controls
        self.auto_calc_switch.connect('notify::active', self._on_auto_calc_toggled)
        self.mix_name_entry.connect('changed', self._on_mix_name_changed)
        
        # Action buttons
        self.new_button.connect('clicked', self._on_new_mix_clicked)
        self.load_button.connect('clicked', self._on_load_mix_clicked)
        # Save button removed - auto-save handles all saving
        self.reset_button.connect('clicked', self._on_reset_mix_clicked)
        
        # Water controls
        self.wb_ratio_spin.connect('value-changed', self._on_wb_ratio_changed)
        self.water_content_spin.connect('value-changed', self._on_water_content_changed)
        
        # Action buttons
        self.create_mix_button.connect('clicked', self._on_create_mix_clicked)
        self.validate_button.connect('clicked', self._on_validate_clicked)
        
        # Microstructure parameter signals
        self.system_size_x_spin.connect('value-changed', self._on_system_size_changed)
        self.system_size_y_spin.connect('value-changed', self._on_system_size_changed)
        self.system_size_z_spin.connect('value-changed', self._on_system_size_changed)
        self.resolution_spin.connect('value-changed', self._on_resolution_changed)
        self.flocculation_check.connect('toggled', self._on_flocculation_toggled)
        self.dispersion_factor_spin.connect('value-changed', self._on_parameter_changed)
        self.generate_seed_button.connect('clicked', self._on_generate_seed_clicked)
        
        # Aggregate controls
        self.fine_agg_combo.connect('changed', self._on_fine_aggregate_changed)
        self.fine_agg_grading_button.connect('clicked', self._on_fine_aggregate_grading_clicked)
        self.coarse_agg_combo.connect('changed', self._on_coarse_aggregate_changed)
        self.coarse_agg_grading_button.connect('clicked', self._on_coarse_aggregate_grading_clicked)
        
        # Shape set controls
        # Note: cement_shape_combo signal not connected - shapes now set per-material in Materials tab
        self.fine_agg_shape_combo.connect('changed', self._on_parameter_changed)
        self.coarse_agg_shape_combo.connect('changed', self._on_parameter_changed)
        
        # Mass and volume fraction controls
        self.fine_agg_mass_spin.connect('value-changed', self._on_mass_changed)
        self.coarse_agg_mass_spin.connect('value-changed', self._on_mass_changed)
        self.micro_air_content_spin.connect('value-changed', self._on_volume_fraction_changed)
    
    def _create_component_row(self) -> Dict[str, Any]:
        """Create a new component row widget.

        THAMES simplified version: Uses MaterialSelector with autocomplete and tag filtering.
        """
        from app.widgets.material_selector import MaterialSelector

        row_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5)
        row_box.set_margin_top(2)
        row_box.set_margin_bottom(2)

        # THAMES: Material selector with autocomplete and optional tag filter
        material_service = self.service_container.material_service
        material_selector = MaterialSelector(
            material_service,
            show_tag_filter=True,
            placeholder="Type to search materials..."
        )
        row_box.pack_start(material_selector, False, False, 0)

        # Mass (kg) spin button
        mass_spin = Gtk.SpinButton.new_with_range(0.0, 10000.0, 0.001)
        mass_spin.set_digits(3)
        mass_spin.set_value(1.000)  # Default to 1.000 kg
        mass_spin.set_size_request(80, -1)
        row_box.pack_start(mass_spin, False, False, 0)

        # kg label
        kg_label = Gtk.Label("kg")
        row_box.pack_start(kg_label, False, False, 0)

        # Remove button
        remove_button = Gtk.Button()
        remove_icon = create_icon_image("subtract", 16)
        remove_button.set_image(remove_icon)
        remove_button.set_relief(Gtk.ReliefStyle.NONE)
        row_box.pack_start(remove_button, False, False, 0)

        # Store references in row data
        row_data = {
            'box': row_box,
            'material_selector': material_selector,
            'mass_spin': mass_spin,
            'sg_label': material_selector.sg_label,
            'remove_button': remove_button,
            'material_id': None  # Store selected material ID
        }

        # Connect signals
        material_selector.connect('material-selected', self._on_material_selector_changed, row_data)
        material_selector.connect('material-cleared', self._on_material_selector_cleared, row_data)
        mass_spin.connect('value-changed', self._on_component_mass_changed, row_data)
        remove_button.connect('clicked', self._on_remove_component_clicked, row_data)

        return row_data

    def _on_material_selector_changed(self, selector, material_id: int, material_name: str, sg: float, row_data: Dict[str, Any]) -> None:
        """Handle material selection from MaterialSelector widget."""
        row_data['material_id'] = material_id
        self.logger.debug(f"Material selected: {material_name} (ID: {material_id}, SG: {sg})")

        # Trigger recalculation
        if self.auto_calculate_enabled:
            self._trigger_calculation()

    def _on_material_selector_cleared(self, selector, row_data: Dict[str, Any]) -> None:
        """Handle material cleared from MaterialSelector widget."""
        row_data['material_id'] = None

        # Trigger recalculation
        if self.auto_calculate_enabled:
            self._trigger_calculation()

    # THAMES-specific methods for simplified material selection
    def _populate_thames_material_combo(self, combo: Gtk.ComboBoxText) -> None:
        """Populate combo with all THAMES materials.

        THAMES uses a unified material system with tags instead of rigid categories.
        All materials are shown in a single alphabetically-sorted dropdown.
        """
        combo.remove_all()
        combo.append("", "-- Select Material --")

        try:
            # Get MaterialService from service container
            material_service = self.service_container.material_service

            # Get all THAMES materials
            materials = material_service.get_all()

            # Sort by name and add to combo
            for material in sorted(materials, key=lambda m: m.name.lower()):
                # Store material ID as the combo ID for easy lookup
                combo.append(str(material.id), material.name)

            self.logger.debug(f"Populated material combo with {len(materials)} materials")

        except Exception as e:
            self.logger.error(f"Failed to populate THAMES material combo: {e}")

    def _on_thames_material_changed(self, combo: Gtk.ComboBoxText, row_data: Dict[str, Any]) -> None:
        """Handle THAMES material selection change.

        Updates the specific gravity display and triggers recalculation.
        """
        material_id_str = combo.get_active_id()
        sg_label = row_data['sg_label']

        if not material_id_str:
            sg_label.set_text("SG: --")
            row_data['material_id'] = None
            return

        try:
            material_id = int(material_id_str)
            row_data['material_id'] = material_id

            # Get material from service
            material_service = self.service_container.material_service
            material = material_service.get_by_id(material_id)

            if material and material.specific_gravity:
                sg_label.set_text(f"SG: {material.specific_gravity:.3f}")
            else:
                sg_label.set_text("SG: --")

            # Trigger recalculation
            if self.auto_calculate_enabled:
                self._trigger_calculation()

        except Exception as e:
            self.logger.error(f"Failed to handle material change: {e}")
            sg_label.set_text("SG: --")

    # Signal handlers
    def _on_auto_calc_toggled(self, switch, pspec) -> None:
        """Handle auto-calculate toggle."""
        self.auto_calculate_enabled = switch.get_active()
        
        if self.auto_calculate_enabled:
            self._trigger_calculation()
    
    def _on_mix_name_changed(self, entry) -> None:
        """Handle mix name change."""
        self._validate_mix_name()
        if self.auto_calculate_enabled:
            self._trigger_calculation()
    
    @staticmethod
    def _safe_mix_name(mix_name: str) -> str:
        """The name as used for the operation, its folder and the saved mix design."""
        kept = "".join(c for c in mix_name if c.isalnum() or c in ['_', '-', '.'])
        # Windows drops a period at the end of a folder name; one at the start hides it
        return kept.strip('.')

    def _unique_mix_name(self, name: str) -> str:
        """First free name for the mix's operation and folder: name, name-01, name-02, ..."""
        from app.utils.operation_names import operation_name_checker, unique_name

        operations_dir = self.service_container.config_manager.directories.operations_path
        return unique_name(name, operation_name_checker(self.service_container, operations_dir))

    def _validate_mix_name(self) -> bool:
        """Show the name the mix will be saved under; False if there is none."""
        mix_name = self.mix_name_entry.get_text().strip()
        
        # Clear status if empty
        if not mix_name:
            self.mix_name_status_label.set_markup("")
            self.create_mix_button.set_sensitive(True)
            return True
        
        safe_name = self._safe_mix_name(mix_name)
        if not safe_name:
            self.mix_name_status_label.set_markup('<span color="red">✗ Invalid characters only</span>')
            self.create_mix_button.set_sensitive(False)
            return False
        
        try:
            unique_name = self._unique_mix_name(safe_name)
        except ValueError:
            self.mix_name_status_label.set_markup('<span color="red">✗ Name already in use</span>')
            self.create_mix_button.set_sensitive(False)
            return False
        
        if unique_name != safe_name:
            self.mix_name_status_label.set_markup(
                f'<span color="orange">⚠ Name in use. Will be saved as: {unique_name}</span>')
        elif safe_name != mix_name:
            self.mix_name_status_label.set_markup(
                f'<span color="orange">⚠ Will be saved as: {safe_name}</span>')
        else:
            self.mix_name_status_label.set_markup('<span color="green">✓ Available</span>')
        
        self.create_mix_button.set_sensitive(True)
        return True
    
    def _on_add_component_clicked(self, button) -> None:
        """Handle add component button click."""
        row_data = self._create_component_row()
        self.component_rows.append(row_data)
        self.components_box.pack_start(row_data['box'], False, False, 0)
        self.components_box.show_all()
        
        if self.auto_calculate_enabled:
            self._trigger_calculation()
    
    def _on_component_mass_changed(self, spin, row_data) -> None:
        """Handle component mass change."""
        # Real-time validation feedback
        self._update_real_time_validation()
        
        # Update volume fraction validation
        self._calculate_total_volume_fractions()
        
        if self.auto_calculate_enabled:
            # When powder mass changes, recalculate water content from W/B ratio
            # (This maintains the W/B ratio while adjusting water to match new powder mass)
            self._calculate_water_content_from_wb_ratio()
            self._trigger_calculation()
    
    def _on_remove_component_clicked(self, button, row_data) -> None:
        """Handle remove component button click."""
        # Remove from components box
        self.components_box.remove(row_data['box'])
        
        # Remove from our list
        if row_data in self.component_rows:
            self.component_rows.remove(row_data)
        
        if self.auto_calculate_enabled:
            self._trigger_calculation()
    
    def _on_wb_ratio_changed(self, spin) -> None:
        """Handle water-binder ratio change."""
        if self.auto_calculate_enabled:
            self._calculate_water_content_from_wb_ratio()
            self._trigger_calculation()
    
    def _on_water_content_changed(self, spin) -> None:
        """Handle water content change."""
        # Update volume fraction validation
        self._calculate_total_volume_fractions()
        
        if self.auto_calculate_enabled:
            self._calculate_wb_ratio_from_water_content()
            self._trigger_calculation()
    
    def _on_parameter_changed(self, widget) -> None:
        """Handle any parameter change."""
        if self.auto_calculate_enabled:
            self._trigger_calculation()
    
    def _on_mass_changed(self, widget) -> None:
        """Handle aggregate mass changes and update validation."""
        # Gate aggregate-related fields by mass; skip during bulk loading so
        # the load flow doesn't fight us mid-sequence (the load function calls
        # _apply_aggregate_gating() once at the end).
        if not getattr(self, "_loading_in_progress", False):
            self._apply_aggregate_gating()

        # Real-time validation feedback
        self._update_real_time_validation()

        # Update total volume fraction display
        self._calculate_total_volume_fractions()

        # Trigger normal calculation if enabled
        if self.auto_calculate_enabled:
            self._trigger_calculation()

    def _apply_aggregate_gating(self) -> None:
        """Enable aggregate metadata fields only when that side's mass > 0.

        Prevents orphan aggregate metadata (combo selection, grading template,
        shape) from being saved when the user has no actual aggregate. Air
        content is enabled only when at least one aggregate side has mass.
        Re-entering mass = 0 clears any previously-set fields for that side.
        """
        try:
            fine_mass = self.fine_agg_mass_spin.get_value()
            coarse_mass = self.coarse_agg_mass_spin.get_value()
            fine_active = fine_mass > 0.0
            coarse_active = coarse_mass > 0.0

            # --- Fine side ---
            self.fine_agg_combo.set_sensitive(fine_active)
            self.fine_agg_shape_combo.set_sensitive(fine_active)
            if fine_active:
                # Grading button still requires an aggregate to be selected
                aggregate_selected = bool(self.fine_agg_combo.get_active_id())
                self.fine_agg_grading_button.set_sensitive(aggregate_selected)
            else:
                self.fine_agg_grading_button.set_sensitive(False)
                # Reset selections so we don't persist orphan metadata
                if self.fine_agg_combo.get_active() != 0:
                    self.fine_agg_combo.set_active(0)
                if self.fine_agg_shape_combo.get_active() != 0:
                    self.fine_agg_shape_combo.set_active(0)
                if hasattr(self, "fine_grading_template_label"):
                    self.fine_grading_template_label.set_markup(
                        '<span size="small" style="italic"></span>'
                    )
                self._fine_aggregate_grading_template_name = None
                if hasattr(self, "_fine_aggregate_grading_data"):
                    self._fine_aggregate_grading_data = None

            # --- Coarse side ---
            self.coarse_agg_combo.set_sensitive(coarse_active)
            self.coarse_agg_shape_combo.set_sensitive(coarse_active)
            if coarse_active:
                aggregate_selected = bool(self.coarse_agg_combo.get_active_id())
                self.coarse_agg_grading_button.set_sensitive(aggregate_selected)
            else:
                self.coarse_agg_grading_button.set_sensitive(False)
                if self.coarse_agg_combo.get_active() != 0:
                    self.coarse_agg_combo.set_active(0)
                if self.coarse_agg_shape_combo.get_active() != 0:
                    self.coarse_agg_shape_combo.set_active(0)
                if hasattr(self, "coarse_grading_template_label"):
                    self.coarse_grading_template_label.set_markup(
                        '<span size="small" style="italic"></span>'
                    )
                self._coarse_aggregate_grading_template_name = None
                if hasattr(self, "_coarse_aggregate_grading_data"):
                    self._coarse_aggregate_grading_data = None

            # --- Air content (mortar/concrete only) ---
            air_active = fine_active or coarse_active
            self.micro_air_content_spin.set_sensitive(air_active)
            if not air_active and self.micro_air_content_spin.get_value() != 0.0:
                self.micro_air_content_spin.set_value(0.0)
        except Exception as e:
            self.logger.error(f"Failed to apply aggregate gating: {e}")
    
    def _on_volume_fraction_changed(self, widget) -> None:
        """Handle volume fraction changes and update validation."""
        # Update total volume fraction display
        self._calculate_total_volume_fractions()
        
        # Trigger normal calculation if enabled
        if self.auto_calculate_enabled:
            self._trigger_calculation()
    
    def _on_new_mix_clicked(self, button) -> None:
        """Handle new mix button click."""
        self._clear_mix_design()
    
    def _on_load_mix_clicked(self, button) -> None:
        """Handle load mix button click."""
        try:
            self._show_mix_design_selection_dialog()
        except Exception as e:
            self.logger.error(f"Error showing mix design selection dialog: {e}")
            self.main_window.update_status(f"Error loading mix designs: {e}", "error", 5)
    
    
    # Manual save method removed - auto-save handles all saving automatically
    # def _on_save_mix_clicked(self, button) -> None:
    #     """Handle save mix button click."""
    #     try:
    #         self._show_save_mix_dialog()
    #     except Exception as e:
    #         self.logger.error(f"Error saving mix design: {e}")
    #         self.main_window.update_status(f"Error saving mix design: {e}", "error", 5)
    
    def _on_create_mix_clicked(self, button) -> None:
        """Handle create mix button click."""
        self.logger.debug("DEBUG: Generate Microstructure button clicked!")
        self.logger.debug(f"DEBUG: _loading_in_progress={getattr(self, '_loading_in_progress', False)}")
        self.logger.debug(f"DEBUG: auto_calculate_enabled={self.auto_calculate_enabled}")
        self.logger.debug(f"DEBUG: component_rows count={len(self.component_rows)}")
        
        # Show immediate feedback that operation is starting
        mix_name = self._safe_mix_name(self.mix_name_entry.get_text())
        self.logger.info(f"Mix name for generation: '{mix_name}'")

        # Refuse to launch micgen on a mix that cannot pass validation.
        # The Validate button was previously advisory only: an invalid mix
        # (e.g. aggregate mass with no aggregate selected) reached micgen and
        # hung it, because the dropped components leave the volume fractions
        # unable to close.
        blocking_errors = self._check_unassigned_masses()
        # An empty name used to pass here and fail later at auto-save, launching
        # an operation with no saved mix design.
        if not self.mix_name_entry.get_text().strip():
            blocking_errors = ["Mix name is required. Enter a name at the top of the page."] + blocking_errors
        # Check the name again here, before anything is saved: it may have been
        # taken since it was typed (by creating this same mix, for example).
        elif not self._validate_mix_name():
            blocking_errors = [
                f"The mix name '{mix_name}' and its numbered versions are all in use. "
                "Enter a different mix name."
                if mix_name else
                "The mix name needs at least one letter or digit."
            ] + blocking_errors
        else:
            # A used name would overwrite the earlier mix; take the next free one
            mix_name = self._unique_mix_name(mix_name)
        clinker_note = None
        if not blocking_errors:
            mix_design = self._create_mix_design_from_ui()
            if mix_design is None:
                blocking_errors = [
                    "Mix design could not be assembled from the current inputs. "
                    "See the Validate panel for details."
                ]
            else:
                validation_result = self.mix_service.validate_mix_design(mix_design)
                self._update_validation_display(validation_result)
                if not validation_result['is_valid']:
                    blocking_errors = validation_result['errors']
                else:
                    try:
                        clinker_note = self.micgen_input_service.check_clinker_data(
                            [{'material_id': row['material_selector'].get_selected_material_id()}
                             for row in self.component_rows if row['mass_spin'].get_value() > 0])
                    except MicgenInputGenerationError as e:
                        blocking_errors = [str(e)]

        if blocking_errors:
            self.logger.error(
                f"Generation blocked; mix design is invalid: {blocking_errors}"
            )
            error_dialog = Gtk.MessageDialog(
                transient_for=self.main_window,
                message_type=Gtk.MessageType.ERROR,
                buttons=Gtk.ButtonsType.OK,
                text="Cannot generate microstructure — the mix design is invalid"
            )
            error_dialog.format_secondary_text(
                "\n".join(f"• {err}" for err in blocking_errors)
                + "\n\nFix these and press Validate again."
            )
            error_dialog.run()
            error_dialog.destroy()
            self.main_window.update_status(
                "Generation blocked: mix design is invalid", "error", 8
            )
            return

        # Create confirmation dialog
        dialog = Gtk.MessageDialog(
            transient_for=self.main_window,
            message_type=Gtk.MessageType.INFO,
            buttons=Gtk.ButtonsType.OK_CANCEL,
            text="Start 3D Microstructure Generation?"
        )
        dialog.format_secondary_text(
            f"This will create a 3D microstructure for mix: {mix_name}\n\n"
            "The process may take several minutes to complete.\n"
            f"Files will be saved to: Operations/{mix_name}/"
            + (f"\n\nNote: {clinker_note}" if clinker_note else "")
        )
        
        response = dialog.run()
        dialog.destroy()
        
        self.logger.info(f"Confirmation dialog response: {response} (OK={Gtk.ResponseType.OK})")
        
        if response == Gtk.ResponseType.OK:
            # Every later step reads the name from the page
            self.mix_name_entry.set_text(mix_name)
            
            # Auto-save the current mix design before generation
            self.logger.info("🚨 DEBUG: Starting auto-save process...")
            self.logger.info(f"🚨 DEBUG: Mix name from UI: '{self.mix_name_entry.get_text().strip()}'")
            
            try:
                saved_mix_design_id = self._auto_save_mix_design_before_generation()
                self.logger.info(f"🚨 DEBUG: Auto-save returned: {saved_mix_design_id}")
                
                self.logger.info(f"✅ Mix design auto-saved with ID: {saved_mix_design_id}")
                self.main_window.update_status("Mix design auto-saved. Starting 3D microstructure generation...", "info", 0)
            except Exception as e:
                self.logger.error("Mix design could not be saved; generation stopped", exc_info=True)
                self._show_generation_stopped("the mix design could not be saved", e)
                return
            
            # Start the actual operation
            self._create_microstructure_input_file(saved_mix_design_id)
        # If cancelled, do nothing
    
    def _show_generation_stopped(self, what: str, error: Exception) -> None:
        """Tell the user why Create Mix stopped before micgen was launched."""
        # Database errors carry the whole SQL statement after the reason
        reason = str(error).split("\n[SQL:")[0].strip() or type(error).__name__
        dialog = Gtk.MessageDialog(
            transient_for=self.main_window,
            message_type=Gtk.MessageType.ERROR,
            buttons=Gtk.ButtonsType.OK,
            text=f"No microstructure was generated: {what}"
        )
        dialog.format_secondary_text(
            "\n".join(f"• {line}" for line in reason.splitlines())
            + "\n\nYour entries are still on the page. The log (thames.log) has more detail."
        )
        dialog.run()
        dialog.destroy()
        self.main_window.update_status(f"Generation stopped: {what}", "error", 8)

    @staticmethod
    def _describe_validation_error(error) -> str:
        """Turn a pydantic ValidationError into one readable line per bad field."""
        lines = []
        for item in error.errors():
            field = next((p for p in reversed(item['loc']) if isinstance(p, str)), 'mix design')
            label = {'name': 'Mix name', 'water_binder_ratio': 'W/B ratio',
                     'air_content': 'Air content (%)'}.get(field, field.replace('_', ' ').capitalize())
            message = item['msg'].removeprefix('Value error, ').replace('Mix design name cannot', 'Cannot')
            if field == 'name' and item['type'] == 'string_too_long':
                # The saved name also carries a suffix, so pydantic's own limit would mislead
                message = 'Too long; use 100 characters or fewer'
            value = item.get('input')
            shown = f" (entered: {value})" if isinstance(value, (int, float)) else ""
            lines.append(f"{label}: {message}{shown}")
        return "\n".join(lines)

    def _on_validate_clicked(self, button) -> None:
        """Handle validate button click."""
        self._perform_validation()
    
    def _on_fine_aggregate_changed(self, combo) -> None:
        """Handle fine aggregate selection change."""
        try:
            aggregate_name = combo.get_active_id()
            
            # Enable grading button only when aggregate is selected
            has_aggregate = aggregate_name and aggregate_name != ""
            self.fine_agg_grading_button.set_sensitive(has_aggregate)
            self._update_aggregate_properties_label(
                self.fine_agg_properties_label, aggregate_name, fine=True)

            if self.auto_calculate_enabled:
                self._trigger_calculation()
                
        except Exception as e:
            self.logger.error(f"Failed to handle fine aggregate change: {e}")
    
    def _on_coarse_aggregate_changed(self, combo) -> None:
        """Handle coarse aggregate selection change."""
        try:
            aggregate_name = combo.get_active_id()
            
            # Enable grading button only when aggregate is selected
            has_aggregate = aggregate_name and aggregate_name != ""
            self.coarse_agg_grading_button.set_sensitive(has_aggregate)
            self._update_aggregate_properties_label(
                self.coarse_agg_properties_label, aggregate_name, fine=False)

            if self.auto_calculate_enabled:
                self._trigger_calculation()

        except Exception as e:
            self.logger.error(f"Failed to handle coarse aggregate change: {e}")

    # Values used when an aggregate record has no value; they must match
    # elastic_lineage_service (moduli) and the volume-fraction code (SG).
    _AGGREGATE_DEFAULT_SG = 2.65
    _AGGREGATE_DEFAULT_MODULI = {True: (30.0, 18.0), False: (36.7, 22.0)}  # fine?: (K, G) GPa

    def _update_aggregate_properties_label(self, label, aggregate_name, fine: bool) -> None:
        """Show the selected aggregate's specific gravity and moduli under its dropdown."""
        if not aggregate_name:
            label.set_markup('')
            return
        aggregate = None
        try:
            from app.models.aggregate import Aggregate
            with self.service_container.database_service.get_read_only_session() as session:
                record = session.query(Aggregate).filter(
                    (Aggregate.display_name == aggregate_name) |
                    (Aggregate.name == aggregate_name)).first()
                if record is not None:
                    aggregate = (record.specific_gravity, record.bulk_modulus,
                                 record.shear_modulus)
        except Exception as e:
            self.logger.warning(f"Could not read properties of aggregate '{aggregate_name}': {e}")
        sg, bulk, shear = aggregate if aggregate else (None, None, None)
        default_bulk, default_shear = self._AGGREGATE_DEFAULT_MODULI[fine]

        def show(value, default, fmt):
            if value is not None and value > 0:
                return fmt.format(value)
            return fmt.format(default) + ' (default)'

        text = (f"Specific gravity {show(sg, self._AGGREGATE_DEFAULT_SG, '{:.2f}')}, "
                f"bulk modulus {show(bulk, default_bulk, '{:.1f} GPa')}, "
                f"shear modulus {show(shear, default_shear, '{:.1f} GPa')}")
        label.set_markup(
            f'<span size="small" style="italic" color="green">{GLib.markup_escape_text(text)}</span>')

    def _on_fine_aggregate_grading_clicked(self, button) -> None:
        """Handle fine aggregate grading button click."""
        try:
            aggregate_name = self.fine_agg_combo.get_active_id()
            if not aggregate_name or aggregate_name == "":
                return
            
            # Show dedicated aggregate grading dialog
            self._show_aggregate_grading_dialog(aggregate_name, "fine")
            
        except Exception as e:
            self.logger.error(f"Failed to show fine aggregate grading dialog: {e}")
            self.main_window.update_status(f"Error opening grading dialog: {e}", "error", 5)
    
    def _on_coarse_aggregate_grading_clicked(self, button) -> None:
        """Handle coarse aggregate grading button click."""
        try:
            aggregate_name = self.coarse_agg_combo.get_active_id()
            if not aggregate_name or aggregate_name == "":
                return
            
            # Show dedicated aggregate grading dialog
            self._show_aggregate_grading_dialog(aggregate_name, "coarse")
            
        except Exception as e:
            self.logger.error(f"Failed to show coarse aggregate grading dialog: {e}")
            self.main_window.update_status(f"Error opening grading dialog: {e}", "error", 5)
    
    def _on_manage_gradings_clicked(self, button) -> None:
        """Handle Manage Grading Templates button click."""
        try:
            from app.windows.dialogs.grading_management_dialog import GradingManagementDialog
            
            # Create and show management dialog
            dialog = GradingManagementDialog(self.main_window, self.service_container.database_service)
            response = dialog.run()
            
            if response == Gtk.ResponseType.OK:
                # User selected a grading to load
                selected_grading = dialog.get_selected_grading()
                if selected_grading:
                    # Store the template to load into the next grading dialog
                    self.pending_grading_template = selected_grading
                    self.main_window.update_status(
                        f"Selected grading template: {selected_grading.name}. Open an aggregate grading to apply.", "success", 5
                    )
            
            dialog.destroy()
            
        except Exception as e:
            self.logger.error(f"Failed to show grading management dialog: {e}")
            self.main_window.update_status(f"Error opening grading management: {e}", "error", 5)
    
    def _show_aggregate_grading_dialog(self, aggregate_name: str, aggregate_type: str) -> None:
        """Show grading curve dialog for aggregate."""
        try:
            # Create grading dialog
            dialog = Gtk.Dialog(
                title=f"Grading Curve - {aggregate_type.title()} Aggregate ({aggregate_name})",
                transient_for=self.main_window,
                flags=0
            )
            dialog.add_button("Cancel", Gtk.ResponseType.CANCEL)
            dialog.add_button("Apply", Gtk.ResponseType.OK)
            dialog.set_default_response(Gtk.ResponseType.OK)
            dialog.set_default_size(800, 600)

            # Create grading curve widget with appropriate aggregate type
            grading_widget = GradingCurveWidget(aggregate_type=aggregate_type)
            
            # Check if there's a pending template to load
            template_name_to_track = None
            if self.pending_grading_template:
                try:
                    if grading_widget.load_from_grading_template(self.pending_grading_template):
                        template_name_to_track = self.pending_grading_template.name
                        self.main_window.update_status(
                            f"Loaded template: {self.pending_grading_template.name}", "success", 3
                        )
                    else:
                        self.main_window.update_status(
                            f"Failed to load template: {self.pending_grading_template.name}", "warning", 3
                        )
                except Exception as e:
                    self.logger.error(f"Error loading pending template: {e}")
                    self.main_window.update_status(f"Error loading template: {e}", "error", 3)
                finally:
                    # Clear the pending template after attempting to load
                    self.pending_grading_template = None
            else:
                # Get the appropriate grading data attribute name
                grading_data_attr = f'_{aggregate_type}_aggregate_grading_data'
                
                # Load existing grading data if available
                if hasattr(self, grading_data_attr):
                    grading_data = getattr(self, grading_data_attr)
                    if grading_data:
                        grading_widget.set_grading_data(grading_data)
            
            # Add to dialog content area
            content_area = dialog.get_content_area()
            content_area.set_margin_top(10)
            content_area.set_margin_bottom(10)
            content_area.set_margin_left(10)
            content_area.set_margin_right(10)
            content_area.pack_start(grading_widget, True, True, 0)
            
            content_area.show_all()

            # Run dialog; Apply stays blocked while the % passing table is invalid
            response = grading_widget.run_dialog(dialog)

            if response == Gtk.ResponseType.OK:
                # Save grading data
                grading_data = grading_widget.get_grading_data()
                setattr(self, grading_data_attr, grading_data)
                
                # Get the current template name from the widget (either from pending template or user selection)
                current_template_name = grading_widget.get_current_template_name()
                if current_template_name:
                    template_name_to_track = current_template_name
                
                # Save template name if a template was loaded
                self.logger.info(f"🔍 DEBUG DIALOG: {aggregate_type} template_name_to_track: {template_name_to_track}")
                self.logger.info(f"🔍 DEBUG DIALOG: {aggregate_type} current_template_name from widget: {current_template_name}")
                if template_name_to_track:
                    template_attr = f'_{aggregate_type}_aggregate_grading_template_name'
                    setattr(self, template_attr, template_name_to_track)
                    self.logger.info(f"🔍 DEBUG DIALOG: Set {template_attr} = {template_name_to_track}")
                    # Update the template label
                    if aggregate_type == "fine" and hasattr(self, 'fine_grading_template_label'):
                        self.fine_grading_template_label.set_markup(f'<span size="small" style="italic" color="green">Template: {template_name_to_track}</span>')
                    elif aggregate_type == "coarse" and hasattr(self, 'coarse_grading_template_label'):
                        self.coarse_grading_template_label.set_markup(f'<span size="small" style="italic" color="green">Template: {template_name_to_track}</span>')
                elif grading_data:
                    # Clear template name if grading was edited without template
                    template_attr = f'_{aggregate_type}_aggregate_grading_template_name'
                    setattr(self, template_attr, None)
                    # Clear the template label
                    if aggregate_type == "fine" and hasattr(self, 'fine_grading_template_label'):
                        self.fine_grading_template_label.set_markup('<span size="small" style="italic"></span>')
                    elif aggregate_type == "coarse" and hasattr(self, 'coarse_grading_template_label'):
                        self.coarse_grading_template_label.set_markup('<span size="small" style="italic"></span>')
                
                # Update the appropriate button tooltip
                if aggregate_type == "fine":
                    button = self.fine_agg_grading_button
                else:
                    button = self.coarse_agg_grading_button
                
                if grading_data:
                    if template_name_to_track:
                        button.set_tooltip_text(f"Grading template: {template_name_to_track} ({len(grading_data)} points)")
                    else:
                        button.set_tooltip_text(f"Grading curve set ({len(grading_data)} points)")
                else:
                    button.set_tooltip_text(f"Edit {aggregate_type} aggregate grading curve")
                
                self.main_window.update_status(f"Grading curve updated for {aggregate_type} aggregate ({aggregate_name})", "success", 3)
                
                if self.auto_calculate_enabled:
                    self._trigger_calculation()
            
            dialog.destroy()
            
        except Exception as e:
            self.logger.error(f"Failed to show {aggregate_type} aggregate grading dialog: {e}")
            self.main_window.update_status(f"Error opening grading dialog: {e}", "error", 5)
    
    # Helper methods
    def _calculate_water_content_from_wb_ratio(self) -> None:
        """Calculate water mass (kg) from W/B ratio (water mass / powder mass)."""
        try:
            wb_ratio = self.wb_ratio_spin.get_value()
            
            # Calculate total powder mass in kg
            total_powder_mass = self._calculate_total_powder_mass()
            
            if total_powder_mass > 0:
                water_mass = wb_ratio * total_powder_mass
                # Block signal to prevent infinite loop
                self.water_content_spin.handler_block_by_func(self._on_water_content_changed)
                self.water_content_spin.set_value(water_mass)
                self.water_content_spin.handler_unblock_by_func(self._on_water_content_changed)
        
        except Exception as e:
            self.logger.warning(f"Failed to calculate water content: {e}")
    
    def _calculate_total_volume_fractions(self) -> None:
        """Calculate and display total volume fractions, checking if they sum to 1.0."""
        try:
            # Get current masses
            fine_agg_mass = self.fine_agg_mass_spin.get_value()
            coarse_agg_mass = self.coarse_agg_mass_spin.get_value()
            air_vol_fraction = self.micro_air_content_spin.get_value()  # This is already a volume fraction (0-1)
            
            # Get powder masses
            total_powder_mass = 0.0
            for row in self.component_rows:
                mass_kg = row['mass_spin'].get_value()
                if mass_kg > 0:
                    total_powder_mass += mass_kg
            
            water_mass = self.water_content_spin.get_value()
            
            # Convert masses to absolute volumes using specific gravities
            powder_volume = total_powder_mass / 3.15  # Typical cement SG
            water_volume = water_mass / 1.0  # Water SG = 1.0
            fine_agg_volume = fine_agg_mass / 2.65 if fine_agg_mass > 0 else 0.0  # Assume SG=2.65
            coarse_agg_volume = coarse_agg_mass / 2.65 if coarse_agg_mass > 0 else 0.0  # Assume SG=2.65
            
            # Calculate total solid volume
            total_solid_volume = powder_volume + water_volume + fine_agg_volume + coarse_agg_volume
            
            # Air volume fraction represents fraction of TOTAL mix volume
            # So if air = 0.05, then solids = 0.95 of total volume
            # Therefore: total_volume = total_solid_volume / (1 - air_vol_fraction)
            if air_vol_fraction < 1.0:
                total_volume = total_solid_volume / (1.0 - air_vol_fraction)
            else:
                total_volume = total_solid_volume
            
            # Calculate volume fractions (normalized to 1.0)
            if total_volume > 0:
                powder_vol_fraction = powder_volume / total_volume
                water_vol_fraction = water_volume / total_volume  
                fine_agg_vol_fraction = fine_agg_volume / total_volume
                coarse_agg_vol_fraction = coarse_agg_volume / total_volume
                # Air volume fraction is already correct from input
                air_vol_fraction_actual = air_vol_fraction
            else:
                powder_vol_fraction = water_vol_fraction = fine_agg_vol_fraction = coarse_agg_vol_fraction = air_vol_fraction_actual = 0.0
            
            # Total volume fraction (should be very close to 1.0)
            total_vol_fraction = powder_vol_fraction + water_vol_fraction + fine_agg_vol_fraction + coarse_agg_vol_fraction + air_vol_fraction_actual
            
            # Update display
            self.total_volume_label.set_text(f"{total_vol_fraction:.3f}")
            
            # Color code based on how close to 1.0
            style_context = self.total_volume_label.get_style_context()
            style_context.remove_class("error")
            style_context.remove_class("warning")
            style_context.remove_class("success")
            
            if abs(total_vol_fraction - 1.0) < 0.001:  # Very close to 1.0
                style_context.add_class("success")
            elif abs(total_vol_fraction - 1.0) < 0.05:  # Somewhat close
                style_context.add_class("warning")
            else:  # Far from 1.0
                style_context.add_class("error")
                
        except Exception as e:
            self.logger.warning(f"Failed to calculate total volume fractions: {e}")
            self.total_volume_label.set_text("—")
    
    def _calculate_powder_and_water_volumes(self) -> Tuple[float, float]:
        """Calculate powder and water volume fractions from current mass inputs."""
        try:
            # Get total powder mass
            total_powder_mass = sum(row['mass_spin'].get_value() for row in self.component_rows)
            water_mass = self.water_content_spin.get_value()
            
            if total_powder_mass <= 0 or water_mass <= 0:
                return 0.0, 0.0
            
            # Calculate volume fractions (simplified calculation)
            # This is a rough estimation for validation purposes
            powder_sg = 3.0  # Average powder specific gravity
            water_sg = 1.0
            
            powder_volume = total_powder_mass / powder_sg
            water_volume = water_mass / water_sg
            
            # Normalize to get volume fractions (relative to total mass/volume basis)
            total_mass = total_powder_mass + water_mass
            total_volume = powder_volume + water_volume
            
            if total_volume <= 0:
                return 0.0, 0.0
            
            # Calculate actual volume fractions on paste basis
            powder_vol_fraction = powder_volume / total_volume
            water_vol_fraction = water_volume / total_volume
            
            return max(0.0, min(1.0, powder_vol_fraction)), max(0.0, min(1.0, water_vol_fraction))
            
        except Exception as e:
            self.logger.warning(f"Failed to calculate powder and water volumes: {e}")
            return 0.0, 0.0

    def _calculate_wb_ratio_from_water_content(self) -> None:
        """Calculate W/B ratio from water mass (kg) (water mass / powder mass)."""
        try:
            water_mass = self.water_content_spin.get_value()
            
            # Calculate total powder mass in kg
            total_powder_mass = self._calculate_total_powder_mass()
            
            if total_powder_mass > 0:
                wb_ratio = water_mass / total_powder_mass
                # Block signal to prevent infinite loop
                self.wb_ratio_spin.handler_block_by_func(self._on_wb_ratio_changed)
                self.wb_ratio_spin.set_value(wb_ratio)
                self.wb_ratio_spin.handler_unblock_by_func(self._on_wb_ratio_changed)
        
        except Exception as e:
            self.logger.warning(f"Failed to calculate W/B ratio: {e}")
    
    def _calculate_total_powder_mass(self) -> float:
        """Calculate total powder mass in kg (all materials from MaterialSelector are powder)."""
        total_powder = 0.0

        for row in self.component_rows:
            material_selector = row.get('material_selector')
            if material_selector:
                material_name = material_selector.get_selected_material_name()
                if material_name:
                    total_powder += row['mass_spin'].get_value()

        return total_powder
    
    def _calculate_powder_specific_gravity(self) -> float:
        """Calculate mass-weighted average specific gravity of all powder components."""
        total_weighted_sg = 0.0
        total_powder_mass = 0.0

        for row in self.component_rows:
            material_selector = row.get('material_selector')
            if material_selector:
                material_name = material_selector.get_selected_material_name()
                if material_name:
                    try:
                        mass_kg = row['mass_spin'].get_value()
                        # Get SG from the material_selector's sg_label
                        sg_text = material_selector.sg_label.get_text()
                        # Handle "SG: X.XXX" format
                        if sg_text.startswith("SG:"):
                            sg_text = sg_text.replace("SG:", "").strip()
                        if mass_kg > 0 and sg_text and sg_text not in ("—", "--", "N/A"):
                            sg = float(sg_text)
                            total_weighted_sg += mass_kg * sg
                            total_powder_mass += mass_kg
                    except (ValueError, TypeError):
                        continue

        if total_powder_mass > 0:
            return total_weighted_sg / total_powder_mass
        else:
            return 3.15  # Default cement specific gravity
    
    def _calculate_volumes_from_masses(self) -> Dict[str, float]:
        """Convert masses to volumes using specific gravities."""
        # Water specific gravity is 1.0
        water_sg = 1.0
        
        # Calculate powder specific gravity (mass-weighted average)
        powder_sg = self._calculate_powder_specific_gravity()
        
        # Get masses
        powder_mass = self._calculate_total_powder_mass()
        water_mass = self.water_content_spin.get_value()
        
        # Calculate volumes (Volume = Mass / Specific Gravity)
        powder_volume = powder_mass / powder_sg if powder_sg > 0 else 0.0
        water_volume = water_mass / water_sg
        
        return {
            'powder_volume': powder_volume,
            'water_volume': water_volume,
            'paste_volume': powder_volume + water_volume,
            'powder_sg': powder_sg,
            'water_sg': water_sg
        }
    
    def _trigger_calculation(self) -> None:
        """Trigger calculation after a short delay."""
        # Simple approach: just set a new timer and let old ones expire naturally
        # This avoids the GObject.source_remove warning entirely
        self.validation_timer = GObject.timeout_add(500, self._perform_calculations)
    
    def _perform_calculations(self) -> bool:
        """Perform mix calculations and update display."""
        try:
            # Create current mix design from UI
            mix_design = self._create_mix_design_from_ui()
            if not mix_design:
                return False
            
            # Calculate properties
            properties = self.mix_service.calculate_mix_properties(mix_design)
            
            # Update properties display
            self._update_properties_display(properties)
            
            # Update status
            self.status_label.set_markup('<span size="small" color="green">Calculations updated</span>')
            
            self.validation_timer = None
            return False  # Don't repeat timer
        
        except Exception as e:
            self.logger.warning(f"Calculation failed: {e}")
            self.status_label.set_markup(f'<span size="small" color="red">Calculation error: {e}</span>')
            self.validation_timer = None
            return False
    
    def _check_unassigned_masses(self) -> List[str]:
        """Find masses entered for materials that were never selected.

        Every component-building path adds such a mass to the denominator
        (total solid / total concrete mass) but skips the component itself,
        because the component requires a material name. The mass therefore
        vanishes from the mix while still shrinking every other fraction,
        which surfaces downstream as the misleading "mass fractions sum to
        0.526, should be 1.0". Report the cause instead.

        @return list of human-readable problems, empty when the mix is clean
        """
        problems: List[str] = []
        try:
            for i, row in enumerate(self.component_rows, start=1):
                mass_kg = row['mass_spin'].get_value()
                if mass_kg <= 0:
                    continue
                material_selector = row.get('material_selector')
                name = (material_selector.get_selected_material_name()
                        if material_selector else None)
                if not name:
                    problems.append(
                        f"Component row {i} has {mass_kg:g} kg but no material is "
                        f"selected — choose a material, or set its mass to 0."
                    )

            for label, combo, spin in (
                ("Fine aggregate", self.fine_agg_combo, self.fine_agg_mass_spin),
                ("Coarse aggregate", self.coarse_agg_combo, self.coarse_agg_mass_spin),
            ):
                mass_kg = spin.get_value()
                name = combo.get_active_id()
                if mass_kg > 0 and (not name or name == ""):
                    problems.append(
                        f"{label} has {mass_kg:g} kg but no aggregate is selected — "
                        f"choose one from the dropdown, or set its mass to 0."
                    )
        except Exception as e:
            self.logger.warning(f"Unassigned-mass check failed: {e}")
        return problems

    def _perform_validation(self) -> None:
        """Perform mix validation and update display."""
        try:
            # Masses entered against unselected materials are silently dropped
            # from the component list, so report them before the arithmetic
            # symptom they would otherwise produce.
            problems = self._check_unassigned_masses()
            if problems:
                self._update_validation_display({
                    'is_valid': False,
                    'errors': problems,
                    'warnings': [],
                    'recommendations': [],
                })
                self.main_window.update_status(problems[0], "error", 8)
                return

            # Create current mix design from UI
            mix_design = self._create_mix_design_from_ui()
            if not mix_design:
                return
            
            # Validate mix design
            validation_result = self.mix_service.validate_mix_design(mix_design)
            
            # Update validation display
            self._update_validation_display(validation_result)
            
        except Exception as e:
            self.logger.error(f"Validation failed: {e}")
            self.main_window.update_status(f"Validation error: {e}", "error", 5)
    
    def _create_mix_design_from_ui(self) -> Optional[MixDesign]:
        """Create a MixDesign object from current UI state."""
        try:
            # Masses belonging to unselected materials are dropped below but
            # still counted in total_solid_mass, so surface them by name here
            # rather than letting the fraction sum look wrong for no reason.
            for problem in self._check_unassigned_masses():
                self.logger.error(f"Mix design input problem: {problem}")
            self.logger.debug(f"DEBUG: _create_mix_design_from_ui - found {len(self.component_rows)} UI component rows")
            for i, row in enumerate(self.component_rows):
                material_selector = row.get('material_selector')
                name = material_selector.get_selected_material_name() if material_selector else None
                mass_kg = row['mass_spin'].get_value()
                self.logger.debug(f"DEBUG: UI Row {i+1}: name='{name}', mass={mass_kg}")
            mix_name = self.mix_name_entry.get_text().strip()
            if not mix_name:
                mix_name = "Untitled Mix"
            
            # Create components
            components = []
            total_component_mass = 0.0
            
            # Calculate total mass of components only (excluding water)
            for row in self.component_rows:
                mass_kg = row['mass_spin'].get_value()
                if mass_kg > 0:
                    total_component_mass += mass_kg
            
            # Get aggregate masses first
            fine_agg_mass = self.fine_agg_mass_spin.get_value()
            coarse_agg_mass = self.coarse_agg_mass_spin.get_value()
            
            # Calculate total mass including water and aggregates
            water_mass = self.water_content_spin.get_value()
            total_mass_all = total_component_mass + water_mass + fine_agg_mass + coarse_agg_mass
            
            # Calculate total solid mass (excluding water) for mass fraction calculation
            total_solid_mass = total_component_mass + fine_agg_mass + coarse_agg_mass
            
            # Create components with mass fractions (relative to total solid mass, excluding water)
            for row in self.component_rows:
                material_selector = row.get('material_selector')
                if not material_selector:
                    continue

                name = material_selector.get_selected_material_name()
                mass_kg = row['mass_spin'].get_value()

                if name and mass_kg > 0 and total_solid_mass > 0:
                    # Get SG from the material selector's SG label
                    sg = 3.15  # Default
                    try:
                        sg_text = material_selector.sg_label.get_text()
                        if sg_text and sg_text.startswith("SG: ") and sg_text != "SG: --":
                            sg = float(sg_text.replace("SG: ", ""))
                    except (ValueError, TypeError):
                        pass
                    material_type = MaterialType.CEMENT  # Use CEMENT as default for THAMES materials
                    self.logger.debug(f"COMPONENT DEBUG: {name} - mass={mass_kg}, sg={sg}")

                    # Convert kg to mass fraction (relative to total solid mass, excluding water)
                    mass_fraction = mass_kg / total_solid_mass

                    component = MixComponent(
                        material_name=name,
                        material_type=material_type,
                        mass_fraction=mass_fraction,
                        specific_gravity=sg
                    )
                    components.append(component)
            
            # Aggregate masses already obtained above and included in total_mass_all
            
            # Add fine aggregate if selected
            fine_agg_name = self.fine_agg_combo.get_active_id()
            if fine_agg_name and fine_agg_name != "" and fine_agg_mass > 0:
                # Use default aggregate specific gravity
                fine_agg_sg = 2.65  # Typical aggregate specific gravity
                try:
                    fine_agg_sg = self.mix_service._get_material_specific_gravity(fine_agg_name, MaterialType.AGGREGATE)
                except:
                    pass  # Use default if lookup fails
                
                # Calculate mass fraction (using total solid mass, excluding water)
                mass_fraction = fine_agg_mass / total_solid_mass if total_solid_mass > 0 else 0.0
                
                fine_agg_component = MixComponent(
                    material_name=fine_agg_name,
                    material_type=MaterialType.AGGREGATE,
                    mass_fraction=mass_fraction,
                    specific_gravity=fine_agg_sg
                )
                components.append(fine_agg_component)
            
            # Add coarse aggregate if selected
            coarse_agg_name = self.coarse_agg_combo.get_active_id()
            if coarse_agg_name and coarse_agg_name != "" and coarse_agg_mass > 0:
                # Use default aggregate specific gravity
                coarse_agg_sg = 2.65  # Typical aggregate specific gravity
                try:
                    coarse_agg_sg = self.mix_service._get_material_specific_gravity(coarse_agg_name, MaterialType.AGGREGATE)
                except:
                    pass  # Use default if lookup fails
                
                # Calculate mass fraction (using total solid mass, excluding water)
                mass_fraction = coarse_agg_mass / total_solid_mass if total_solid_mass > 0 else 0.0
                
                coarse_agg_component = MixComponent(
                    material_name=coarse_agg_name,
                    material_type=MaterialType.AGGREGATE,
                    mass_fraction=mass_fraction,
                    specific_gravity=coarse_agg_sg
                )
                components.append(coarse_agg_component)
            
            if not components:
                return None
            
            # Validate components using centralized validation
            validation_components = [
                ComponentData(
                    material_name=comp.material_name,
                    material_type=comp.material_type.value if hasattr(comp.material_type, 'value') else str(comp.material_type),
                    mass_fraction=comp.mass_fraction,
                    volume_fraction=comp.volume_fraction,
                    specific_gravity=comp.specific_gravity
                )
                for comp in components
            ]
            
            # Quick validation for immediate feedback
            is_valid, error_msg = MixDesignValidator.validate_mass_fractions_only(validation_components)
            if not is_valid:
                self.logger.error(f"Mass fraction validation failed: {error_msg}")
                self.main_window.update_status(f"Validation error: {error_msg}", "error", 5)
                return None
            
            # Log validation success
            total_mass_fraction = sum(comp.mass_fraction for comp in components)
            self.logger.debug(f"Mass fraction validation passed: {total_mass_fraction:.6f} = 1.000")
            
            # Create mix design
            # Note: Water is NOT added as a separate component since it's handled via total_water_content
            # total_water_content should be the water mass fraction relative to solids only (for genmic calculations)
            water_mass_fraction_to_solids = water_mass / total_solid_mass if total_solid_mass > 0 else 0.0
            self.logger.debug(f"WATER DEBUG: water_mass={water_mass}, total_solid_mass={total_solid_mass}, water_fraction={water_mass_fraction_to_solids:.6f}")
            
            mix_design = MixDesign(
                name=mix_name,
                components=components,
                water_binder_ratio=self.wb_ratio_spin.get_value(),
                total_water_content=water_mass_fraction_to_solids,  # Water mass fraction relative to solids
                air_content=self.micro_air_content_spin.get_value()  # Already a volume fraction
            )
            
            return mix_design
            
        except Exception as e:
            self.logger.error(f"Failed to create mix design from UI: {e}")
            return None
    
    def _update_real_time_validation(self) -> None:
        """Update validation status in real-time as user types."""
        try:
            # Flag a mass typed against an unselected material as soon as it is
            # entered, rather than waiting for Validate and then reporting the
            # arithmetic symptom (fractions that no longer sum to 1). Skipped
            # while a saved mix is loading, because the load sets masses and
            # dropdowns in separate steps and would flash a false error.
            if getattr(self, "_loading_in_progress", False):
                return
            problems = self._check_unassigned_masses()
            if problems:
                self.main_window.update_status(f"⚠ {problems[0]}", "warning", 6)
                self._update_validation_display({
                    'is_valid': False,
                    'errors': problems,
                    'warnings': [],
                    'recommendations': [],
                })
                return

            # Get current components for validation
            validation_components = self._get_current_components_for_validation()
            if not validation_components:
                return
            
            # Quick validation
            is_valid, error_msg = MixDesignValidator.validate_mass_fractions_only(validation_components)
            
            # Update UI feedback
            if is_valid:
                self.main_window.update_status("✓ Valid mix proportions", "success", 2)
            else:
                self.main_window.update_status(f"⚠ {error_msg}", "warning", 3)
                
        except Exception as e:
            self.logger.error(f"Real-time validation error: {e}")
    
    def _get_current_components_for_validation(self) -> List[ComponentData]:
        """Get current components in format suitable for validation."""
        try:
            components = []

            # Get powder components
            for row in self.component_rows:
                material_selector = row.get('material_selector')
                if not material_selector:
                    continue

                material_type = 'thames_material'
                material_name = material_selector.get_selected_material_name()
                mass_kg = row['mass_spin'].get_value()

                if material_name and mass_kg > 0:
                    # Get specific gravity from the material selector's SG label
                    specific_gravity = 3.15  # Default
                    try:
                        sg_text = material_selector.sg_label.get_text()
                        if sg_text and sg_text.startswith("SG: ") and sg_text != "SG: --":
                            specific_gravity = float(sg_text.replace("SG: ", ""))
                    except (ValueError, TypeError, AttributeError):
                        pass

                    components.append(ComponentData(
                        material_name=material_name,
                        material_type=material_type,
                        mass_fraction=0.0,  # Will be calculated below
                        volume_fraction=0.0,  # Will be calculated below
                        specific_gravity=specific_gravity
                    ))
            
            # Get aggregate components
            fine_agg_mass = self.fine_agg_mass_spin.get_value()
            coarse_agg_mass = self.coarse_agg_mass_spin.get_value()
            
            # Calculate total solid mass
            powder_mass = sum(row['mass_spin'].get_value() for row in self.component_rows)
            total_solid_mass = powder_mass + fine_agg_mass + coarse_agg_mass
            
            if total_solid_mass <= 0:
                return []
            
            # Update mass fractions for powder components
            for i, row in enumerate(self.component_rows):
                if i < len(components):
                    mass_kg = row['mass_spin'].get_value()
                    components[i].mass_fraction = mass_kg / total_solid_mass
                    components[i].volume_fraction = components[i].mass_fraction / components[i].specific_gravity
            
            # Add aggregates if present
            fine_agg_name = self.fine_agg_combo.get_active_id()
            if fine_agg_name and fine_agg_name != "" and fine_agg_mass > 0:
                components.append(ComponentData(
                    material_name=fine_agg_name,
                    material_type="aggregate",
                    mass_fraction=fine_agg_mass / total_solid_mass,
                    volume_fraction=(fine_agg_mass / total_solid_mass) / 2.65,
                    specific_gravity=2.65
                ))
            
            coarse_agg_name = self.coarse_agg_combo.get_active_id()
            if coarse_agg_name and coarse_agg_name != "" and coarse_agg_mass > 0:
                components.append(ComponentData(
                    material_name=coarse_agg_name,
                    material_type="aggregate",
                    mass_fraction=coarse_agg_mass / total_solid_mass,
                    volume_fraction=(coarse_agg_mass / total_solid_mass) / 2.65,
                    specific_gravity=2.65
                ))
            
            return components
            
        except Exception as e:
            self.logger.error(f"Error getting components for validation: {e}")
            return []
    
    def _update_properties_display(self, properties: Dict[str, Any]) -> None:
        """Update the properties display with calculated values."""
        try:
            # Update property labels with volume information
            self.property_labels['powder_sg'].set_text(f"{properties.get('powder_specific_gravity', 0):.3f}")
            self.property_labels['powder_volume'].set_text(f"{properties.get('powder_volume_fraction', 0):.1%}")
            self.property_labels['water_volume'].set_text(f"{properties.get('water_volume_fraction', 0):.1%}")
            self.property_labels['paste_volume'].set_text(f"{properties.get('paste_volume_fraction', 0):.1%}")
            self.property_labels['air_volume'].set_text(f"{properties.get('air_volume_fraction', 0):.1%}")
            self.property_labels['total_aggregate'].set_text(f"{properties.get('total_aggregate_fraction', 0):.1%}")
            
            # Also update volume calculations from UI inputs directly
            volume_data = self._calculate_volumes_from_masses()
            if volume_data:
                # Display additional volume information in status
                powder_vol = volume_data['powder_volume']
                water_vol = volume_data['water_volume']
                paste_vol = volume_data['paste_volume']
                powder_sg = volume_data['powder_sg']
                
                self.status_label.set_markup(
                    f'<span size="small">Volumes: Powder={powder_vol:.1f}, Water={water_vol:.1f}, '
                    f'Paste={paste_vol:.1f} | Powder SG={powder_sg:.3f}</span>'
                )
                
        except Exception as e:
            self.logger.warning(f"Failed to update properties display: {e}")
    
    def _update_validation_display(self, validation_result: Dict[str, Any]) -> None:
        """Update the validation display with results."""
        try:
            text_buffer = self.validation_textview.get_buffer()
            text_buffer.set_text("")
            
            # Status
            if validation_result['is_valid']:
                text_buffer.insert_at_cursor("✓ Mix design is valid\n\n")
            else:
                text_buffer.insert_at_cursor("✗ Mix design has errors\n\n")
            
            # Errors
            if validation_result['errors']:
                text_buffer.insert_at_cursor("ERRORS:\n")
                for error in validation_result['errors']:
                    text_buffer.insert_at_cursor(f"• {error}\n")
                text_buffer.insert_at_cursor("\n")
            
            # Warnings
            if validation_result['warnings']:
                text_buffer.insert_at_cursor("WARNINGS:\n")
                for warning in validation_result['warnings']:
                    text_buffer.insert_at_cursor(f"• {warning}\n")
                text_buffer.insert_at_cursor("\n")
            
            # Recommendations
            if validation_result['recommendations']:
                text_buffer.insert_at_cursor("RECOMMENDATIONS:\n")
                for rec in validation_result['recommendations']:
                    text_buffer.insert_at_cursor(f"• {rec}\n")
            
        except Exception as e:
            self.logger.warning(f"Failed to update validation display: {e}")
    
    def _clear_mix_design(self) -> None:
        """Clear the current mix design."""
        # Clear mix name
        self.mix_name_entry.set_text("")
        
        # Remove all component rows
        for row in self.component_rows[:]:
            self.components_box.remove(row['box'])
        self.component_rows.clear()
        
        # Clear grading template names
        self._fine_aggregate_grading_template_name = None
        self._coarse_aggregate_grading_template_name = None
        # Clear grading template labels
        if hasattr(self, 'fine_grading_template_label'):
            self.fine_grading_template_label.set_markup('<span size="small" style="italic"></span>')
        if hasattr(self, 'coarse_grading_template_label'):
            self.coarse_grading_template_label.set_markup('<span size="small" style="italic"></span>')
        
        # Reset water and air values
        self.wb_ratio_spin.set_value(0.40)
        self.water_content_spin.set_value(0.40)  # Default to match W/B ratio
        self.micro_air_content_spin.set_value(0.0)  # 5% volume fraction
        
        # Reset microstructure parameters
        self.system_size_x_spin.set_value(100)
        self.system_size_y_spin.set_value(100)
        self.system_size_z_spin.set_value(100)
        self.dispersion_factor_spin.set_value(0)  # Default to no dispersion
        
        # Clear properties and validation
        for label in self.property_labels.values():
            label.set_text("—")
        
        self.validation_textview.get_buffer().set_text("Ready for new mix design")
        
        # Update status
        self.status_label.set_markup('<span size="small">Ready to design mix</span>')
    
    def _on_reset_mix_clicked(self, button) -> None:
        """Handle reset button click to restore all defaults."""
        # Show confirmation dialog
        confirm_dialog = Gtk.MessageDialog(
            transient_for=self.main_window,
            flags=0,
            message_type=Gtk.MessageType.QUESTION,
            buttons=Gtk.ButtonsType.YES_NO,
            text="Reset Mix Design to Defaults?"
        )
        confirm_dialog.format_secondary_text(
            "This will reset all parameters to their default values. Any unsaved changes will be lost."
        )
        
        response = confirm_dialog.run()
        confirm_dialog.destroy()
        
        if response == Gtk.ResponseType.YES:
            self._reset_to_defaults()
            self.main_window.update_status("Mix design reset to default values", "info", 3)
    
    def _reset_to_defaults(self) -> None:
        """Reset ALL mix design parameters to their default values."""
        # Clear mix name
        self.mix_name_entry.set_text("")
        
        # Remove all component rows
        for row in self.component_rows[:]:
            self.components_box.remove(row['box'])
        self.component_rows.clear()
        
        # Reset basic parameters to defaults
        self.wb_ratio_spin.set_value(0.40)
        self.water_content_spin.set_value(0.40)
        self.micro_air_content_spin.set_value(0.0)
        
        # Reset system size parameters (individual X, Y, Z dimensions)
        self.system_size_x_spin.set_value(100)
        self.system_size_y_spin.set_value(100)
        self.system_size_z_spin.set_value(100)
        
        # Reset resolution parameter
        self.resolution_spin.set_value(1.0)
        
        # Reset random seed
        self.random_seed_spin.set_value(-1)
        
        # Reset flocculation parameters
        self.flocculation_check.set_active(False)
        self.flocculation_spin.set_value(0.0)
        
        # Reset dispersion parameter
        self.dispersion_factor_spin.set_value(0)
        
        # Reset auto-calculation setting
        self.auto_calc_switch.set_active(True)
        
        # Reset fine aggregate parameters
        self.fine_agg_combo.set_active(0)  # Set to first item (usually "-- Select --")
        self.fine_agg_mass_spin.set_value(0.0)
        
        # Reset coarse aggregate parameters
        self.coarse_agg_combo.set_active(0)  # Set to first item (usually "-- Select --")
        self.coarse_agg_mass_spin.set_value(0.0)
        
        # Reset shape sets to first item (usually "spherical")
        self.cement_shape_combo.set_active(0)
        self.fine_agg_shape_combo.set_active(0)
        self.coarse_agg_shape_combo.set_active(0)
        
        # Clear properties and validation displays
        for label in self.property_labels.values():
            label.set_text("—")
        
        self.validation_textview.get_buffer().set_text("Ready for new mix design")
        
        # Update status
        self.status_label.set_markup('<span size="small">Ready to design mix</span>')
        
        # Trigger recalculation to update display
        self._trigger_calculation()
        
        self.logger.info("Mix design cleared")
    
    def _create_microstructure_input_file(self, saved_mix_design_id: Optional[int] = None) -> None:
        """Create microstructure input file after validation."""
        try:
            # Step 1: Validate mix name
            if not self._validate_mix_name():
                self.main_window.update_status("Please fix mix name issues before proceeding", "error", 5)
                return
            
            # Step 2: Validate mix design
            mix_design = self._create_mix_design_from_ui()
            if not mix_design:
                self.main_window.update_status("Unable to create mix design - please check inputs", "error", 5)
                return
            
            # Step 3: Validate the mix design
            validation_result = self.mix_service.validate_mix_design(mix_design)
            if not validation_result['is_valid']:
                # Show validation errors
                error_msg = "Mix validation failed:\n" + "\n".join(validation_result['errors'])
                dialog = Gtk.MessageDialog(
                    transient_for=self.main_window,
                    message_type=Gtk.MessageType.ERROR,
                    buttons=Gtk.ButtonsType.OK,
                    text="Mix Design Validation Failed"
                )
                dialog.format_secondary_text(error_msg)
                dialog.run()
                dialog.destroy()
                return
            
            # Step 4: Load database MixDesign model for input generation
            if not saved_mix_design_id:
                self.logger.error("No saved mix design ID - cannot generate input file")
                self.main_window.update_status("Mix design must be saved before generating microstructure", "error", 5)
                return

            from app.models.mix_design import MixDesign as MixDesignModel
            with self.service_container.database_service.get_read_only_session() as session:
                db_mix_design = session.query(MixDesignModel).filter_by(id=saved_mix_design_id).first()
                if not db_mix_design:
                    self.logger.error(f"Could not load mix design {saved_mix_design_id} from database")
                    self.main_window.update_status("Failed to load mix design from database", "error", 5)
                    return

            # Step 5: Name the mix folder. It is created below, just before its first
            # file is written, so an earlier failure leaves nothing behind.
            operations_dir = str(self.service_container.config_manager.directories.operations_path)
            mix_name_safe = self._safe_mix_name(mix_design.name)
            mix_folder_path = os.path.join(operations_dir, mix_name_safe)
            input_file_path = Path(mix_folder_path) / f"{mix_name_safe}_input.txt"

            # Check if aggregates are present in the mix design
            has_aggregate = (
                (db_mix_design.fine_aggregate_mass or 0.0) > 0.0 or
                (db_mix_design.coarse_aggregate_mass or 0.0) > 0.0
            )
            if has_aggregate:
                self.logger.info("Aggregate detected in mix - will add aggregate slab to microstructure")

            # (Prior "orphan aggregate" warning dialog removed in S64: the
            # aggregate combos are enable-gated on the corresponding mass
            # being non-zero, and revert to the "-- Select --" placeholder
            # when mass drops to 0. An orphan (name set, mass 0) is
            # unreachable through the UI, so the dialog was dead code.)

            # Get shape database path for real-shape particles
            # Check if any material in the mix uses real shapes (particle_shape_type = 1)
            shape_database_path = None
            has_real_shapes = False
            for component in db_mix_design.components:
                material_id = component.get('material_id')
                if material_id and material_id > 0:
                    material = self.material_service.get_by_id(material_id)
                    if material and material.particle_shape_type == 1:
                        has_real_shapes = True
                        self.logger.info(f"Material '{material.name}' uses real shapes: {material.particle_shape_set}")
                        break

            if has_real_shapes:
                # Real shapes detected - get the base path to the shape database
                shape_database_path = Path(self.microstructure_service.particle_shape_base_path)
                self.logger.info(f"Real-shape particles enabled, shape database path: {shape_database_path}")

            try:
                # Step 6: Generate input file using MicgenInputService
                # (which also writes the correlation files)
                os.makedirs(mix_folder_path, exist_ok=True)
                self.logger.info(f"Created mix folder: {mix_folder_path}")
                self.logger.info(f"Generating micgen input file: {input_file_path}")
                phase_mapping = self.micgen_input_service.generate_input_file(
                    mix_design=db_mix_design,
                    output_path=input_file_path,
                    microstructure_filename=f"{mix_name_safe}.thames.img",
                    particle_id_filename=f"{mix_name_safe}.thames.pimg",
                    add_aggregate_slab=has_aggregate,
                    add_void_phase=False,
                    shape_database_path=shape_database_path
                )
                self.logger.info(f"Successfully generated input file with {len(phase_mapping.micro_to_gem)} phases")

                # Step 6b: Save phase mapping and color mapping for Results page
                mix_folder = Path(mix_folder_path)

                # Save phase ID mapping (for later use in hydration, visualization)
                self.phase_color_service.save_phase_id_mapping(
                    phase_mapping=phase_mapping,
                    operation_name=mix_name_safe,
                    output_dir=mix_folder
                )
                self.logger.info(f"Saved phase ID mapping to {mix_folder}")

                # Create and save color mapping (colors based on phase names)
                color_mapping = self.phase_color_service.create_color_mapping(
                    operation_name=mix_name_safe,
                    phase_id_mapping=phase_mapping
                )
                self.phase_color_service.save_color_mapping(
                    color_mapping=color_mapping,
                    output_dir=mix_folder
                )
                self.logger.info(f"Saved phase color mapping to {mix_folder}")

                # Step 7: Execute genmic (reuse existing execution logic)
                self._execute_genmic_program(input_file_path, mix_design.name, saved_mix_design_id)

            except Exception as e:
                self.logger.error(f"Failed to generate micgen input: {e}")
                import traceback
                self.logger.error(f"Traceback: {traceback.format_exc()}")
                try:
                    # An empty leftover folder would block this mix name.
                    # rmdir refuses a folder that has files in it.
                    os.rmdir(mix_folder_path)
                    self._validate_mix_name()
                except OSError:
                    pass
                self._show_generation_stopped("its input files could not be written", e)
            
        except Exception as e:
            self.logger.error(f"Failed to create microstructure input file: {e}")
            self.main_window.update_status(f"Error creating input file: {e}", "error", 5)
    
    def _get_microstructure_parameters(self) -> Dict[str, Any]:
        """Get microstructure parameters from UI."""
        return {
            'system_size_x': int(self.system_size_x_spin.get_value()),
            'system_size_y': int(self.system_size_y_spin.get_value()),
            'system_size_z': int(self.system_size_z_spin.get_value()),
            'resolution': self.resolution_spin.get_value(),
            'water_binder_ratio': self.wb_ratio_spin.get_value(),
            'fine_aggregate_volume_fraction': self._calculate_aggregate_volume_fraction('fine'),
            'coarse_aggregate_volume_fraction': self._calculate_aggregate_volume_fraction('coarse'),
            'air_content': self.micro_air_content_spin.get_value(),
            'cement_shape_set': self.cement_shape_combo.get_active_id() or "sphere",
            'fine_aggregate_shape_set': self.fine_agg_shape_combo.get_active_id() or "sphere",
            'coarse_aggregate_shape_set': self.coarse_agg_shape_combo.get_active_id() or "sphere",
            'flocculation_enabled': self.flocculation_check.get_active(),
            'flocculation_degree': self.flocculation_spin.get_value(),
            'dispersion_factor': int(self.dispersion_factor_spin.get_value()),
            'random_seed': int(self.random_seed_spin.get_value())
        }
    
    def _get_material_psd_data(self, material_name: str, material_type: MaterialType) -> List[Tuple[float, float]]:
        """Get PSD data for a material and convert to standard 0.25-75 μm range."""
        try:
            with self.service_container.database_service.get_read_only_session() as session:
                # Get material data
                if material_type == MaterialType.CEMENT:
                    from app.models.cement import Cement
                    material = session.query(Cement).filter_by(name=material_name).first()
                elif material_type == MaterialType.FLY_ASH:
                    from app.models.fly_ash import FlyAsh
                    material = session.query(FlyAsh).filter_by(name=material_name).first()
                elif material_type == MaterialType.SLAG:
                    from app.models.slag import Slag
                    material = session.query(Slag).filter_by(name=material_name).first()
                elif material_type == MaterialType.FILLER:
                    from app.models.filler import Filler
                    material = session.query(Filler).filter_by(name=material_name).first()
                else:
                    return self._generate_default_psd()
                
                if not material:
                    self.logger.warning(f"Material {material_name} not found, using default PSD")
                    return self._generate_default_psd()
                
                # Check PSD mode and convert accordingly
                if hasattr(material, 'psd_mode') and material.psd_mode:
                    if material.psd_mode == 'custom' and material.psd_custom_points:
                        # Parse custom points and convert to standard range
                        custom_points = json.loads(material.psd_custom_points)
                        return self._convert_custom_psd_to_standard_range(custom_points)
                    
                    elif material.psd_mode == 'rosin_rammler':
                        # Convert Rosin-Rammler parameters to custom points
                        return self._convert_rosin_rammler_to_points(
                            material.psd_d50, material.psd_n, material.psd_dmax
                        )
                    
                    elif material.psd_mode == 'log_normal':
                        # Convert log-normal parameters to custom points
                        return self._convert_log_normal_to_points(
                            material.psd_d50, material.psd_n
                        )
                
                # Fallback to default PSD
                self.logger.warning(f"No PSD data found for {material_name}, using default")
                return self._generate_default_psd()
                
        except Exception as e:
            self.logger.error(f"Failed to get PSD data for {material_name}: {e}")
            return self._generate_default_psd()
    
    def _convert_custom_psd_to_standard_range(self, custom_points: List[List[float]]) -> List[Tuple[float, float]]:
        """Convert custom PSD points to standard 0.25-75 μm range and bin for genmic.c."""
        try:
            # Extract diameters and volume fractions
            diameters = np.array([point[0] for point in custom_points])
            volume_fractions = np.array([point[1] for point in custom_points])
            
            # Filter to 0.25-75 μm range
            mask = (diameters >= 0.25) & (diameters <= 75.0)
            
            if not np.any(mask):
                self.logger.warning("No PSD data in 0.25-75 μm range, using default")
                return self._generate_default_psd()
            
            filtered_diameters = diameters[mask]
            filtered_fractions = volume_fractions[mask]
            
            # Normalize volume fractions to sum to 1.0
            if np.sum(filtered_fractions) > 0:
                filtered_fractions = filtered_fractions / np.sum(filtered_fractions)
            
            # Convert to discrete points and bin for genmic.c
            discrete_points = [(float(d), float(f)) for d, f in zip(filtered_diameters, filtered_fractions)]
            return self._bin_psd_for_genmic(discrete_points)
            
        except Exception as e:
            self.logger.error(f"Failed to convert custom PSD: {e}")
            return self._generate_default_psd()
    
    def _convert_rosin_rammler_to_points(self, d50: float, n: float, dmax: float = None) -> List[Tuple[float, float]]:
        """Convert Rosin-Rammler parameters to discrete points and bin for genmic.c."""
        try:
            if not d50 or not n:
                return self._generate_default_psd()
            
            # Create diameter range from 0.25 to 75 μm (or dmax if smaller)
            max_diameter = min(75.0, dmax if dmax else 75.0)
            diameters = np.logspace(np.log10(0.25), np.log10(max_diameter), 30)
            
            # Rosin-Rammler cumulative distribution: R = 1 - exp(-(d/d50)^n)
            # where d50 is the characteristic diameter
            cumulative = 1 - np.exp(-((diameters / d50) ** n))
            
            # Convert cumulative to differential (volume fractions)
            volume_fractions = np.diff(np.concatenate([[0], cumulative]))
            
            # Ensure we have the right number of points
            if len(volume_fractions) < len(diameters):
                volume_fractions = np.append(volume_fractions, 0)
            
            # Normalize to sum to 1.0
            volume_fractions = volume_fractions / np.sum(volume_fractions)
            
            # Convert to discrete points and bin for genmic.c
            discrete_points = [(float(d), float(f)) for d, f in zip(diameters, volume_fractions)]
            return self._bin_psd_for_genmic(discrete_points)
            
        except Exception as e:
            self.logger.error(f"Failed to convert Rosin-Rammler PSD: {e}")
            return self._generate_default_psd()
    
    def _convert_log_normal_to_points(self, d50: float, sigma: float) -> List[Tuple[float, float]]:
        """Convert log-normal parameters to discrete points and bin for genmic.c."""
        try:
            if not d50 or not sigma:
                return self._generate_default_psd()
            
            # Create diameter range from 0.25 to 75 μm
            diameters = np.logspace(np.log10(0.25), np.log10(75.0), 30)
            
            # Log-normal probability density function
            from scipy.stats import lognorm
            
            # Convert d50 to scale parameter (median)
            s = sigma  # shape parameter
            scale = d50  # scale parameter
            
            # Calculate probability density and convert to volume fractions
            pdf_values = lognorm.pdf(diameters, s=s, scale=scale)
            
            # Normalize to get volume fractions
            volume_fractions = pdf_values / np.sum(pdf_values)
            
            # Convert to discrete points and bin for genmic.c
            discrete_points = [(float(d), float(f)) for d, f in zip(diameters, volume_fractions)]
            return self._bin_psd_for_genmic(discrete_points)
            
        except Exception as e:
            self.logger.error(f"Failed to convert log-normal PSD: {e}")
            return self._generate_default_psd()
    
    def _bin_psd_for_genmic(self, psd_data: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
        """Bin PSD data into integer diameter bins for genmic.c input.
        
        Binning rules:
        - Diameter range (0, 1.5) goes into bin for diameter 1
        - Diameter range [1.5, 2.5) goes into bin for diameter 2
        - Diameter range [2.5, 3.5) goes into bin for diameter 3
        - And so on...
        """
        try:
            # Create bins for diameters 1 through 75
            bin_fractions = {}
            
            for diameter, volume_fraction in psd_data:
                # Determine which integer bin this diameter belongs to
                if diameter < 1.5:
                    bin_diameter = 1
                else:
                    bin_diameter = int(round(diameter))
                    # Ensure we're within reasonable bounds
                    if bin_diameter < 1:
                        bin_diameter = 1
                    elif bin_diameter > 75:
                        bin_diameter = 75
                
                # Add volume fraction to the appropriate bin
                if bin_diameter in bin_fractions:
                    bin_fractions[bin_diameter] += volume_fraction
                else:
                    bin_fractions[bin_diameter] = volume_fraction
            
            # Convert to sorted list of tuples (diameter, volume_fraction)
            binned_data = [(float(diameter), fraction) 
                          for diameter, fraction in sorted(bin_fractions.items())]
            
            # Normalize to ensure sum equals 1.0
            total_fraction = sum(fraction for _, fraction in binned_data)
            if total_fraction > 0:
                binned_data = [(diameter, fraction / total_fraction) 
                              for diameter, fraction in binned_data]
            
            return binned_data
            
        except Exception as e:
            self.logger.error(f"Failed to bin PSD data for genmic: {e}")
            return self._generate_default_psd()

    def _generate_default_psd(self) -> List[Tuple[float, float]]:
        """Generate a default PSD for cement (typical Portland cement)."""
        # Typical cement PSD with log-normal-like distribution (already binned for genmic)
        diameters = [1, 2, 4, 8, 16, 32, 45, 63]
        volume_fractions = [0.05, 0.15, 0.25, 0.25, 0.15, 0.08, 0.04, 0.03]
        
        # Ensure normalization
        total = sum(volume_fractions)
        if total > 0:
            volume_fractions = [f / total for f in volume_fractions]
        
        return list(zip(diameters, volume_fractions))

    def _calculate_total_phases(self, mix_design: MixDesign) -> int:
        """Calculate total number of phases to add to genmic.c, excluding zero-fraction phases."""
        num_phases = 0
        
        for component in mix_design.components:
            if component.material_type == MaterialType.CEMENT:
                # Cement phases: Clinker(1) + gypsum phases only if non-zero
                # Clinker is always included (contains C3S, C2S, C3A, C4AF, K2SO4, Na2SO4)
                num_phases += 1  # Clinker phase
                
                # Check gypsum fractions from database
                try:
                    from app.database.service import DatabaseService
                    db_service = DatabaseService()
                    with db_service.get_session() as session:
                        from app.models.cement import Cement
                        cement = session.query(Cement).filter(Cement.name == component.material_name).first()
                        if cement:
                            # Only count gypsum phases with non-zero volume fractions
                            if (cement.dihyd_volume_fraction or 0.0) > 0.0:
                                num_phases += 1  # Dihydrate(7)
                            if (cement.hemihyd_volume_fraction or 0.0) > 0.0:
                                num_phases += 1  # Hemihydrate(8)
                            if (cement.anhyd_volume_fraction or 0.0) > 0.0:
                                num_phases += 1  # Anhydrite(9)
                        else:
                            # Fallback: assume all 3 gypsum phases if cement not found
                            num_phases += 3
                except Exception as e:
                    self.logger.warning(f"Error checking cement gypsum fractions: {e}")
                    # Fallback: assume all 3 gypsum phases on database error
                    num_phases += 3
                    
            elif component.material_type == MaterialType.FLY_ASH:
                # Fly ash has 1 phase: FLYASH(18) - only if non-zero mass fraction
                if component.mass_fraction > 0.0:
                    num_phases += 1
            elif component.material_type == MaterialType.SLAG:
                # Slag has 1 phase: SLAG(12) - only if non-zero mass fraction
                if component.mass_fraction > 0.0:
                    num_phases += 1
            elif component.material_type == MaterialType.SILICA_FUME:
                # Silica fume has 1 phase: SILICA_FUME(10) - only if non-zero mass fraction
                if component.mass_fraction > 0.0:
                    num_phases += 1
            elif component.material_type == MaterialType.FILLER:
                # Inert filler has 1 phase: INERT(11) - only if non-zero mass fraction
                if component.mass_fraction > 0.0:
                    num_phases += 1
            elif component.material_type == MaterialType.LIMESTONE:
                # Limestone has 1 phase: CaCO3(33) - only if non-zero mass fraction
                if component.mass_fraction > 0.0:
                    num_phases += 1
        
        return num_phases

    def _calculate_binder_volume_fractions(self, mix_design: MixDesign, params: Dict[str, Any]) -> tuple[float, float]:
        """Calculate binder solid and water volume fractions on PASTE-ONLY basis for genmic simulation.
        
        CRITICAL: genmic simulates only paste (powders + water), NOT the full concrete.
        Air content and aggregate volumes are irrelevant to genmic input calculations.
        """
        try:
            # Get powder components only (no aggregates)
            powder_types = {MaterialType.CEMENT, MaterialType.FLY_ASH, MaterialType.SLAG, MaterialType.FILLER, MaterialType.SILICA_FUME, MaterialType.LIMESTONE}
            
            # Calculate total powder absolute volume (mass/sg)
            total_powder_absolute_volume = 0.0
            total_powder_mass_kg = 0.0

            # Sum up powder masses from UI (in kg)
            for row in self.component_rows:
                material_selector = row.get('material_selector')
                if not material_selector:
                    continue

                mass_kg = row['mass_spin'].get_value()
                if mass_kg > 0:
                    name = material_selector.get_selected_material_name()
                    if name:
                        # Get SG from the material selector's SG label
                        sg = 3.15  # Default
                        try:
                            sg_text = material_selector.sg_label.get_text()
                            if sg_text and sg_text.startswith("SG: ") and sg_text != "SG: --":
                                sg = float(sg_text.replace("SG: ", ""))
                        except (ValueError, TypeError):
                            pass
                        absolute_volume = mass_kg / sg if sg > 0 else 0.0

                        total_powder_absolute_volume += absolute_volume
                        total_powder_mass_kg += mass_kg
            
            # Calculate water mass from W/B ratio and powder mass
            wb_ratio = params['water_binder_ratio']
            water_mass_kg = wb_ratio * total_powder_mass_kg
            water_absolute_volume = water_mass_kg / 1.0  # Water SG = 1.0
            
            # Calculate total PASTE volume (powder + water absolute volumes only)
            total_paste_absolute_volume = total_powder_absolute_volume + water_absolute_volume
            
            if total_paste_absolute_volume <= 0:
                self.logger.error("Total paste volume is zero or negative")
                return 0.7, 0.3
            
            # Calculate volume fractions on PASTE basis (powder + water = 1.0)
            binder_solid_vfrac = total_powder_absolute_volume / total_paste_absolute_volume
            water_vfrac = water_absolute_volume / total_paste_absolute_volume
            
            # Verify they sum to 1.0 (they must for paste-only calculation)
            total = binder_solid_vfrac + water_vfrac
            if abs(total - 1.0) > 0.001:
                self.logger.warning(f"PASTE volume fractions don't sum to 1.0: {total:.6f} - this is an error!")
            
            self.logger.info(f"=== PASTE-ONLY GENMIC CALCULATION ===")
            self.logger.info(f"W/B ratio: {wb_ratio:.3f}")
            self.logger.info(f"Total powder mass: {total_powder_mass_kg:.3f} kg")
            self.logger.info(f"Water mass: {water_mass_kg:.3f} kg")
            self.logger.info(f"Total paste mass: {total_powder_mass_kg + water_mass_kg:.3f} kg")
            self.logger.info(f"Powder absolute volume: {total_powder_absolute_volume:.6f}")
            self.logger.info(f"Water absolute volume: {water_absolute_volume:.6f}")
            self.logger.info(f"Total paste absolute volume: {total_paste_absolute_volume:.6f}")
            self.logger.info(f"Binder solid volume fraction (paste basis): {binder_solid_vfrac:.6f}")
            self.logger.info(f"Water volume fraction (paste basis): {water_vfrac:.6f}")
            self.logger.info(f"=== END PASTE-ONLY CALCULATION ===")
            
            return binder_solid_vfrac, water_vfrac
            
        except Exception as e:
            self.logger.error(f"Failed to calculate binder volume fractions: {e}")
            import traceback
            self.logger.error(f"Traceback: {traceback.format_exc()}")
            # Return default values
            return 0.7, 0.3

    def _calculate_cement_phase_fractions(self, cement_name: str, component, mix_design: MixDesign) -> Dict[str, float]:
        """Calculate volume fractions for cement constituent phases on binder solid basis."""
        try:
            with self.service_container.database_service.get_read_only_session() as session:
                from app.models.cement import Cement
                cement = session.query(Cement).filter_by(name=cement_name).first()
                
                if not cement:
                    raise ValueError(f"Cement {cement_name} not found in database")
                
                # Get mass fractions from database
                c3s_mf = cement.c3s_mass_fraction or 0.0
                c2s_mf = cement.c2s_mass_fraction or 0.0
                c3a_mf = cement.c3a_mass_fraction or 0.0
                c4af_mf = cement.c4af_mass_fraction or 0.0
                k2so4_mf = cement.k2so4_mass_fraction or 0.0
                na2so4_mf = cement.na2so4_mass_fraction or 0.0
                
                dihyd_mf = cement.dihyd or 0.0
                hemihyd_mf = cement.hemihyd or 0.0
                anhyd_mf = cement.anhyd or 0.0
                
                # Individual clinker phase specific gravities
                c3s_sg = 3.15     # C3S
                c2s_sg = 3.28     # C2S  
                c3a_sg = 3.03     # C3A
                c4af_sg = 3.73    # C4AF
                k2so4_sg = 2.66   # K2SO4
                na2so4_sg = 2.68  # Na2SO4
                
                # Gypsum phase specific gravities
                dihydrate_sg = 2.32  # CaSO4·2H2O
                hemihydrate_sg = 2.74  # CaSO4·0.5H2O
                anhydrite_sg = 2.61  # CaSO4
                
                # Convert individual clinker phases from mass to volume fractions
                c3s_vf_raw = c3s_mf / c3s_sg if c3s_sg > 0 else 0.0
                c2s_vf_raw = c2s_mf / c2s_sg if c2s_sg > 0 else 0.0
                c3a_vf_raw = c3a_mf / c3a_sg if c3a_sg > 0 else 0.0
                c4af_vf_raw = c4af_mf / c4af_sg if c4af_sg > 0 else 0.0
                k2so4_vf_raw = k2so4_mf / k2so4_sg if k2so4_sg > 0 else 0.0
                na2so4_vf_raw = na2so4_mf / na2so4_sg if na2so4_sg > 0 else 0.0
                
                # Sum all clinker volume fractions
                clinker_vf_raw = c3s_vf_raw + c2s_vf_raw + c3a_vf_raw + c4af_vf_raw + k2so4_vf_raw + na2so4_vf_raw
                dihydrate_vf_raw = dihyd_mf / dihydrate_sg if dihydrate_sg > 0 else 0.0
                hemihydrate_vf_raw = hemihyd_mf / hemihydrate_sg if hemihydrate_sg > 0 else 0.0
                anhydrite_vf_raw = anhyd_mf / anhydrite_sg if anhydrite_sg > 0 else 0.0
                
                # Normalize cement phase volume fractions to sum to 1.0
                total_cement_vf = clinker_vf_raw + dihydrate_vf_raw + hemihydrate_vf_raw + anhydrite_vf_raw
                
                if total_cement_vf > 0:
                    clinker_vf = clinker_vf_raw / total_cement_vf
                    dihydrate_vf = dihydrate_vf_raw / total_cement_vf
                    hemihydrate_vf = hemihydrate_vf_raw / total_cement_vf
                    anhydrite_vf = anhydrite_vf_raw / total_cement_vf
                else:
                    # Fallback if no cement phases found
                    clinker_vf = 1.0
                    dihydrate_vf = hemihydrate_vf = anhydrite_vf = 0.0
                
                return {
                    'clinker': clinker_vf,
                    'dihydrate': dihydrate_vf,
                    'hemihydrate': hemihydrate_vf,
                    'anhydrite': anhydrite_vf
                }
                
        except Exception as e:
            self.logger.error(f"Failed to calculate cement phase fractions: {e}")
            # Return default fractions
            return {
                'clinker': 0.8,
                'dihydrate': 0.1, 
                'hemihydrate': 0.05,
                'anhydrite': 0.05
            }

    def _calculate_component_binder_solid_fraction(self, component, mix_design: MixDesign) -> float:
        """Calculate component's volume fraction on BINDER SOLID basis (fraction of total powder volume).

        This is for genmic input where each powder component's volume fraction
        is relative to the total powder (binder solid) volume, NOT total concrete volume.
        """
        try:
            # Calculate total powder absolute volume from UI (paste-only basis)
            total_powder_absolute_volume = 0.0

            for row in self.component_rows:
                material_selector = row.get('material_selector')
                if not material_selector:
                    continue

                mass_kg = row['mass_spin'].get_value()
                if mass_kg > 0:
                    name = material_selector.get_selected_material_name()
                    if name:
                        # Get SG from the material selector's SG label
                        sg = 3.15  # Default
                        try:
                            sg_text = material_selector.sg_label.get_text()
                            if sg_text and sg_text.startswith("SG: ") and sg_text != "SG: --":
                                sg = float(sg_text.replace("SG: ", ""))
                        except (ValueError, TypeError):
                            pass
                        absolute_volume = mass_kg / sg if sg > 0 else 0.0
                        total_powder_absolute_volume += absolute_volume

            # Find this component's mass from UI
            component_mass_kg = 0.0
            for row in self.component_rows:
                material_selector = row.get('material_selector')
                if not material_selector:
                    continue

                name = material_selector.get_selected_material_name()
                mass_kg = row['mass_spin'].get_value()

                if name and name == component.material_name:
                    component_mass_kg = mass_kg
                    break

            # Calculate this component's absolute volume
            component_absolute_volume = component_mass_kg / component.specific_gravity if component.specific_gravity > 0 else 0.0

            # Calculate component's fraction of total binder solid volume
            if total_powder_absolute_volume > 0:
                component_fraction = component_absolute_volume / total_powder_absolute_volume
            else:
                component_fraction = 0.0

            self.logger.debug(f"Component {component.material_name}: mass={component_mass_kg:.3f}kg, "
                            f"abs_vol={component_absolute_volume:.6f}, fraction={component_fraction:.6f}")

            return component_fraction

        except Exception as e:
            self.logger.error(f"Failed to calculate component binder solid fraction: {e}")
            return 0.1  # Default fallback
    
    def _calculate_aggregate_volume_fraction(self, aggregate_type: str) -> float:
        """Convert aggregate mass to volume fraction for genmic.c input."""
        try:
            if aggregate_type == 'fine':
                mass = self.fine_agg_mass_spin.get_value()
                agg_name = self.fine_agg_combo.get_active_id()
            elif aggregate_type == 'coarse':
                mass = self.coarse_agg_mass_spin.get_value()
                agg_name = self.coarse_agg_combo.get_active_id()
            else:
                return 0.0
            
            if mass <= 0 or not agg_name:
                return 0.0
            
            # Get aggregate specific gravity
            try:
                sg = self.mix_service._get_material_specific_gravity(agg_name, MaterialType.AGGREGATE)
            except:
                sg = 2.65  # Default aggregate specific gravity
            
            # Calculate volume from mass and specific gravity
            aggregate_volume = mass / sg
            
            # Calculate total mix volume for normalization
            # Get all component masses
            total_powder_mass = 0.0
            for row in self.component_rows:
                mass_kg = row['mass_spin'].get_value()
                if mass_kg > 0:
                    total_powder_mass += mass_kg
            
            water_mass = self.water_content_spin.get_value()
            fine_mass = self.fine_agg_mass_spin.get_value()
            coarse_mass = self.coarse_agg_mass_spin.get_value()
            
            # Calculate total volume (using correct air volume fraction handling)
            powder_volume = total_powder_mass / 3.15  # Typical cement SG
            water_volume = water_mass / 1.0  # Water SG = 1.0
            fine_volume = fine_mass / 2.65  # Typical aggregate SG
            coarse_volume = coarse_mass / 2.65  # Typical aggregate SG
            air_vol_fraction = self.micro_air_content_spin.get_value()  # Already a volume fraction
            
            # Calculate solid volume, then total volume accounting for air
            total_solid_volume = powder_volume + water_volume + fine_volume + coarse_volume
            if air_vol_fraction < 1.0:
                total_volume = total_solid_volume / (1.0 - air_vol_fraction)
            else:
                total_volume = total_solid_volume
            
            # Return volume fraction (fraction of total mix volume)
            if total_volume > 0:
                return aggregate_volume / total_volume
            else:
                return 0.0
                
        except Exception as e:
            self.logger.error(f"Error calculating {aggregate_type} aggregate volume fraction: {e}")
            return 0.0

    def _create_mix_folder_and_correlation_files(self, mix_design: MixDesign) -> None:
        """Create mix folder and generate correlation files for cement materials."""
        try:
            # Create safe folder name
            mix_name_safe = self._safe_mix_name(mix_design.name)
            
            # Create Operations directory structure
            # Use configured operations path from config manager
            operations_dir = str(self.service_container.config_manager.directories.operations_path)
            mix_folder_path = os.path.join(operations_dir, mix_name_safe)

            # Create Operations directory if it doesn't exist
            os.makedirs(operations_dir, exist_ok=True)
            self.logger.info(f"Ensured Operations directory exists: {operations_dir}")
            
            # Create mix folder if it doesn't exist
            os.makedirs(mix_folder_path, exist_ok=True)
            self.logger.info(f"Created mix folder: {mix_folder_path}")
            
            # Generate correlation files for each cement component
            cement_components = [comp for comp in mix_design.components 
                               if comp.material_type == MaterialType.CEMENT]
            
            if cement_components:
                # For now, use the first cement (TODO: handle multiple cements)
                cement_component = cement_components[0]
                self._generate_correlation_files(cement_component.material_name, mix_folder_path, mix_name_safe)
                
        except Exception as e:
            self.logger.error(f"Failed to create mix folder and correlation files: {e}")
            raise

    def _generate_correlation_files(self, cement_name: str, mix_folder_path: str, mix_name_safe: str) -> None:
        """Generate correlation files from cement database data."""
        try:
            with self.service_container.database_service.get_read_only_session() as session:
                from app.models.cement import Cement
                cement = session.query(Cement).filter_by(name=cement_name).first()
                
                if not cement:
                    raise ValueError(f"Cement {cement_name} not found in database")
                
                # Define correlation file mappings
                correlation_files = {
                    'sil': cement.sil,
                    'c3s': cement.c3s,
                    'alu': cement.alu,
                    'k2o': cement.k2o,
                    'n2o': cement.n2o
                }
                
                # Add c3a or c4f file depending on availability
                if cement.c4f:
                    correlation_files['c4f'] = cement.c4f
                elif cement.c3a:
                    correlation_files['c3a'] = cement.c3a
                
                # Write correlation files
                for extension, binary_data in correlation_files.items():
                    if binary_data:
                        file_path = os.path.join(mix_folder_path, f"{mix_name_safe}.{extension}")
                        with open(file_path, 'wb') as f:
                            f.write(binary_data)
                        self.logger.info(f"Generated correlation file: {file_path}")
                    else:
                        self.logger.warning(f"No data for {extension} correlation file in cement {cement_name}")
                
                self.main_window.update_status(f"Generated correlation files for cement {cement_name}", "success", 3)
                
        except Exception as e:
            self.logger.error(f"Failed to generate correlation files: {e}")
            raise

    def _generate_genmic_input_file(self, mix_design: MixDesign, params: Dict[str, Any]) -> str:
        """Generate input file content for genmic.c program."""
        lines = []
        
        # Random seed (negative integer)
        lines.append(f"{params['random_seed']}")
        
        # Menu choice 2: SPECSIZE (set system size)
        lines.append("2")
        
        # System dimensions
        lines.append(f"{params['system_size_x']}")  # X size
        lines.append(f"{params['system_size_y']}")  # Y size  
        lines.append(f"{params['system_size_z']}")  # Z size
        
        # Resolution (micrometers per voxel)
        lines.append(f"{params['resolution']}")
        
        # Check if aggregates are present - if so, add ADDAGG menu choice first
        has_aggregates = (params.get('fine_aggregate_volume_fraction', 0) > 0 or 
                         params.get('coarse_aggregate_volume_fraction', 0) > 0)
        
        if has_aggregates:
            # Menu choice 6: ADDAGG (add aggregate to microstructure)
            lines.append("6")
            # ADDAGG doesn't require any additional input - it just adds a slab
        
        # Menu choice 3: ADDPART (add particles)
        lines.append("3")
        
        # Shape selection (0=SPHERES, 1=REALSHAPE, 2=MIXED)
        shape_set = params['cement_shape_set']
        if shape_set == "sphere":
            lines.append("0")  # SPHERES - no additional inputs needed
        else:
            lines.append("1")  # REALSHAPE
            # Use absolute path to particle_shape_set directory from config
            particle_shape_set_path = str(self.service_container.config_manager.directories.particle_shape_set_path)
            # Ensure path ends with separator for genmic
            if not particle_shape_set_path.endswith(os.sep):
                particle_shape_set_path += os.sep
            lines.append(particle_shape_set_path)
            # Shape set name (no final separator)
            lines.append(shape_set)
        
        # Calculate binder solid and water volume fractions
        binder_solid_vfrac, water_vfrac = self._calculate_binder_volume_fractions(mix_design, params)
        
        # Binder SOLID volume fraction (on total paste basis)
        lines.append(f"{binder_solid_vfrac:.6f}")
        
        # Binder WATER volume fraction (on total paste basis)  
        lines.append(f"{water_vfrac:.6f}")
        
        # Calculate total number of phases to add
        num_phases = self._calculate_total_phases(mix_design)
        lines.append(f"{num_phases}")
        
        # Add phase data for each component
        # TODO: This section will be completely rewritten to handle cement phases properly
        # For now, keeping simplified structure to implement num_phases fix
        powder_types = {MaterialType.CEMENT, MaterialType.FLY_ASH, MaterialType.SLAG, MaterialType.FILLER, MaterialType.SILICA_FUME, MaterialType.LIMESTONE}
        
        for component in mix_design.components:
            if component.material_type in powder_types and component.mass_fraction > 0.0:
                if component.material_type == MaterialType.CEMENT:
                    # Break cement into 4 phases: Clinker, Dihydrate, Hemihydrate, Anhydrite
                    cement_phases = self._calculate_cement_phase_fractions(component.material_name, component, mix_design)
                    psd_data = self._get_material_psd_data(component.material_name, component.material_type)
                    
                    # Get cement's fraction of total binder solid volume (paste-only basis)
                    cement_binder_solid_fraction = self._calculate_component_binder_solid_fraction(component, mix_design)
                    
                    # Phase ID 1: Clinker (scaled by cement's fraction of binder solid)
                    lines.append("1")
                    clinker_fraction = cement_phases['clinker'] * cement_binder_solid_fraction
                    lines.append(f"{clinker_fraction:.6f}")
                    lines.append(f"{len(psd_data)}")
                    for diameter, volume_fraction in psd_data:
                        lines.append(f"{int(round(diameter))}")
                        lines.append(f"{volume_fraction:.6f}")
                    
                    # Phase ID 7: Dihydrate (only if non-zero fraction)
                    if cement_phases['dihydrate'] > 0.0:
                        lines.append("7")
                        dihydrate_fraction = cement_phases['dihydrate'] * cement_binder_solid_fraction
                        lines.append(f"{dihydrate_fraction:.6f}")
                        lines.append(f"{len(psd_data)}")
                        for diameter, volume_fraction in psd_data:
                            lines.append(f"{int(round(diameter))}")
                            lines.append(f"{volume_fraction:.6f}")
                    
                    # Phase ID 8: Hemihydrate (only if non-zero fraction)
                    if cement_phases['hemihydrate'] > 0.0:
                        lines.append("8")
                        hemihydrate_fraction = cement_phases['hemihydrate'] * cement_binder_solid_fraction
                        lines.append(f"{hemihydrate_fraction:.6f}")
                        lines.append(f"{len(psd_data)}")
                        for diameter, volume_fraction in psd_data:
                            lines.append(f"{int(round(diameter))}")
                            lines.append(f"{volume_fraction:.6f}")
                    
                    # Phase ID 9: Anhydrite (only if non-zero fraction)
                    if cement_phases['anhydrite'] > 0.0:
                        lines.append("9")
                        anhydrite_fraction = cement_phases['anhydrite'] * cement_binder_solid_fraction
                        lines.append(f"{anhydrite_fraction:.6f}")
                        lines.append(f"{len(psd_data)}")
                        for diameter, volume_fraction in psd_data:
                            lines.append(f"{int(round(diameter))}")
                            lines.append(f"{volume_fraction:.6f}")
                        
                else:
                    # Non-cement materials: fly ash, slag, inert filler
                    phase_id = self._get_phase_id_for_material(component.material_type, component.material_name)
                    lines.append(f"{phase_id}")
                    
                    # Calculate volume fraction on binder solid basis
                    binder_solid_vfrac = self._calculate_component_binder_solid_fraction(component, mix_design)
                    lines.append(f"{binder_solid_vfrac:.6f}")
                    
                    # Add PSD data for this component
                    psd_data = self._get_material_psd_data(component.material_name, component.material_type)
                    lines.append(f"{len(psd_data)}")
                    
                    # Add each size class (diameter and volume fraction)
                    for diameter, volume_fraction in psd_data:
                        lines.append(f"{int(round(diameter))}")
                        lines.append(f"{volume_fraction:.6f}")
        
        # Dispersion factor (separation distance in pixels) for spheres (0-2)
        # 0 = totally random placement, 1-2 = increasing separation
        dispersion_factor = params.get('dispersion_factor', 0)  # Default to random placement
        lines.append(f"{dispersion_factor}")
        
        # Probability for gypsum particles (0.0-1.0) on random particle basis
        # Always 0.0 since we explicitly add gypsum phases (dihydrate, hemihydrate, anhydrite) separately
        gypsum_probability = 0.0  # Obsolete mechanism - gypsum already added as separate phases
        lines.append(f"{gypsum_probability:.6f}")
        
        # Percentage of calcium sulfate that is hemihydrate (0.0 since we add it explicitly)
        hemihydrate_percentage = 0.0
        lines.append(f"{hemihydrate_percentage:.6f}")
        
        # Percentage of calcium sulfate that is anhydrite (0.0 since we add it explicitly)
        anhydrite_percentage = 0.0
        lines.append(f"{anhydrite_percentage:.6f}")
        
        # CRITICAL: genmic simulates PASTE ONLY (powders + water)
        # Air content and aggregate volumes are NOT part of genmic simulation
        # The ADDAGG menu choice (6) only adds a thin slab if aggregates are present
        # but does NOT include aggregate volume in the paste microstructure calculations
        
        # Flocculation settings if enabled
        if params['flocculation_enabled']:
            # Menu choice for flocculation (would need to check genmic.c for exact option)
            lines.append("4")  # Assuming menu option 4 for flocculation
            lines.append(f"{params['flocculation_degree']:.3f}")
        
        # Check if cement phases were added - if so, need special processing workflow
        has_cement = any(comp.material_type == MaterialType.CEMENT 
                        for comp in mix_design.components)
        
        if has_cement:
            # Menu choice 9: DISTRIB (distribute clinker phases)
            lines.append("9")
            
            # Path/root name for cement correlation files (relative path since genmic runs from mix folder)
            mix_name_safe = self._safe_mix_name(mix_design.name)
            # Use relative path since genmic will be executed from within the mix folder
            correlation_path = mix_name_safe  # Just the base name, files will be in same directory
            lines.append(correlation_path)
            
            # Add volume and surface fractions for cement clinker phases (C3S through NA2SO4)
            # distrib3d() expects volume fraction then surface fraction for each of 6 phases
            cement_component = next((comp for comp in mix_design.components 
                                   if comp.material_type == MaterialType.CEMENT), None)
            if cement_component:
                # Get cement material data from database
                from app.database.service import DatabaseService
                db_service = DatabaseService()
                try:
                    with db_service.get_session() as session:
                        from app.models.cement import Cement
                        cement = session.query(Cement).filter(Cement.name == cement_component.material_name).first()
                        if cement:
                            # Phase order expected by genmic.c: C3S, C2S, C3A, C4AF, K2SO4, NA2SO4
                            phase_fractions = [
                                (cement.c3s_volume_fraction or 0.0, cement.c3s_surface_fraction or 0.0),
                                (cement.c2s_volume_fraction or 0.0, cement.c2s_surface_fraction or 0.0),
                                (cement.c3a_volume_fraction or 0.0, cement.c3a_surface_fraction or 0.0),
                                (cement.c4af_volume_fraction or 0.0, cement.c4af_surface_fraction or 0.0),
                                (cement.k2so4_volume_fraction or 0.0, cement.k2so4_surface_fraction or 0.0),
                                (cement.na2so4_volume_fraction or 0.0, cement.na2so4_surface_fraction or 0.0)
                            ]
                            
                            # Add volume fraction then surface fraction for each phase
                            for vol_frac, surf_frac in phase_fractions:
                                lines.append(f"{vol_frac:.6f}")
                                lines.append(f"{surf_frac:.6f}")
                        else:
                            # Fallback values if cement not found
                            for _ in range(12):
                                lines.append("0.000000")
                except Exception as e:
                    # Fallback values on database error
                    for _ in range(12):
                        lines.append("0.000000")
            else:
                # Fallback values if no cement component found
                for _ in range(12):
                    lines.append("0.000000")
            
            # Menu choice 11: ONEPIX (add one-pixel particles)
            lines.append("11")
            
            # Menu choice 5: MEASURE (measure global phase fractions)
            lines.append("5")
        
        # Menu choice 10: OUTPUTMIC (output microstructure file)
        lines.append("10")
        
        # Output filename for microstructure (relative path since genmic runs from mix folder)
        mix_name_safe = self._safe_mix_name(mix_design.name)
        # Use relative paths since genmic will be executed from within the mix folder
        output_filename = f"{mix_name_safe}.img"  # Just the filename, will be in current directory
        lines.append(output_filename)
        
        # Output filename for particle IDs (relative path since genmic runs from mix folder)
        particle_filename = f"{mix_name_safe}.pimg"  # Just the filename, will be in current directory
        lines.append(particle_filename)
        
        # Menu choice 1: Exit
        lines.append("1")
        
        return "\n".join(lines) + "\n"
    
    def _get_phase_id_for_material(self, material_type: MaterialType, material_name: str) -> int:
        """Get phase ID for material based on vcctl.h definitions."""
        # Based on vcctl.h phase definitions
        if material_type == MaterialType.CEMENT:
            # Default to C3S for cement, but could be more sophisticated
            # based on cement composition analysis
            return 1  # C3S
        elif material_type == MaterialType.FLY_ASH:
            return 18  # FLYASH
        elif material_type == MaterialType.SLAG:
            return 12  # SLAG
        elif material_type == MaterialType.SILICA_FUME:
            return 10  # SILICA_FUME
        elif material_type == MaterialType.FILLER:
            return 11  # INERT
        elif material_type == MaterialType.LIMESTONE:
            return 33  # CaCO3/LIMESTONE
        else:
            return 1  # Default to C3S
    
    def _execute_genmic_program(self, input_file_path: Path, mix_name: str, saved_mix_design_id: Optional[int] = None) -> None:
        """Execute genmic program with the generated input file."""
        try:
            mix_name_safe = self._safe_mix_name(mix_name)
            operations_dir = str(self.service_container.config_manager.directories.operations_path)
            mix_folder_path = os.path.join(operations_dir, mix_name_safe)

            # Create cement PSD file for future elastic calculations
            try:
                self._create_cement_psd_file(mix_folder_path)
                self.logger.info(f"Created cement PSD file for elastic calculations")
            except Exception as e:
                self.logger.error(f"Failed to create cement PSD file: {e}")
                import traceback
                self.logger.error(f"Cement PSD creation traceback: {traceback.format_exc()}")
                # Continue with microstructure generation even if cement PSD creation fails

            self.main_window.update_status(f"Input file created, starting 3D microstructure generation...", "info", 3)

            # Execute genmic program immediately
            self.logger.info(f"Starting genmic execution...")
            try:
                self.logger.debug(f"DEBUG: About to call _execute_genmic with saved_mix_design_id={saved_mix_design_id}")
                self._execute_genmic(str(input_file_path), mix_folder_path, saved_mix_design_id)
            except Exception as e:
                self.logger.error(f"Error in genmic execution: {e}")
                import traceback
                self.logger.error(f"Full traceback: {traceback.format_exc()}")
                self.main_window.update_status(f"Error executing genmic: {e}", "error", 5)

        except Exception as e:
            self.logger.error(f"Failed to execute genmic: {e}")
            self.main_window.update_status(f"Error executing genmic: {e}", "error", 5)

    def _save_input_file(self, content: str, mix_name: str, saved_mix_design_id: Optional[int] = None) -> None:
        """Save input file content to disk automatically and execute genmic program."""
        try:
            # Create safe filename - Phase 2: Use clean naming without genmic_input_ prefix
            mix_name_safe = self._safe_mix_name(mix_name)
            default_filename = f"{mix_name_safe}_input.txt"
            
            # Automatically save to mix folder in Operations directory
            # Use configured operations path from config manager
            operations_dir = str(self.service_container.config_manager.directories.operations_path)
            mix_folder_path = os.path.join(operations_dir, mix_name_safe)
            if not os.path.exists(mix_folder_path):
                # Mix folder should already exist from correlation file generation,
                # but create it just in case
                os.makedirs(mix_folder_path, exist_ok=True)
                self.logger.info(f"Created mix folder: {mix_folder_path}")
            
            # Full path to input file
            filename = os.path.join(mix_folder_path, default_filename)
            
            self.logger.info(f"Automatically saving input file to: {filename}")
            
            # Write file
            try:
                with open(filename, 'w') as f:
                    f.write(content)
                self.logger.info(f"Successfully wrote input file: {filename}")
            except Exception as e:
                self.logger.error(f"Failed to write input file: {e}")
                self.main_window.update_status(f"Error writing input file: {e}", "error", 5)
                return
            
            self.logger.info(f"Saved microstructure input file: {filename}")

            # Create cement PSD file for future elastic calculations
            try:
                self._create_cement_psd_file(mix_folder_path)
                self.logger.info(f"Created cement PSD file for elastic calculations")
            except Exception as e:
                self.logger.error(f"Failed to create cement PSD file: {e}")
                import traceback
                self.logger.error(f"Cement PSD creation traceback: {traceback.format_exc()}")
                # Continue with microstructure generation even if cement PSD creation fails

            self.main_window.update_status(f"Input file created, starting 3D microstructure generation...", "info", 3)

            # Execute genmic program immediately
            self.logger.info(f"Starting genmic execution...")
            try:
                self.logger.debug(f"DEBUG: About to call _execute_genmic with saved_mix_design_id={saved_mix_design_id}")
                self._execute_genmic(filename, mix_folder_path, saved_mix_design_id)
            except Exception as e:
                self.logger.error(f"Error in genmic execution: {e}")
                import traceback
                self.logger.error(f"Full traceback: {traceback.format_exc()}")
                self.main_window.update_status(f"Error executing genmic: {e}", "error", 5)
            
        except Exception as e:
            self.logger.error(f"Failed to save input file: {e}")
            self.main_window.update_status(f"Error saving file: {e}", "error", 5)
    
    def _create_cement_psd_file(self, mix_folder_path: str) -> None:
        """Create cement PSD file for elastic calculations in the required CSV format.

        Consumed by the Effective Moduli panel (Concelas `cement_psd_path`) and
        by the ITZ analysis viewer, which takes the ITZ width as the median
        cement particle diameter.

        Until 2026-09-23 this called `self.mix_service.get_current_mix()`, a
        VCCTL-template method that was never implemented in THAMES, so the file
        was never written and every generation logged an AttributeError. The
        PSD now comes from the same source micgen input uses: the selected
        material's PSD record via PSDDataService.
        """
        try:
            psd_data = self._get_clinker_psd_from_ui()
            if not psd_data:
                self.logger.warning(
                    "No clinker-bearing material with PSD data found in the mix; "
                    "using default cement PSD for cement_psd.csv"
                )
                psd_data = self._generate_default_cement_psd()

            # Write PSD file in required CSV format
            psd_file_path = os.path.join(mix_folder_path, "cement_psd.csv")
            with open(psd_file_path, 'w') as f:
                # Write CSV header as required
                f.write("Diameter_micrometers,Volume_Fraction\n")

                # Write data in comma-delimited format
                for diameter_um, volume_fraction in psd_data:
                    f.write(f"{diameter_um:.3f},{volume_fraction:.6f}\n")

            self.logger.info(f"Created cement PSD file: {psd_file_path}")

        except Exception as e:
            self.logger.error(f"Error creating cement PSD file: {e}")
            raise

    def _generate_default_cement_psd(self) -> List[Tuple[float, float]]:
        """Generate a default cement PSD with typical Portland cement distribution."""
        # Typical Portland cement PSD (diameter in micrometers, volume fraction)
        # Based on typical cement fineness with Blaine ~350 m²/kg
        return [
            (1.0, 0.05),    # Very fine particles
            (2.0, 0.08),
            (4.0, 0.12),
            (8.0, 0.15),
            (16.0, 0.20),
            (32.0, 0.18),
            (45.0, 0.12),
            (63.0, 0.08),
            (90.0, 0.02)    # Coarser particles
        ]

    def _get_clinker_psd_from_ui(self) -> List[Tuple[float, float]]:
        """Get (diameter_um, volume_fraction) points for the mix's cement.

        Picks the first component row carrying mass whose material is clinker
        or contains clinker, and reads that material's PSD record through the
        same path MicgenInputService uses, so cement_psd.csv agrees with the
        PSD written into the micgen input file.

        @return list of (diameter_um, volume_fraction); empty when unavailable
        """
        try:
            resolution = self.resolution_spin.get_value()

            for row in self.component_rows:
                if row['mass_spin'].get_value() <= 0:
                    continue
                material_id = row.get('material_id')
                if not material_id:
                    continue

                material = self.material_service.get_by_id(material_id)
                if not material or not getattr(material, 'psd_data_id', None):
                    continue
                if not (material.is_clinker or material.has_clinker
                        or any(p.gem_phase_name in CLINKER_PHASES and p.mass_fraction > 0
                               for p in material.phases)):
                    # Limestone, fly ash and so on: not the cement
                    continue

                psd = self.psd_service.get_by_id(material.psd_data_id)
                if not psd:
                    continue

                psd_dict = self.micgen_input_service._psd_to_dict(psd, resolution)
                size_classes = psd_dict.get('size_classes_um') or []
                if size_classes:
                    self.logger.info(
                        f"Cement PSD for cement_psd.csv taken from '{material.name}' "
                        f"({len(size_classes)} size classes)"
                    )
                    return [(float(d), float(f)) for d, f in size_classes]

            return []
        except Exception as e:
            self.logger.warning(f"Could not read clinker PSD from UI selection: {e}")
            return []

    def _extract_cement_psd_from_component(self, cement_component) -> List[Tuple[float, float]]:
        """Extract PSD data from cement component in the required format."""
        try:
            # Check if component has PSD data
            if hasattr(cement_component, 'psd_mode') and cement_component.psd_mode:
                if cement_component.psd_mode == 'custom' and cement_component.psd_custom_points:
                    # Parse custom PSD points and convert to micrometers
                    import json
                    custom_points = json.loads(cement_component.psd_custom_points)

                    # Convert from whatever units to micrometers and normalize to volume fractions
                    psd_data = []
                    total_volume = sum(point[1] for point in custom_points)

                    for diameter, volume_pct in custom_points:
                        # Assume diameter is already in micrometers
                        # Convert percentage to fraction
                        volume_fraction = volume_pct / 100.0 if total_volume > 10 else volume_pct
                        psd_data.append((float(diameter), float(volume_fraction)))

                    return psd_data

                elif cement_component.psd_mode == 'rosin_rammler':
                    # Convert Rosin-Rammler to discrete points
                    return self._convert_rosin_rammler_to_psd_data(
                        cement_component.psd_d50,
                        cement_component.psd_n,
                        cement_component.psd_dmax
                    )

                elif cement_component.psd_mode == 'log_normal':
                    # Convert log-normal to discrete points
                    return self._convert_log_normal_to_psd_data(
                        cement_component.psd_d50,
                        cement_component.psd_n
                    )

            # Fallback to default if no valid PSD data
            self.logger.warning("No valid PSD data in cement component, using default")
            return self._generate_default_cement_psd()

        except Exception as e:
            self.logger.error(f"Error extracting cement PSD: {e}")
            return self._generate_default_cement_psd()

    def _convert_rosin_rammler_to_psd_data(self, d50: float, n: float, dmax: float) -> List[Tuple[float, float]]:
        """Convert Rosin-Rammler parameters to discrete PSD data."""
        import math

        # Generate diameter bins
        diameters = [1, 2, 4, 8, 16, 32, 45, 63, 90, min(dmax, 125)]
        psd_data = []

        prev_cum_frac = 0.0
        for i, d in enumerate(diameters):
            # Rosin-Rammler cumulative distribution
            cum_frac = 1.0 - math.exp(-((d/d50)**n))

            # Volume fraction in this bin
            bin_frac = cum_frac - prev_cum_frac
            psd_data.append((float(d), float(bin_frac)))

            prev_cum_frac = cum_frac

        return psd_data

    def _convert_log_normal_to_psd_data(self, d50: float, sigma: float) -> List[Tuple[float, float]]:
        """Convert log-normal parameters to discrete PSD data."""
        import math

        # Generate diameter bins
        diameters = [1, 2, 4, 8, 16, 32, 45, 63, 90, 125]
        psd_data = []

        # Log-normal parameters
        mu = math.log(d50)

        prev_cum_frac = 0.0
        for d in diameters:
            # Log-normal cumulative distribution (simplified)
            x = (math.log(d) - mu) / sigma
            # Approximate error function for cumulative normal distribution
            cum_frac = 0.5 * (1.0 + math.tanh(x / math.sqrt(2)))

            # Volume fraction in this bin
            bin_frac = cum_frac - prev_cum_frac
            psd_data.append((float(d), float(bin_frac)))

            prev_cum_frac = cum_frac

        return psd_data

    def _execute_genmic(self, input_file: str, output_dir: str, saved_mix_design_id: Optional[int] = None) -> None:
        """Execute genmic program with input file and redirect output to same directory."""
        
        # Store the saved_mix_design_id as an instance variable for use in callbacks
        self._current_saved_mix_design_id = saved_mix_design_id
        
        try:
            self.logger.info(f"_execute_genmic called with input_file={input_file}, output_dir={output_dir}")
            
            # Path to micgen executable (NOT genmic - they are different programs!)
            import sys

            # Detect if running in PyInstaller bundle
            if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
                # Running in PyInstaller bundle
                project_root = sys._MEIPASS
            else:
                # Running in development
                # From src/app/windows/panels/mix_design_panel.py, go up 5 levels to project root
                project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))))

            # Platform-specific executable name
            micgen_exe = 'micgen.exe' if sys.platform == 'win32' else 'micgen'

            # Primary location: top-level bin/
            micgen_path = os.path.join(project_root, 'bin', micgen_exe)

            # Fallback: backend/bin/
            if not os.path.exists(micgen_path):
                micgen_path = os.path.join(project_root, 'backend', 'bin', micgen_exe)

            self.logger.info(f"Project root: {project_root}")
            self.logger.info(f"Micgen path: {micgen_path}")
            self.logger.info(f"Micgen exists: {os.path.exists(micgen_path)}")

            if not os.path.exists(micgen_path):
                raise FileNotFoundError(f"micgen executable not found at: {micgen_path}")
            
            # Register operation with Operations panel
            operations_panel = getattr(self.main_window, 'operations_panel', None)
            operation_id = None
            
            self.logger.info(f"Operations panel found: {operations_panel is not None}")
            
            # Launch through Operations panel with real process control
            if operations_panel:
                try:
                    from app.windows.panels.operations_monitoring_panel import OperationType
                    
                    # Capture UI parameters for storage
                    ui_parameters = self._capture_ui_parameters()
                    
                    # Auto-generate operation name from mix name
                    mix_name = self.mix_name_entry.get_text().strip() or "UnnamedMix"
                    mix_name_safe = self._safe_mix_name(mix_name)
                    operation_name = mix_name_safe
                    
                    # Read input file content to pass as stdin
                    with open(input_file, 'r') as f:
                        input_content = f.read()
                    
                    # Launch real process operation with clean naming
                    # Include -j flag for JSON progress tracking and -w for working directory
                    operation_id = operations_panel.start_real_process_operation(
                        name=operation_name,
                        operation_type=OperationType.MICROSTRUCTURE_GENERATION,
                        command=[micgen_path, '-j', 'micgen_progress.json', '-w', '.'],
                        working_dir=output_dir,
                        input_data=input_content
                    )
                    
                    # Store UI parameters in the operation for reproducibility
                    if operation_id and ui_parameters:
                        self.logger.info(f"📊 Storing UI parameters for operation_id: {operation_id}")
                        self._store_ui_parameters_in_operation(str(operation_id), ui_parameters)
                    
                    if operation_id:
                        self.logger.info(f"Successfully launched genmic through Operations panel: {operation_id}")
                        
                        # Create MicrostructureOperation record with all input parameters
                        try:
                            self.logger.info(f"📊 Creating MicrostructureOperation record: operation_id={operation_id}, mix_design_id={self._current_saved_mix_design_id}")
                            self._create_microstructure_operation_record(str(operation_id), self._current_saved_mix_design_id)
                            self.logger.info("✅ Created MicrostructureOperation database record")
                        except Exception as e:
                            self.logger.error(f"❌ Failed to create MicrostructureOperation record: {e}")
                            # Continue execution - don't fail the whole operation
                            
                        # Store microstructure metadata for hydration compatibility
                        try:
                            from app.services.microstructure_hydration_bridge import MicrostructureHydrationBridge
                            bridge = MicrostructureHydrationBridge()
                            
                            # Extract parameters from current mix design
                            current_mix = self._create_mix_design_from_ui()
                            
                            # Debug: check what attributes are available
                            self.logger.debug(f"DEBUG: current_mix type: {type(current_mix)}")
                            self.logger.debug(f"DEBUG: current_mix attributes: {dir(current_mix)}")
                            
                            # Get system size - try different sources
                            system_size = 100  # Default fallback
                            if hasattr(current_mix, 'system_size_x'):
                                system_size = int(current_mix.system_size_x)
                                self.logger.debug(f"DEBUG: Using system_size_x = {system_size}")
                            elif hasattr(current_mix, 'system_size'):
                                system_size = int(current_mix.system_size)
                                self.logger.debug(f"DEBUG: Using system_size = {system_size}")
                            else:
                                # Fallback to UI widget values
                                try:
                                    system_size = int(self.system_size_x_spin.get_value())
                                    self.logger.debug(f"DEBUG: Using UI system_size_x = {system_size}")
                                except:
                                    self.logger.warning(f"DEBUG: Using default system_size = {system_size}")
                            
                            # Get resolution
                            resolution = 1.0  # Default fallback
                            if hasattr(current_mix, 'resolution'):
                                resolution = float(current_mix.resolution)
                                self.logger.debug(f"DEBUG: Using resolution = {resolution}")
                            else:
                                # Fallback to UI widget value
                                try:
                                    resolution = float(self.resolution_spin.get_value())
                                    self.logger.debug(f"DEBUG: Using UI resolution = {resolution}")
                                except:
                                    self.logger.warning(f"DEBUG: Using default resolution = {resolution}")
                            
                            # Get components and convert to dictionary format
                            materials_data = []
                            if hasattr(current_mix, 'components'):
                                from dataclasses import asdict, is_dataclass
                                components = current_mix.components
                                self.logger.debug(f"DEBUG: Found {len(components)} components")
                                
                                # Convert MixComponent objects to dictionaries
                                for comp in components:
                                    if isinstance(comp, dict):
                                        # Already a dictionary, use as-is
                                        materials_data.append(comp)
                                        self.logger.debug(f"DEBUG: Component already a dict: {comp.get('material_name', 'Unknown')}")
                                    elif is_dataclass(comp):
                                        # Convert dataclass to dictionary using asdict
                                        comp_dict = asdict(comp)
                                        
                                        # Ensure material_type is a string, not an enum
                                        if 'material_type' in comp_dict and hasattr(comp_dict['material_type'], 'value'):
                                            comp_dict['material_type'] = comp_dict['material_type'].value
                                        
                                        # Rename material_name to name if needed (bridge expects 'name')
                                        if 'material_name' in comp_dict:
                                            comp_dict['name'] = comp_dict['material_name']
                                        
                                        materials_data.append(comp_dict)
                                        self.logger.debug(f"DEBUG: Converted component {comp_dict.get('name', 'Unknown')} from dataclass to dict")
                                    else:
                                        # Fallback for other object types
                                        comp_dict = {
                                            'name': getattr(comp, 'material_name', getattr(comp, 'name', 'Unknown')),
                                            'material_type': str(getattr(comp, 'material_type', 'unknown')),
                                            'volume_fraction': getattr(comp, 'volume_fraction', 0.0),
                                            'mass_fraction': getattr(comp, 'mass_fraction', 0.0),
                                            'specific_gravity': getattr(comp, 'specific_gravity', 2.65)
                                        }
                                        materials_data.append(comp_dict)
                                        self.logger.debug(f"DEBUG: Converted component {comp_dict['name']} using fallback method")
                            
                            self.logger.debug(f"DEBUG: Prepared {len(materials_data)} materials for metadata storage")
                            
                            # Store metadata with operation parameters
                            operations_dir = self.service_container.directories_service.get_operations_path()
                            success = bridge.store_microstructure_metadata(
                                operation_name=operation_name,
                                microstructure_file=str(operations_dir / operation_name / f"{operation_name}.thames.img"),
                                system_size=system_size,
                                resolution=resolution,
                                materials_data=materials_data
                            )
                            
                            if success:
                                self.logger.info(f"✅ Stored microstructure metadata: {operation_name}_metadata.json")
                            else:
                                self.logger.warning(f"⚠️ Failed to store microstructure metadata for {operation_name}")
                                
                        except Exception as e:
                            self.logger.error(f"❌ Failed to store microstructure metadata: {e}")
                            # Continue execution - metadata storage failure shouldn't stop the operation
                        
                        self.main_window.update_status(
                            f"Genmic process started! Monitor progress in Operations tab.", 
                            "success", 5
                        )
                        return
                    else:
                        self.logger.error("Failed to launch genmic through Operations panel")
                        raise Exception("Failed to launch genmic process")
                        
                except Exception as e:
                    self.logger.error(f"Could not launch through Operations panel: {e}")
                    self.main_window.update_status(f"Error launching genmic: {e}", "error", 5)
                    return
            
            def run_genmic():
                """Run genmic in separate thread."""
                try:
                    self.logger.info("Inside run_genmic thread - starting execution")
                    
                    # Update progress: Starting
                    if operations_panel and operation_id:
                        GLib.idle_add(operations_panel.update_operation_progress, 
                                    operation_id, 0.1, "Preparing input file...", 1)
                    
                    # Change to output directory for execution
                    original_cwd = os.getcwd()
                    self.logger.info(f"Changing directory from {original_cwd} to {output_dir}")
                    os.chdir(output_dir)
                    
                    # Verify we're in the correct directory
                    current_dir = os.getcwd()
                    self.logger.info(f"Current working directory after change: {current_dir}")
                    
                    # Update progress: Parsing input
                    if operations_panel and operation_id:
                        GLib.idle_add(operations_panel.update_operation_progress, 
                                    operation_id, 0.3, "Parsing input and setting up simulation...", 2)
                    
                    # Run micgen with input redirection and stdout/stderr logging
                    self.logger.info(f"About to run micgen: {micgen_path} with input file: {input_file}")
                    self.logger.info(f"micgen will run in directory: {output_dir}")

                    # Create log file names based on input file name
                    input_basename = os.path.splitext(os.path.basename(input_file))[0]
                    stdout_log = os.path.join(output_dir, f"{input_basename}_stdout.log")
                    stderr_log = os.path.join(output_dir, f"{input_basename}_stderr.log")

                    self.logger.info(f"micgen stdout will be saved to: {stdout_log}")
                    self.logger.info(f"micgen stderr will be saved to: {stderr_log}")
                    
                    # Use Popen for real-time progress monitoring
                    with open(input_file, 'r') as input_f, \
                         open(stdout_log, 'w') as stdout_f, \
                         open(stderr_log, 'w') as stderr_f:
                        
                        popen_kwargs = {
                            'stdin': input_f,
                            'stdout': subprocess.PIPE,
                            'stderr': subprocess.PIPE,
                            'text': True,
                            'cwd': output_dir,
                            'bufsize': 1,  # Line buffered
                            'universal_newlines': True
                        }
                        # Hide console window on Windows
                        if sys.platform == 'win32':
                            popen_kwargs['creationflags'] = subprocess.CREATE_NO_WINDOW

                        process = subprocess.Popen([micgen_path], **popen_kwargs)
                        
                        # Monitor progress in real-time
                        self._monitor_genmic_progress(process, stdout_f, stderr_f, operations_panel, operation_id, output_dir)
                        
                        # Wait for completion
                        result = process
                        result.returncode = process.returncode
                    
                    self.logger.info(f"micgen execution completed with return code: {result.returncode}")
                    self.logger.info(f"micgen stdout saved to: {stdout_log}")
                    self.logger.info(f"micgen stderr saved to: {stderr_log}")
                    
                    # Check if stderr log has content (indicates potential issues)
                    try:
                        if os.path.exists(stderr_log) and os.path.getsize(stderr_log) > 0:
                            with open(stderr_log, 'r') as f:
                                stderr_content = f.read(500)  # Read first 500 chars
                                self.logger.warning(f"micgen stderr content: {stderr_content}")
                    except Exception as e:
                        self.logger.warning(f"Could not read stderr log: {e}")
                    
                    # Restore original working directory
                    os.chdir(original_cwd)
                    self.logger.info(f"Restored working directory to: {original_cwd}")
                    
                    # Update progress: Finalizing
                    if operations_panel and operation_id:
                        GLib.idle_add(operations_panel.update_operation_progress, 
                                    operation_id, 0.9, "Finalizing output files...", 3)
                    
                    # Schedule UI update on main thread
                    self.logger.info("Scheduling completion callback on main thread")
                    GLib.idle_add(self._genmic_completed, result, output_dir, operation_id)
                    
                except Exception as e:
                    self.logger.error(f"Exception in run_genmic thread: {e}")
                    import traceback
                    self.logger.error(f"Traceback: {traceback.format_exc()}")
                    
                    # Restore original working directory on error
                    if 'original_cwd' in locals():
                        os.chdir(original_cwd)
                    GLib.idle_add(self._genmic_error, str(e), operation_id)
            
            # Start genmic execution in background thread
            self.logger.info("Creating and starting background thread for genmic execution")
            thread = threading.Thread(target=run_genmic)
            thread.daemon = True
            thread.start()
            self.logger.info("Background thread started successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to execute genmic: {e}")
            self.main_window.update_status(f"Error executing genmic: {e}", "error", 5)
            # Mark operation as failed if it was registered
            if operation_id and operations_panel:
                operations_panel.complete_operation(operation_id, success=False, error_message=str(e))
    
    def _monitor_genmic_progress(self, process: subprocess.Popen, stdout_f, stderr_f, operations_panel, operation_id: Optional[str], output_dir: str = None) -> None:
        """Monitor genmic progress in real-time by parsing stdout output."""
        
        # Define progress mapping for genmic phases
        progress_map = {
            'VCCTL_PROGRESS: INIT_START': (0.05, "Initializing simulation..."),
            'VCCTL_PROGRESS: SPECSIZE_START': (0.15, "Setting up system dimensions..."),
            'VCCTL_PROGRESS: ADDAGG_START': (0.22, "Adding aggregate layer..."),
            'VCCTL_PROGRESS: ADDPART_START': (0.30, "Adding particles..."),
            'VCCTL_PROGRESS: DISTRIB_START': (0.65, "Distributing cement phases..."),
            'VCCTL_PROGRESS: ONEPIX_START': (0.82, "Processing one pixel operations..."),
            'VCCTL_PROGRESS: MEASURE_START': (0.87, "Measuring phase fractions..."),
            'VCCTL_PROGRESS: OUTPUTMIC_START': (0.92, "Writing output files..."),
            'VCCTL_PROGRESS: COMPLETE': (1.0, "Simulation complete")
        }
        
        # Fallback progress markers (for genmic without progress markers)
        fallback_markers = {
            'Reading input file': (0.05, "Reading input parameters..."),
            'Generating microstructure': (0.30, "Generating microstructure..."),
            'Writing output': (0.90, "Writing output files..."),
            'Finished': (1.0, "Simulation complete")
        }
        
        current_progress = 0.3  # Start at 30% (after input parsing)
        step_count = 3
        
        try:
            # Read stdout and stderr simultaneously
            import select
            
            while process.poll() is None:
                # Check if there's data to read (non-blocking)
                ready_streams = []
                if hasattr(select, 'select'):  # Unix-like systems
                    ready_streams, _, _ = select.select([process.stdout, process.stderr], [], [], 0.1)
                else:
                    # Windows fallback - just try to read
                    ready_streams = [process.stdout, process.stderr]
                
                for stream in ready_streams:
                    if stream == process.stdout:
                        line = stream.readline()
                        if line:
                            stdout_f.write(line)
                            stdout_f.flush()
                            
                            # Check for progress markers
                            line_stripped = line.strip()
                            
                            # Check for explicit progress markers first
                            if line_stripped in progress_map:
                                progress, message = progress_map[line_stripped]
                                current_progress = progress
                                step_count += 1
                                
                                # Write simple progress file (single line, overwrite each time)
                                self._write_simple_progress(progress, message, output_dir)
                                
                                if operations_panel and operation_id:
                                    GLib.idle_add(operations_panel.update_operation_progress,
                                                operation_id, progress, message, step_count)
                                
                                self.logger.info(f"genmic progress: {progress*100:.1f}% - {message}")
                            
                            # Check for fallback markers
                            else:
                                for marker, (progress, message) in fallback_markers.items():
                                    if marker.lower() in line_stripped.lower():
                                        if progress > current_progress:  # Only advance progress
                                            current_progress = progress
                                            step_count += 1
                                            
                                            # Write simple progress file (single line, overwrite each time)
                                            self._write_simple_progress(progress, message, output_dir)
                                            
                                            if operations_panel and operation_id:
                                                GLib.idle_add(operations_panel.update_operation_progress,
                                                            operation_id, progress, message, step_count)
                                            
                                            self.logger.info(f"genmic progress (fallback): {progress*100:.1f}% - {message}")
                                            break
                    
                    elif stream == process.stderr:
                        line = stream.readline()
                        if line:
                            stderr_f.write(line)
                            stderr_f.flush()
                            
                            # Log errors but don't update progress for stderr
                            if line.strip():
                                self.logger.warning(f"genmic stderr: {line.strip()}")
            
            # Final progress update if not already at 100%
            if current_progress < 1.0:
                if operations_panel and operation_id:
                    GLib.idle_add(operations_panel.update_operation_progress,
                                operation_id, 0.95, "Finalizing...", step_count + 1)
            
        except Exception as e:
            self.logger.error(f"Error monitoring genmic progress: {e}")
            # Continue with basic progress updates
            if operations_panel and operation_id:
                GLib.idle_add(operations_panel.update_operation_progress,
                            operation_id, 0.8, "Processing (monitoring error)...", step_count)
        
        # Ensure all remaining output is captured
        try:
            remaining_stdout, remaining_stderr = process.communicate(timeout=5)
            if remaining_stdout:
                stdout_f.write(remaining_stdout)
            if remaining_stderr:
                stderr_f.write(remaining_stderr)
        except subprocess.TimeoutExpired:
            process.kill()
            remaining_stdout, remaining_stderr = process.communicate()
            if remaining_stdout:
                stdout_f.write(remaining_stdout)
            if remaining_stderr:
                stderr_f.write(remaining_stderr)
    
    def _write_simple_progress(self, progress: float, message: str, output_dir: str = None) -> None:
        """Write simple single-line progress file that gets overwritten each time."""
        try:
            if not output_dir:
                return
            
            # Create progress.txt file in the output directory
            progress_file = os.path.join(output_dir, "progress.txt")
            
            # Write single line with progress and message (overwrite each time)
            with open(progress_file, 'w') as f:
                f.write(f"PROGRESS: {progress:.2f} {message}")
            
            self.logger.debug(f"Wrote progress to {progress_file}: {progress:.2f} - {message}")
            
        except Exception as e:
            self.logger.warning(f"Failed to write progress file: {e}")
    
    def _genmic_completed(self, result: subprocess.CompletedProcess, output_dir: str, operation_id: Optional[str] = None) -> bool:
        """Handle genmic completion on main thread."""
        operations_panel = getattr(self.main_window, 'operations_panel', None)
        
        # Check for successful output files (more reliable than return code due to distrib3d stack corruption)
        output_files = []
        self.logger.info(f"_genmic_completed called with output_dir: {output_dir}, return_code: {result.returncode}")
        
        try:
            self.logger.info(f"Checking for output files in directory: {output_dir}")
            if not os.path.exists(output_dir):
                self.logger.error(f"Output directory does not exist: {output_dir}")
            else:
                files_in_dir = os.listdir(output_dir)
                self.logger.info(f"Files found in output directory ({len(files_in_dir)}): {files_in_dir}")
                
                for file in files_in_dir:
                    if file.endswith(('.img', '.pimg')):
                        output_files.append(os.path.join(output_dir, file))
                        self.logger.info(f"Found output file: {file}")
                
                self.logger.info(f"Total output files found: {len(output_files)}")
        except Exception as e:
            self.logger.error(f"Error checking output directory: {e}")
            import traceback
            self.logger.error(f"Traceback: {traceback.format_exc()}")
        
        # Consider success if output files were created, regardless of return code
        # (due to known stack corruption issue in distrib3d function)
        success = len(output_files) > 0
        self.logger.info(f"Success determination: output_files={len(output_files)}, success={success}, return_code={result.returncode}")
        
        if success:
            # Write completion progress file
            self._write_simple_progress(1.0, "Microstructure generation complete", output_dir)
            
            # Success
            if result.returncode != 0:
                self.logger.info(f"genmic execution completed successfully (return code {result.returncode} ignored due to known stack corruption issue)")
            else:
                self.logger.info("genmic execution completed successfully")

            # Note: Phase ID remapping is now handled by OperationsMonitoringPanel
            # when the operation completes (see _on_microstructure_generation_completed)

            self.main_window.update_status("3D microstructure generated successfully", "success", 5)

            # Complete operation in Operations panel
            if operations_panel and operation_id:
                operations_panel.complete_operation(operation_id, success=True)
            
            # Show success dialog
            success_dialog = Gtk.MessageDialog(
                transient_for=self.main_window,
                message_type=Gtk.MessageType.INFO,
                buttons=Gtk.ButtonsType.OK,
                text="3D Microstructure Generated Successfully"
            )
            success_text = f"Microstructure generation completed!\n\nOutput directory: {output_dir}"
            if output_files:
                success_text += f"\n\nGenerated files:\n" + "\n".join([os.path.basename(f) for f in output_files])
            
            # Mention log files
            log_files = [f for f in os.listdir(output_dir) if f.endswith(('_stdout.log', '_stderr.log'))]
            if log_files:
                success_text += f"\n\nExecution logs:\n" + "\n".join(log_files)
            
            # Update the mix design with file paths (use current name in UI, which may have been auto-renamed)
            current_mix_name = self.mix_name_entry.get_text().strip()
            if current_mix_name:
                self._update_mix_design_file_paths(current_mix_name, output_dir, output_files)
            
            success_dialog.format_secondary_text(success_text)
            success_dialog.run()
            success_dialog.destroy()
            
        else:
            # Error - no output files were created
            error_message = f"genmic execution failed - no output files created (exit code: {result.returncode})"
            
            # Try to read stderr log file for error details
            stderr_log = os.path.join(output_dir, f"{os.path.splitext(os.path.basename(os.path.dirname(output_dir)))[0]}_stderr.log")
            stderr_content = ""
            try:
                if os.path.exists(stderr_log) and os.path.getsize(stderr_log) > 0:
                    with open(stderr_log, 'r') as f:
                        stderr_content = f.read(500)  # Read first 500 chars
                        error_message += f"\nError output: {stderr_content}"
            except Exception:
                pass
                
            self.logger.error(error_message)
            self.main_window.update_status(f"genmic execution failed", "error", 5)
            
            # Complete operation as failed in Operations panel
            if operations_panel and operation_id:
                operations_panel.complete_operation(operation_id, success=False, error_message=error_message)
            
            # Show error dialog
            error_dialog = Gtk.MessageDialog(
                transient_for=self.main_window,
                message_type=Gtk.MessageType.ERROR,
                buttons=Gtk.ButtonsType.OK,
                text="Microstructure Generation Failed"
            )
            error_text = f"genmic execution failed (exit code: {result.returncode})"
            if stderr_content:
                error_text += f"\n\nError output:\n{stderr_content}"
            else:
                error_text += f"\n\nCheck log files in output directory for details."
            error_dialog.format_secondary_text(error_text)
            error_dialog.run()
            error_dialog.destroy()
        
        return False  # Remove from idle queue
    
    def _genmic_error(self, error_msg: str, operation_id: Optional[str] = None) -> bool:
        """Handle genmic error on main thread."""
        operations_panel = getattr(self.main_window, 'operations_panel', None)
        
        self.logger.error(f"genmic execution error: {error_msg}")
        self.main_window.update_status(f"Error executing genmic: {error_msg}", "error", 5)
        
        # Complete operation as failed in Operations panel
        if operations_panel and operation_id:
            operations_panel.complete_operation(operation_id, success=False, error_message=error_msg)
        
        # Show error dialog
        error_dialog = Gtk.MessageDialog(
            transient_for=self.main_window,
            message_type=Gtk.MessageType.ERROR,
            buttons=Gtk.ButtonsType.OK,
            text="Microstructure Generation Error"
        )
        error_dialog.format_secondary_text(f"Failed to execute genmic program:\n{error_msg}")
        error_dialog.run()
        error_dialog.destroy()
        
        return False  # Remove from idle queue

    def _remap_phase_ids_to_sequential(self, output_dir: str, output_files: List[str]) -> None:
        """
        Remap phase IDs in generated microstructure files to be sequential.

        This ensures phase IDs are 0, 1, 2, 3, ... with no gaps, which is
        required by the THAMES-Hydration C++ code.

        Args:
            output_dir: Directory containing the generated files
            output_files: List of generated .img files
        """
        try:
            from pathlib import Path

            output_path = Path(output_dir)

            # Find the phase mapping JSON file
            phase_mapping_files = list(output_path.glob("*_phase_mapping.json"))
            if not phase_mapping_files:
                self.logger.warning("No phase_mapping.json file found, skipping phase ID remapping")
                return

            phase_mapping_path = phase_mapping_files[0]
            self.logger.info(f"Found phase mapping file: {phase_mapping_path}")

            # Find the main microstructure file (not .pimg)
            img_files = [f for f in output_files if f.endswith('.img') and not f.endswith('.pimg')]
            if not img_files:
                self.logger.warning("No .img microstructure file found, skipping phase ID remapping")
                return

            microstructure_path = Path(img_files[0])
            self.logger.info(f"Remapping phase IDs in: {microstructure_path}")

            # Perform the remapping
            phase_id_service = PhaseIdMappingService()
            old_to_new, new_mapping = phase_id_service.remap_to_sequential(
                microstructure_path,
                phase_mapping_path
            )

            # Also update the phase_colors.json if it exists
            phase_colors_files = list(output_path.glob("*_phase_colors.json"))
            if phase_colors_files:
                self._remap_phase_colors(phase_colors_files[0], old_to_new)

            # Log the remapping results
            if any(old != new for old, new in old_to_new.items()):
                self.logger.info(f"Phase ID remapping complete: {old_to_new}")
            else:
                self.logger.info("Phase IDs were already sequential, no changes needed")

        except Exception as e:
            self.logger.error(f"Error remapping phase IDs: {e}")
            import traceback
            self.logger.error(traceback.format_exc())
            # Don't fail the whole operation - remapping is an optimization

    def _remap_phase_colors(self, colors_path: Path, old_to_new: Dict[int, int]) -> None:
        """
        Update phase colors JSON file with remapped IDs.

        Args:
            colors_path: Path to the _phase_colors.json file
            old_to_new: Mapping from old IDs to new IDs
        """
        try:
            import json

            with open(colors_path, 'r') as f:
                colors_data = json.load(f)

            # Remap the colors
            new_colors = {}
            for old_id_str, color in colors_data.items():
                old_id = int(old_id_str)
                if old_id in old_to_new:
                    new_id = old_to_new[old_id]
                    new_colors[str(new_id)] = color
                else:
                    # Keep unmapped IDs as-is
                    new_colors[old_id_str] = color

            with open(colors_path, 'w') as f:
                json.dump(new_colors, f, indent=2)

            self.logger.info(f"Updated phase colors file: {colors_path}")

        except Exception as e:
            self.logger.warning(f"Could not update phase colors file: {e}")

    # =========================================================================
    # Microstructure Parameter Sections (moved from MicrostructurePanel)
    # =========================================================================
    
    def _create_system_parameters_section(self, parent: Gtk.Box) -> None:
        """Create system parameters section."""
        frame = Gtk.Frame(label="System Dimensions & Resolution")
        frame.get_style_context().add_class("card")
        
        grid = Gtk.Grid()
        grid.set_row_spacing(10)
        grid.set_column_spacing(10)
        grid.set_margin_top(15)
        grid.set_margin_bottom(15)
        grid.set_margin_left(15)
        grid.set_margin_right(15)
        
        # System dimensions
        # X dimension
        x_label = Gtk.Label("X Dimension (voxels):")
        x_label.set_halign(Gtk.Align.START)
        x_label.set_tooltip_text("Number of voxels in X direction (25-400)")
        grid.attach(x_label, 0, 0, 1, 1)
        
        self.system_size_x_spin = Gtk.SpinButton.new_with_range(25, 400, 1)
        self.system_size_x_spin.set_value(100)
        self.system_size_x_spin.set_tooltip_text("X dimension: 25-400 voxels")
        grid.attach(self.system_size_x_spin, 1, 0, 1, 1)
        
        # Y dimension
        y_label = Gtk.Label("Y Dimension (voxels):")
        y_label.set_halign(Gtk.Align.START)
        y_label.set_tooltip_text("Number of voxels in Y direction (25-400)")
        grid.attach(y_label, 0, 1, 1, 1)
        
        self.system_size_y_spin = Gtk.SpinButton.new_with_range(25, 400, 1)
        self.system_size_y_spin.set_value(100)
        self.system_size_y_spin.set_tooltip_text("Y dimension: 25-400 voxels")
        grid.attach(self.system_size_y_spin, 1, 1, 1, 1)
        
        # Z dimension
        z_label = Gtk.Label("Z Dimension (voxels):")
        z_label.set_halign(Gtk.Align.START)
        z_label.set_tooltip_text("Number of voxels in Z direction (25-400)")
        grid.attach(z_label, 0, 2, 1, 1)
        
        self.system_size_z_spin = Gtk.SpinButton.new_with_range(25, 400, 1)
        self.system_size_z_spin.set_value(100)
        self.system_size_z_spin.set_tooltip_text("Z dimension: 25-400 voxels")
        grid.attach(self.system_size_z_spin, 1, 2, 1, 1)
        
        # Resolution
        resolution_label = Gtk.Label("Resolution (μm/voxel):")
        resolution_label.set_halign(Gtk.Align.START)
        resolution_label.set_tooltip_text("Physical size of each voxel in micrometers")
        grid.attach(resolution_label, 0, 3, 1, 1)
        
        self.resolution_spin = Gtk.SpinButton.new_with_range(0.01, 100.0, 0.01)
        self.resolution_spin.set_digits(2)
        self.resolution_spin.set_value(1.0)
        self.resolution_spin.set_tooltip_text("Finer resolution captures more detail but increases computation")
        grid.attach(self.resolution_spin, 1, 3, 1, 1)
        
        # Calculated system size
        calc_size_label = Gtk.Label("Physical Size (μm):")
        calc_size_label.set_halign(Gtk.Align.START)
        grid.attach(calc_size_label, 0, 4, 1, 1)
        
        self.calc_size_label = Gtk.Label("100.0 × 100.0 × 100.0")
        self.calc_size_label.set_halign(Gtk.Align.START)
        self.calc_size_label.get_style_context().add_class("monospace")
        grid.attach(self.calc_size_label, 1, 4, 1, 1)
        
        # Total voxels
        voxels_label = Gtk.Label("Total Voxels:")
        voxels_label.set_halign(Gtk.Align.START)
        grid.attach(voxels_label, 0, 5, 1, 1)
        
        self.total_voxels_label = Gtk.Label("1,000,000")
        self.total_voxels_label.set_halign(Gtk.Align.START)
        self.total_voxels_label.get_style_context().add_class("monospace")
        grid.attach(self.total_voxels_label, 1, 5, 1, 1)
        
        # Validation status
        self.voxel_validation_label = Gtk.Label("")
        self.voxel_validation_label.set_halign(Gtk.Align.START)
        self.voxel_validation_label.get_style_context().add_class("small-text")
        grid.attach(self.voxel_validation_label, 0, 6, 2, 1)
        
        frame.add(grid)
        parent.pack_start(frame, False, False, 0)
    
    def _create_composition_parameters_section(self, parent: Gtk.Box) -> None:
        """Create composition parameters section."""
        frame = Gtk.Frame(label="Mortar/Concrete Options")
        frame.get_style_context().add_class("card")
        
        grid = Gtk.Grid()
        grid.set_row_spacing(10)
        grid.set_column_spacing(10)
        grid.set_margin_top(15)
        grid.set_margin_bottom(15)
        grid.set_margin_left(15)
        grid.set_margin_right(15)
        
        # Fine aggregate mass
        fine_mass_label = Gtk.Label("Fine Aggregate Mass (kg):")
        fine_mass_label.set_halign(Gtk.Align.START)
        fine_mass_label.set_tooltip_text("Mass of fine aggregate in kg")
        grid.attach(fine_mass_label, 0, 0, 1, 1)
        
        self.fine_agg_mass_spin = Gtk.SpinButton.new_with_range(0.0, 100000.0, 0.01)
        self.fine_agg_mass_spin.set_digits(3)
        self.fine_agg_mass_spin.set_value(0.0)
        grid.attach(self.fine_agg_mass_spin, 1, 0, 1, 1)
        
        # Add kg label
        fine_kg_label = Gtk.Label("kg")
        fine_kg_label.set_halign(Gtk.Align.START)
        grid.attach(fine_kg_label, 2, 0, 1, 1)
        
        # Fine aggregate selection
        fine_agg_label = Gtk.Label("Fine Aggregate:")
        fine_agg_label.set_halign(Gtk.Align.START)
        fine_agg_label.set_tooltip_text("Select fine aggregate material (sand)")
        grid.attach(fine_agg_label, 0, 1, 1, 1)
        
        self.fine_agg_combo = Gtk.ComboBoxText()
        self.fine_agg_combo.set_size_request(150, -1)
        self.fine_agg_combo.set_tooltip_text("Choose fine aggregate from database")
        # Combo with the aggregate's properties in small text beneath it
        # (same layout as the grading status on the Elastic Moduli page)
        self.fine_agg_properties_label = Gtk.Label("")
        self.fine_agg_properties_label.set_halign(Gtk.Align.START)
        fine_agg_vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        fine_agg_vbox.pack_start(self.fine_agg_combo, False, False, 0)
        fine_agg_vbox.pack_start(self.fine_agg_properties_label, False, False, 0)
        grid.attach(fine_agg_vbox, 1, 1, 1, 1)

        # Fine aggregate grading button
        self.fine_agg_grading_button = Gtk.Button("Grading...")
        self.fine_agg_grading_button.set_size_request(80, -1)
        self.fine_agg_grading_button.set_tooltip_text("Edit fine aggregate grading curve")
        self.fine_agg_grading_button.set_sensitive(False)  # Enable when aggregate is selected

        # Fine aggregate grading template label
        self.fine_grading_template_label = Gtk.Label("")
        self.fine_grading_template_label.set_halign(Gtk.Align.START)
        self.fine_grading_template_label.set_markup('<span size="small" style="italic"></span>')
        # Button and template label stay level with the combo, not the taller row
        fine_grading_hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        fine_grading_hbox.set_valign(Gtk.Align.START)
        fine_grading_hbox.pack_start(self.fine_agg_grading_button, False, False, 0)
        fine_grading_hbox.pack_start(self.fine_grading_template_label, False, False, 0)
        grid.attach(fine_grading_hbox, 2, 1, 2, 1)
        
        # Fine aggregate shape set
        fine_agg_shape_label = Gtk.Label("Fine Aggregate Shape Set:")
        fine_agg_shape_label.set_halign(Gtk.Align.START)
        fine_agg_shape_label.set_tooltip_text("Particle shape model for fine aggregate particles")
        grid.attach(fine_agg_shape_label, 0, 2, 1, 1)
        
        self.fine_agg_shape_combo = Gtk.ComboBoxText()
        fine_aggregate_shapes = self.microstructure_service.get_fine_aggregate_shapes()
        for shape_id, shape_desc in fine_aggregate_shapes.items():
            self.fine_agg_shape_combo.append(shape_id, shape_desc)
        self.fine_agg_shape_combo.set_active(0)
        grid.attach(self.fine_agg_shape_combo, 1, 2, 1, 1)
        
        # Coarse aggregate mass
        coarse_mass_label = Gtk.Label("Coarse Aggregate Mass (kg):")
        coarse_mass_label.set_halign(Gtk.Align.START)
        coarse_mass_label.set_tooltip_text("Mass of coarse aggregate in kg")
        grid.attach(coarse_mass_label, 0, 3, 1, 1)
        
        self.coarse_agg_mass_spin = Gtk.SpinButton.new_with_range(0.0, 100000.0, 0.01)
        self.coarse_agg_mass_spin.set_digits(3)
        self.coarse_agg_mass_spin.set_value(0.0)
        grid.attach(self.coarse_agg_mass_spin, 1, 3, 1, 1)
        
        # Add kg label
        coarse_kg_label = Gtk.Label("kg")
        coarse_kg_label.set_halign(Gtk.Align.START)
        grid.attach(coarse_kg_label, 2, 3, 1, 1)
        
        # Coarse aggregate selection
        coarse_agg_label = Gtk.Label("Coarse Aggregate:")
        coarse_agg_label.set_halign(Gtk.Align.START)
        coarse_agg_label.set_tooltip_text("Select coarse aggregate material (gravel, crushed stone)")
        grid.attach(coarse_agg_label, 0, 4, 1, 1)
        
        self.coarse_agg_combo = Gtk.ComboBoxText()
        self.coarse_agg_combo.set_size_request(150, -1)
        self.coarse_agg_combo.set_tooltip_text("Choose coarse aggregate from database")
        self.coarse_agg_properties_label = Gtk.Label("")
        self.coarse_agg_properties_label.set_halign(Gtk.Align.START)
        coarse_agg_vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        coarse_agg_vbox.pack_start(self.coarse_agg_combo, False, False, 0)
        coarse_agg_vbox.pack_start(self.coarse_agg_properties_label, False, False, 0)
        grid.attach(coarse_agg_vbox, 1, 4, 1, 1)

        # Coarse aggregate grading button
        self.coarse_agg_grading_button = Gtk.Button("Grading...")
        self.coarse_agg_grading_button.set_size_request(80, -1)
        self.coarse_agg_grading_button.set_tooltip_text("Edit coarse aggregate grading curve")
        self.coarse_agg_grading_button.set_sensitive(False)  # Enable when aggregate is selected

        # Coarse aggregate grading template label
        self.coarse_grading_template_label = Gtk.Label("")
        self.coarse_grading_template_label.set_halign(Gtk.Align.START)
        self.coarse_grading_template_label.set_markup('<span size="small" style="italic"></span>')
        coarse_grading_hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        coarse_grading_hbox.set_valign(Gtk.Align.START)
        coarse_grading_hbox.pack_start(self.coarse_agg_grading_button, False, False, 0)
        coarse_grading_hbox.pack_start(self.coarse_grading_template_label, False, False, 0)
        grid.attach(coarse_grading_hbox, 2, 4, 2, 1)
        
        # Manage Gradings button - spans across multiple columns for better visibility
        manage_gradings_button = Gtk.Button("Manage Grading Templates...")
        manage_gradings_button.set_size_request(-1, -1)
        manage_gradings_button.set_tooltip_text("Manage saved grading templates")
        manage_gradings_icon = create_icon_image("folder-open", 16)
        manage_gradings_button.set_image(manage_gradings_icon)
        manage_gradings_button.set_image_position(Gtk.PositionType.LEFT)
        manage_gradings_button.connect("clicked", self._on_manage_gradings_clicked)
        grid.attach(manage_gradings_button, 0, 5, 3, 1)  # Spans 3 columns for prominence
        
        # Coarse aggregate shape set
        coarse_agg_shape_label = Gtk.Label("Coarse Aggregate Shape Set:")
        coarse_agg_shape_label.set_halign(Gtk.Align.START)
        coarse_agg_shape_label.set_tooltip_text("Particle shape model for coarse aggregate particles")
        grid.attach(coarse_agg_shape_label, 0, 6, 1, 1)
        
        self.coarse_agg_shape_combo = Gtk.ComboBoxText()
        coarse_aggregate_shapes = self.microstructure_service.get_coarse_aggregate_shapes()
        for shape_id, shape_desc in coarse_aggregate_shapes.items():
            self.coarse_agg_shape_combo.append(shape_id, shape_desc)
        self.coarse_agg_shape_combo.set_active(0)
        grid.attach(self.coarse_agg_shape_combo, 1, 6, 1, 1)
        
        # Air content
        air_label = Gtk.Label("Air Content:")
        air_label.set_halign(Gtk.Align.START)
        air_label.set_tooltip_text("Volume fraction of entrained air in mortar/concrete (0 to 0.15)")
        grid.attach(air_label, 0, 7, 1, 1)

        # Max 0.15 matches the MixDesign model (mix_service.py); 0.2 used to pass
        # here and then fail as "Mix design could not be assembled"
        self.micro_air_content_spin = Gtk.SpinButton.new_with_range(0.0, 0.15, 0.001)
        self.micro_air_content_spin.set_digits(3)
        self.micro_air_content_spin.set_value(0.0)
        grid.attach(self.micro_air_content_spin, 1, 7, 1, 1)
        
        # Total volume fraction display
        total_vol_label = Gtk.Label("Total Volume Fraction:")
        total_vol_label.set_halign(Gtk.Align.START)
        total_vol_label.set_tooltip_text("Sum of all volume fractions (must equal 1.0)")
        total_vol_label.get_style_context().add_class("dim-label")
        grid.attach(total_vol_label, 0, 8, 1, 1)
        
        self.total_volume_label = Gtk.Label("1.000")
        self.total_volume_label.set_halign(Gtk.Align.START)
        self.total_volume_label.get_style_context().add_class("monospace")
        grid.attach(self.total_volume_label, 1, 8, 1, 1)
        
        frame.add(grid)
        parent.pack_start(frame, False, False, 0)
    
    
    def _create_flocculation_section(self, parent: Gtk.Box) -> None:
        """Create flocculation parameters section."""
        frame = Gtk.Frame(label="Powder Dispersion Options")
        frame.get_style_context().add_class("card")
        
        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        vbox.set_margin_top(15)
        vbox.set_margin_bottom(15)
        vbox.set_margin_left(15)
        vbox.set_margin_right(15)
        
        # Enable flocculation checkbox
        self.flocculation_check = Gtk.CheckButton(label="Enable Flocculation")
        self.flocculation_check.set_tooltip_text("Enable cement particle flocculation modeling")
        vbox.pack_start(self.flocculation_check, False, False, 0)
        
        # Flocculation degree
        floc_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        
        floc_label = Gtk.Label("Flocculation Degree:")
        floc_label.set_halign(Gtk.Align.START)
        floc_label.set_tooltip_text("Degree of particle clustering (0.0 = none, 1.0 = maximum)")
        floc_box.pack_start(floc_label, False, False, 0)
        
        self.flocculation_spin = Gtk.SpinButton.new_with_range(0.0, 1.0, 0.01)
        self.flocculation_spin.set_digits(2)
        self.flocculation_spin.set_value(0.0)
        self.flocculation_spin.set_sensitive(False)
        floc_box.pack_start(self.flocculation_spin, False, False, 0)
        
        vbox.pack_start(floc_box, False, False, 0)
        
        # Dispersion factor
        disp_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        
        disp_label = Gtk.Label("Dispersion Factor:")
        disp_label.set_halign(Gtk.Align.START)
        disp_label.set_tooltip_text("Particle dispersion parameter (0, 1, or 2 pixels)")
        disp_box.pack_start(disp_label, False, False, 0)
        
        self.dispersion_factor_spin = Gtk.SpinButton.new_with_range(0, 2, 1)
        self.dispersion_factor_spin.set_digits(0)
        self.dispersion_factor_spin.set_value(0)
        self.dispersion_factor_spin.set_tooltip_text("Dispersion distance in pixels: 0=none, 1=adjacent, 2=near")
        disp_box.pack_start(self.dispersion_factor_spin, False, False, 0)
        
        vbox.pack_start(disp_box, False, False, 0)
        
        frame.add(vbox)
        parent.pack_start(frame, False, False, 0)
    
    def _create_advanced_section(self, parent: Gtk.Box) -> None:
        """Create advanced parameters section."""
        frame = Gtk.Frame(label="Advanced Parameters")
        frame.get_style_context().add_class("card")
        
        grid = Gtk.Grid()
        grid.set_row_spacing(10)
        grid.set_column_spacing(10)
        grid.set_margin_top(15)
        grid.set_margin_bottom(15)
        grid.set_margin_left(15)
        grid.set_margin_right(15)
        
        # Random seed
        seed_label = Gtk.Label("Random Seed:")
        seed_label.set_halign(Gtk.Align.START)
        seed_tooltip = ("Seed for the random number generator: a negative integer. "
                        "The same seed with the same inputs gives the same "
                        "microstructure. Click Generate for a new seed.")
        seed_label.set_tooltip_text(seed_tooltip)
        grid.attach(seed_label, 0, 0, 1, 1)
        
        seed_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5)
        
        self.random_seed_spin = Gtk.SpinButton.new_with_range(-2147483647, -1, 1)
        self.random_seed_spin.set_value(-1)
        self.random_seed_spin.set_tooltip_text(seed_tooltip)
        seed_box.pack_start(self.random_seed_spin, True, True, 0)
        
        self.generate_seed_button = Gtk.Button(label="Generate")
        self.generate_seed_button.set_tooltip_text("Pick a new random negative seed")
        seed_box.pack_start(self.generate_seed_button, False, False, 0)
        
        grid.attach(seed_box, 1, 0, 1, 1)
        
        frame.add(grid)
        parent.pack_start(frame, False, False, 0)
    
    # =========================================================================
    # Signal Handlers for Microstructure Parameters
    # =========================================================================
    
    def _on_flocculation_toggled(self, checkbox: Gtk.CheckButton) -> None:
        """Handle flocculation checkbox toggle."""
        enabled = checkbox.get_active()
        self.flocculation_spin.set_sensitive(enabled)
        # Flocculation and dispersion are mutually exclusive
        self.dispersion_factor_spin.set_sensitive(not enabled)
        if not enabled:
            self.flocculation_spin.set_value(0.0)
        else:
            # If flocculation is enabled, reset dispersion to 0
            self.dispersion_factor_spin.set_value(0)
    
    def _on_generate_seed_clicked(self, button: Gtk.Button) -> None:
        """Generate a new negative random seed."""
        new_seed = random.randint(-2147483647, -1)
        self.random_seed_spin.set_value(new_seed)
    
    def _on_system_size_changed(self, spin: Gtk.SpinButton) -> None:
        """Handle system size change."""
        self._update_calculated_values()
    
    def _on_resolution_changed(self, spin: Gtk.SpinButton) -> None:
        """Handle resolution change."""
        self._update_calculated_values()
    
    def _update_calculated_values(self) -> None:
        """Update calculated physical size and total voxels."""
        try:
            x_size = int(self.system_size_x_spin.get_value())
            y_size = int(self.system_size_y_spin.get_value())
            z_size = int(self.system_size_z_spin.get_value())
            resolution = self.resolution_spin.get_value()
            
            # Calculate physical dimensions
            x_physical = x_size * resolution
            y_physical = y_size * resolution
            z_physical = z_size * resolution
            self.calc_size_label.set_text(f"{x_physical:.1f} × {y_physical:.1f} × {z_physical:.1f}")
            
            # Calculate total voxels
            total_voxels = x_size * y_size * z_size
            self.total_voxels_label.set_text(f"{total_voxels:,}")
            
            # Validate against 27 million voxel limit
            max_voxels = 27_000_000
            if total_voxels > max_voxels:
                self.voxel_validation_label.set_text(f"⚠️ Exceeds limit ({max_voxels:,} max)")
                self.voxel_validation_label.get_style_context().add_class("error-text")
                self.voxel_validation_label.get_style_context().remove_class("success-text")
            else:
                remaining = max_voxels - total_voxels
                self.voxel_validation_label.set_text(f"✓ Within limit ({remaining:,} remaining)")
                self.voxel_validation_label.get_style_context().add_class("success-text")
                self.voxel_validation_label.get_style_context().remove_class("error-text")
            
        except Exception as e:
            self.logger.error(f"Error updating calculated values: {e}")
    
    # =============================================================================
    # Mix Design Save/Load Methods
    # =============================================================================
    
    # Manual save dialog removed - auto-save handles all saving automatically
    # The _show_save_mix_dialog method has been commented out since manual save is no longer needed
    # Auto-save triggers automatically before microstructure generation
    '''
    def _show_save_mix_dialog(self) -> None:
        """Show dialog to save current mix design."""
        # Create save dialog
        dialog = Gtk.Dialog(
            title="Save Mix Design",
            transient_for=self.main_window,
            flags=0
        )
        dialog.add_buttons(
            "Cancel", Gtk.ResponseType.CANCEL,
            "Save", Gtk.ResponseType.OK
        )
        dialog.set_default_response(Gtk.ResponseType.OK)
        dialog.set_size_request(400, 300)
        
        # Create content
        content_area = dialog.get_content_area()
        content_area.set_spacing(10)
        content_area.set_margin_left(20)
        content_area.set_margin_right(20)
        content_area.set_margin_top(10)
        content_area.set_margin_bottom(10)
        
        # Mix name
        name_label = Gtk.Label("Mix Design Name:")
        name_label.set_halign(Gtk.Align.START)
        content_area.pack_start(name_label, False, False, 0)
        
        name_entry = Gtk.Entry()
        current_name = self.mix_name_entry.get_text().strip()
        name_entry.set_text(current_name if current_name else "New Mix Design")
        content_area.pack_start(name_entry, False, False, 0)
        
        # Description
        desc_label = Gtk.Label("Description (optional):")
        desc_label.set_halign(Gtk.Align.START)
        content_area.pack_start(desc_label, False, False, 0)
        
        desc_scrolled = Gtk.ScrolledWindow()
        desc_scrolled.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        desc_scrolled.set_size_request(-1, 100)
        
        desc_textview = Gtk.TextView()
        desc_textview.set_wrap_mode(Gtk.WrapMode.WORD)
        desc_scrolled.add(desc_textview)
        content_area.pack_start(desc_scrolled, True, True, 0)
        
        # Template checkbox
        template_check = Gtk.CheckButton("Save as template for future use")
        content_area.pack_start(template_check, False, False, 0)
        
        # Notes
        notes_label = Gtk.Label("Notes (optional):")
        notes_label.set_halign(Gtk.Align.START)
        content_area.pack_start(notes_label, False, False, 0)
        
        notes_entry = Gtk.Entry()
        notes_entry.set_placeholder_text("Additional notes or comments...")
        content_area.pack_start(notes_entry, False, False, 0)
        
        dialog.show_all()
        
        # Handle response
        response = dialog.run()
        if response == Gtk.ResponseType.OK:
            name = name_entry.get_text().strip()
            
            # Get description
            desc_buffer = desc_textview.get_buffer()
            desc_start = desc_buffer.get_start_iter()
            desc_end = desc_buffer.get_end_iter()
            description = desc_buffer.get_text(desc_start, desc_end, False).strip()
            
            notes = notes_entry.get_text().strip()
            is_template = template_check.get_active()
            
            if name:
                self._save_current_mix_design(name, description, notes, is_template)
            else:
                self.main_window.update_status("Mix design name is required", "error", 3)
        
        dialog.destroy()
    '''
    
    def _show_mix_design_selection_dialog(self) -> None:
        """Show dialog to select and load a saved mix design."""
        # Create selection dialog
        dialog = Gtk.Dialog(
            title="Load Mix Design",
            transient_for=self.main_window,
            flags=0
        )
        dialog.add_buttons(
            "Cancel", Gtk.ResponseType.CANCEL,
            "Manage", Gtk.ResponseType.APPLY,
            "Load", Gtk.ResponseType.OK,
            "Delete", Gtk.ResponseType.REJECT
        )
        dialog.set_default_response(Gtk.ResponseType.OK)
        dialog.set_size_request(600, 400)
        
        # Create content
        content_area = dialog.get_content_area()
        content_area.set_spacing(10)
        content_area.set_margin_left(20)
        content_area.set_margin_right(20)
        content_area.set_margin_top(10)
        content_area.set_margin_bottom(10)
        
        # Search box
        search_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5)
        search_label = Gtk.Label("Search:")
        search_entry = Gtk.Entry()
        search_entry.set_placeholder_text("Search mix designs...")
        search_box.pack_start(search_label, False, False, 0)
        search_box.pack_start(search_entry, True, True, 0)
        content_area.pack_start(search_box, False, False, 0)
        
        # Mix design list
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        
        # Create list store: name, description, created_date, type, unique_id
        list_store = Gtk.ListStore(str, str, str, str, str)
        
        tree_view = Gtk.TreeView(model=list_store)
        
        # Name column
        name_renderer = Gtk.CellRendererText()
        name_column = Gtk.TreeViewColumn("Name", name_renderer, text=0)
        name_column.set_sort_column_id(0)
        tree_view.append_column(name_column)
        
        # Description column
        desc_renderer = Gtk.CellRendererText()
        desc_renderer.set_property("ellipsize", 3)  # ELLIPSIZE_END
        desc_column = Gtk.TreeViewColumn("Description", desc_renderer, text=1)
        desc_column.set_sort_column_id(1)
        tree_view.append_column(desc_column)
        
        # Created date column
        date_renderer = Gtk.CellRendererText()
        date_column = Gtk.TreeViewColumn("Created", date_renderer, text=2)
        date_column.set_sort_column_id(2)
        tree_view.append_column(date_column)
        
        # Type column (Mix Design vs Operation)
        type_renderer = Gtk.CellRendererText()
        type_column = Gtk.TreeViewColumn("Type", type_renderer, text=3)
        type_column.set_sort_column_id(3)
        tree_view.append_column(type_column)
        
        scrolled.add(tree_view)
        content_area.pack_start(scrolled, True, True, 0)
        
        # Info label
        info_label = Gtk.Label()
        info_label.set_halign(Gtk.Align.START)
        info_label.set_markup("<i>Select a saved mix design to load</i>")
        content_area.pack_start(info_label, False, False, 0)
        
        # Load mix designs (placeholder for now)
        self._populate_mix_design_list(list_store)
        
        dialog.show_all()
        
        # Handle response
        response = dialog.run()
        if response == Gtk.ResponseType.APPLY:
            # Open advanced management dialog
            dialog.destroy()
            self._show_mix_design_management_dialog()
            return
        elif response in [Gtk.ResponseType.OK, Gtk.ResponseType.REJECT]:
            selection = tree_view.get_selection()
            model, treeiter = selection.get_selected()
            
            if treeiter:
                unique_id = model[treeiter][4]
                item_name = model[treeiter][0]
                item_type = model[treeiter][3]
                
                if response == Gtk.ResponseType.OK:
                    # Load mix design (only mix designs are shown now)
                    if item_type == "Mix Design":
                        # Extract actual mix design ID
                        mix_id = int(unique_id.split("_")[-1])
                        self._load_mix_design(mix_id)
                        dialog.destroy()
                    else:
                        self.main_window.update_status("Unknown item type selected", "error", 3)
                elif response == Gtk.ResponseType.REJECT:
                    # Delete mix design (only mix designs are shown now)
                    if item_type == "Mix Design":
                        mix_id = int(unique_id.split("_")[-1])
                        delete_success = self._delete_mix_design(mix_id, item_name)
                        if delete_success:
                            # Refresh the list and keep dialog open
                            list_store.clear()
                            self._populate_mix_design_list(list_store)
                        # Don't destroy main dialog - let user continue or cancel
                        return
                    else:
                        self.main_window.update_status("Cannot delete this item type", "error", 3)
            else:
                self.main_window.update_status("Please select a mix design", "info", 3)
                dialog.destroy()
        else:
            dialog.destroy()
    
    def _populate_mix_design_list(self, list_store: Gtk.ListStore) -> None:
        """Populate the mix design list store with saved mix designs only."""
        try:
            list_store.clear()
            
            # Load saved mix designs from database
            from app.services.mix_design_service import MixDesignService
            mix_design_service = MixDesignService(self.service_container.database_service)
            mix_designs = mix_design_service.get_all()
            
            # Add saved mix designs to list store (sorted by updated date, newest first)
            for design in mix_designs:
                date_str = design.updated_at.strftime("%Y-%m-%d") if design.updated_at else "Unknown"
                
                list_store.append([
                    design.name,
                    design.description or "Auto-saved mix design", 
                    date_str,
                    "Mix Design",
                    f"mix_design_{design.id}"
                ])
                
        except Exception as e:
            self.logger.error(f"Failed to populate mix design list: {e}")
            # Add fallback message
            list_store.append([
                "Error loading mix designs",
                "Please check the console for details",
                "Unknown",
                "Error",
                "error_0"
            ])
                
        except Exception as e:
            self.logger.error(f"Error populating mix design list: {e}")
            # Note: Cannot call update_status here as main_window may not be available
    
    def _grading_points_for_storage(self, agg_type: str) -> Optional[List[List[float]]]:
        """Applied grading for 'fine' or 'coarse' as [[sieve_mm, % retained], ...], or None."""
        points = getattr(self, f'_{agg_type}_aggregate_grading_data', None)
        if not points:
            return None
        return [[float(size), float(value)] for size, value in points]

    def _restore_aggregate_grading(self, agg_type: str, mix_design_data: Dict[str, Any]) -> None:
        """Restore a loaded mix's grading for 'fine' or 'coarse' aggregate.

        Mixes saved from alpha-4.3 on carry the applied points; older mixes
        carry only a template name, so the points are read from that template.
        """
        template_name = mix_design_data.get(f'{agg_type}_aggregate_grading_template')
        points = mix_design_data.get(f'{agg_type}_aggregate_grading_data')
        try:
            if not points and template_name:
                from app.services.grading_service import GradingService
                grading_service = GradingService(self.service_container.database_service)
                template = grading_service.get_by_name(template_name)
                sieve_data = template.get_sieve_data() if template else None
                if sieve_data:
                    points = [[p['sieve_size'], p['percent_retained']] for p in sieve_data]
                else:
                    self.logger.warning(f"{agg_type.title()} aggregate grading template "
                                        f"'{template_name}' not found or has no data")
            if not points:
                return
            setattr(self, f'_{agg_type}_aggregate_grading_data',
                    [(float(size), float(value)) for size, value in points])
            setattr(self, f'_{agg_type}_aggregate_grading_template_name', template_name)
            button = getattr(self, f'{agg_type}_agg_grading_button', None)
            if button is not None:
                button.set_tooltip_text(
                    f"Grading template: {template_name} ({len(points)} points)" if template_name
                    else f"Grading curve set ({len(points)} points)")
            label = getattr(self, f'{agg_type}_grading_template_label', None)
            if label is not None:
                label.set_markup(
                    f'<span size="small" style="italic" color="green">Template: {template_name}</span>'
                    if template_name else '<span size="small" style="italic"></span>')
            self.logger.info(f"Restored {agg_type} aggregate grading: {len(points)} points"
                             + (f" (template {template_name})" if template_name else ""))
        except Exception as e:
            self.logger.error(f"Error restoring {agg_type} aggregate grading: {e}")

    def _extract_current_mix_design_data(self) -> Dict[str, Any]:
        """Extract current mix design data from UI controls."""
        try:
            # Extract component data
            components = []
            
            # Calculate total masses for fractions
            powder_mass = self._calculate_total_powder_mass()
            water_mass = self.water_content_spin.get_value()
            
            # Get aggregate masses
            fine_agg_mass = self.fine_agg_mass_spin.get_value()
            coarse_agg_mass = self.coarse_agg_mass_spin.get_value()
            
            # Calculate total concrete mass (including water) for Type 3 mass fraction calculation
            total_concrete_mass = powder_mass + fine_agg_mass + coarse_agg_mass + water_mass
            
            # Keep solid mass for legacy compatibility (genmic calculations)
            total_solid_mass = powder_mass + fine_agg_mass + coarse_agg_mass
            
            for row in self.component_rows:
                material_selector = row.get('material_selector')
                if material_selector:
                    material_name = material_selector.get_selected_material_name()
                    material_id = material_selector.get_selected_material_id()
                    material_type = 'thames_material'  # All THAMES materials are treated as powder
                    mass_kg = row['mass_spin'].get_value()

                    if material_name and mass_kg > 0:
                        # Get specific gravity from material_selector's sg_label
                        specific_gravity = 3.15  # Default
                        try:
                            sg_text = row['material_selector'].sg_label.get_text()
                            # Handle "SG: X.XXX" format
                            if sg_text.startswith("SG:"):
                                sg_text = sg_text.replace("SG:", "").strip()
                            if sg_text and sg_text != "—":
                                specific_gravity = float(sg_text)
                        except (ValueError, TypeError):
                            self.logger.warning(f"Could not parse specific gravity for {material_name}")

                        # Calculate Type 3 mass fractions using total_concrete_mass (including water)
                        mass_fraction = mass_kg / total_concrete_mass if total_concrete_mass > 0 else 0.0
                        self.logger.info(f"VALIDATION DEBUG: {material_name} - mass_kg={mass_kg}, total_concrete_mass={total_concrete_mass}, mass_fraction={mass_fraction}")

                        # Simple volume fraction calculation (more accurate calculation done in service)
                        volume_fraction = mass_fraction / specific_gravity

                        component_data = {
                            'material_id': material_id,
                            'material_name': material_name,
                            'material_type': material_type,
                            'mass_fraction': mass_fraction,
                            'volume_fraction': volume_fraction,
                            'specific_gravity': specific_gravity
                        }
                        components.append(component_data)
            
            # Add aggregate components if they exist
            fine_agg_name = self.fine_agg_combo.get_active_id()
            if fine_agg_name and fine_agg_name != "" and fine_agg_mass > 0:
                fine_agg_mass_fraction = fine_agg_mass / total_concrete_mass if total_concrete_mass > 0 else 0.0
                self.logger.info(f"VALIDATION DEBUG: {fine_agg_name} - mass_kg={fine_agg_mass}, total_concrete_mass={total_concrete_mass}, mass_fraction={fine_agg_mass_fraction}")
                
                fine_agg_data = {
                    'material_name': fine_agg_name,
                    'material_type': 'aggregate',
                    'mass_fraction': fine_agg_mass_fraction,
                    'volume_fraction': fine_agg_mass_fraction / 2.65,  # Default aggregate SG
                    'specific_gravity': 2.65
                }
                
                # Add grading data if available
                if hasattr(self, '_fine_aggregate_grading_data') and self._fine_aggregate_grading_data:
                    fine_agg_data['grading_data'] = self._fine_aggregate_grading_data
                # Add grading template name if available
                self.logger.info(f"🔍 DEBUG: Fine template check - hasattr: {hasattr(self, '_fine_aggregate_grading_template_name')}, value: {getattr(self, '_fine_aggregate_grading_template_name', 'NOT_SET')}")
                if hasattr(self, '_fine_aggregate_grading_template_name') and self._fine_aggregate_grading_template_name:
                    fine_agg_data['grading_template'] = self._fine_aggregate_grading_template_name
                    self.logger.info(f"🔍 DEBUG: Set fine template: {self._fine_aggregate_grading_template_name}")
                    
                components.append(fine_agg_data)
            
            coarse_agg_name = self.coarse_agg_combo.get_active_id()
            if coarse_agg_name and coarse_agg_name != "" and coarse_agg_mass > 0:
                coarse_agg_mass_fraction = coarse_agg_mass / total_concrete_mass if total_concrete_mass > 0 else 0.0
                self.logger.info(f"VALIDATION DEBUG: {coarse_agg_name} - mass_kg={coarse_agg_mass}, total_concrete_mass={total_concrete_mass}, mass_fraction={coarse_agg_mass_fraction}")
                
                coarse_agg_data = {
                    'material_name': coarse_agg_name,
                    'material_type': 'aggregate',
                    'mass_fraction': coarse_agg_mass_fraction,
                    'volume_fraction': coarse_agg_mass_fraction / 2.65,  # Default aggregate SG
                    'specific_gravity': 2.65
                }
                
                # Add grading data if available
                if hasattr(self, '_coarse_aggregate_grading_data') and self._coarse_aggregate_grading_data:
                    coarse_agg_data['grading_data'] = self._coarse_aggregate_grading_data
                # Add grading template name if available
                self.logger.info(f"🔍 DEBUG: Coarse template check - hasattr: {hasattr(self, '_coarse_aggregate_grading_template_name')}, value: {getattr(self, '_coarse_aggregate_grading_template_name', 'NOT_SET')}")
                if hasattr(self, '_coarse_aggregate_grading_template_name') and self._coarse_aggregate_grading_template_name:
                    coarse_agg_data['grading_template'] = self._coarse_aggregate_grading_template_name
                    self.logger.info(f"🔍 DEBUG: Set coarse template: {self._coarse_aggregate_grading_template_name}")
                    
                components.append(coarse_agg_data)
            
            # Add water component - water fraction relative to total concrete mass (Type 3)
            if water_mass > 0:
                water_mass_fraction = water_mass / total_concrete_mass if total_concrete_mass > 0 else 0.0
                self.logger.info(f"VALIDATION DEBUG: Water - mass_kg={water_mass}, total_concrete_mass={total_concrete_mass}, mass_fraction={water_mass_fraction}")
                components.append({
                    'material_name': 'Water',
                    'material_type': 'water',
                    'mass_fraction': water_mass_fraction,
                    'volume_fraction': water_mass_fraction / 1.0,  # Water SG = 1.0
                    'specific_gravity': 1.0
                })
            
            # Calculate properties using existing methods
            volumes = self._calculate_volumes_from_masses()
            
            calculated_properties = {
                'paste_volume_fraction': 1.0,  # Paste-only simulation
                'powder_volume_fraction': volumes.get('powder_volume', 0.0) / volumes.get('paste_volume', 1.0) if volumes.get('paste_volume', 0) > 0 else 0.0,
                'aggregate_volume_fraction': 0.0,  # Paste-only
                'binder_content': powder_mass,
                'water_content': water_mass
            }
            
            # Get ALL current UI values with debug logging
            cement_shape = self.cement_shape_combo.get_active_id() or "spherical"
            fine_agg_shape = self.fine_agg_shape_combo.get_active_id() or "spherical"
            coarse_agg_shape = self.coarse_agg_shape_combo.get_active_id() or "spherical"
            random_seed = int(self.random_seed_spin.get_value())
            
            # System size parameters (individual X, Y, Z)
            system_size_x = int(self.system_size_x_spin.get_value())
            system_size_y = int(self.system_size_y_spin.get_value())
            system_size_z = int(self.system_size_z_spin.get_value())
            
            # Resolution parameter
            resolution = self.resolution_spin.get_value()
            
            # Flocculation parameters
            flocculation_enabled = self.flocculation_check.get_active()
            flocculation_degree = self.flocculation_spin.get_value()
            
            # Dispersion parameter
            dispersion_factor = int(self.dispersion_factor_spin.get_value())
            
            # Auto-calculation setting
            auto_calc_enabled = self.auto_calc_switch.get_active()
            
            # Fine aggregate parameters
            fine_agg_name = self.fine_agg_combo.get_active_id()
            fine_agg_mass = self.fine_agg_mass_spin.get_value()
            
            # Coarse aggregate parameters
            coarse_agg_name = self.coarse_agg_combo.get_active_id()
            coarse_agg_mass = self.coarse_agg_mass_spin.get_value()
            
            # Debug logging for troubleshooting
            self.logger.info(f"SAVE DEBUG - System size: X={system_size_x}, Y={system_size_y}, Z={system_size_z}")
            self.logger.info(f"SAVE DEBUG - Resolution: {resolution}")
            self.logger.info(f"SAVE DEBUG - Cement shape: '{cement_shape}'")
            self.logger.info(f"SAVE DEBUG - Fine agg shape: '{fine_agg_shape}'")
            self.logger.info(f"SAVE DEBUG - Coarse agg shape: '{coarse_agg_shape}'")
            self.logger.info(f"SAVE DEBUG - Random seed: {random_seed}")
            self.logger.info(f"SAVE DEBUG - Flocculation: enabled={flocculation_enabled}, degree={flocculation_degree}")
            self.logger.info(f"SAVE DEBUG - Dispersion factor: {dispersion_factor}")
            self.logger.info(f"SAVE DEBUG - Auto calc: {auto_calc_enabled}")
            self.logger.info(f"SAVE DEBUG - Fine agg: name={fine_agg_name}, mass={fine_agg_mass}")
            self.logger.info(f"SAVE DEBUG - Coarse agg: name={coarse_agg_name}, mass={coarse_agg_mass}")
            self.logger.info(f"SAVE DEBUG - Components count: {len(components)}")
            
            # Return COMPLETE mix design data with ALL UI parameters
            return {
                'water_binder_ratio': self.wb_ratio_spin.get_value(),
                'total_water_content': water_mass,
                'air_content': self.micro_air_content_spin.get_value() * 100.0,  # Convert to percentage
                'water_volume_fraction': water_mass_fraction / 1.0 if water_mass_fraction else 0.0,
                'air_volume_fraction': self.micro_air_content_spin.get_value(),
                
                # System size parameters (individual X, Y, Z dimensions)
                'system_size_x': system_size_x,
                'system_size_y': system_size_y,
                'system_size_z': system_size_z,
                'system_size': system_size_x,  # Keep for backward compatibility
                
                # Resolution parameter
                'resolution': resolution,
                
                # Random seed
                'random_seed': random_seed,
                
                # Shape set parameters
                'cement_shape_set': cement_shape,
                'fine_aggregate_shape_set': fine_agg_shape,
                'coarse_aggregate_shape_set': coarse_agg_shape,
                'aggregate_shape_set': fine_agg_shape,  # Keep for backward compatibility
                
                # Flocculation parameters
                'flocculation_enabled': flocculation_enabled,
                'flocculation_degree': flocculation_degree,
                
                # Dispersion parameters
                'dispersion_factor': dispersion_factor,
                
                # Auto-calculation setting
                'auto_calculation_enabled': auto_calc_enabled,
                
                # Fine aggregate parameters
                'fine_aggregate_name': fine_agg_name,
                'fine_aggregate_mass': fine_agg_mass,
                
                # Coarse aggregate parameters
                'coarse_aggregate_name': coarse_agg_name,
                'coarse_aggregate_mass': coarse_agg_mass,
                
                # Grading template associations
                'fine_aggregate_grading_template': getattr(self, '_fine_aggregate_grading_template_name', None),
                'coarse_aggregate_grading_template': getattr(self, '_coarse_aggregate_grading_template_name', None),
                'fine_aggregate_grading_data': self._grading_points_for_storage('fine'),
                'coarse_aggregate_grading_data': self._grading_points_for_storage('coarse'),
                
                # Component and properties data
                'components': components,
                'calculated_properties': calculated_properties
            }
            
        except Exception as e:
            self.logger.error(f"Error extracting mix design data: {e}")
            import traceback
            traceback.print_exc()
            raise
    
    def _calculate_water_volume_fraction(self) -> float:
        """Calculate water volume fraction for the current mix."""
        try:
            water_mass = self.water_content_spin.get_value()
            total_mass = self._calculate_total_mass()
            
            if total_mass > 0:
                water_mass_fraction = water_mass / total_mass
                # Water has specific gravity of 1.0
                return water_mass_fraction / 1.0
            return 0.0
        except Exception:
            return 0.0
    
    def _calculate_total_volume_per_unit_mass(self) -> float:
        """Calculate total volume per unit mass for volume fraction calculations."""
        try:
            total_volume = 0.0
            total_mass = 0.0

            # Add powder components
            for row in self.component_rows:
                material_selector = row.get('material_selector')
                if not material_selector:
                    continue

                mass_kg = row['mass_spin'].get_value()
                if mass_kg > 0:
                    # Get specific gravity from the material selector's SG label
                    specific_gravity = 3.15  # Default
                    try:
                        sg_text = material_selector.sg_label.get_text()
                        if sg_text and sg_text.startswith("SG: ") and sg_text != "SG: --":
                            specific_gravity = float(sg_text.replace("SG: ", ""))
                    except (ValueError, TypeError):
                        pass

                    total_volume += mass_kg / specific_gravity
                    total_mass += mass_kg

            # Add water (specific gravity = 1.0)
            water_mass = self.water_content_spin.get_value()
            total_volume += water_mass / 1.0
            total_mass += water_mass

            return total_volume / total_mass if total_mass > 0 else 0.0
        except Exception:
            return 0.0

    # Manual save method removed - auto-save handles all saving automatically
    '''
    def _save_current_mix_design(self, name: str, description: str, notes: str, is_template: bool) -> None:
        """Save the current mix design to database."""
        try:
            # Extract current mix design data
            mix_data = self._extract_current_mix_design_data()
            
            # Import mix design service and models
            from app.services.mix_design_service import MixDesignService
            from app.models.mix_design import MixDesignCreate, MixDesignComponentData, MixDesignPropertiesData
            
            mix_design_service = MixDesignService(self.service_container.database_service)
            
            # Check if name already exists
            existing_mix = mix_design_service.get_by_name(name)
            if existing_mix:
                # Show confirmation dialog
                confirm_dialog = Gtk.MessageDialog(
                    transient_for=self.main_window,
                    flags=0,
                    message_type=Gtk.MessageType.QUESTION,
                    buttons=Gtk.ButtonsType.YES_NO,
                    text=f"Mix design '{name}' already exists"
                )
                confirm_dialog.format_secondary_text(
                    "Do you want to replace the existing mix design? This action cannot be undone."
                )
                
                response = confirm_dialog.run()
                confirm_dialog.destroy()
                
                if response != Gtk.ResponseType.YES:
                    self.main_window.update_status("Save cancelled - mix design name already exists", "info", 3)
                    return
                
                # Delete existing mix design to replace it
                mix_design_service.delete_by_id(existing_mix.id)
                self.logger.info(f"Replaced existing mix design: {name} (ID: {existing_mix.id})")
            
            # Convert to Pydantic models
            components = [MixDesignComponentData(**comp) for comp in mix_data['components']]
            properties = MixDesignPropertiesData(**mix_data['calculated_properties']) if mix_data['calculated_properties'] else None
            
            # Create mix design with ALL fields
            create_data = MixDesignCreate(
                name=name,
                description=description,
                water_binder_ratio=mix_data['water_binder_ratio'],
                total_water_content=mix_data['total_water_content'],
                air_content=mix_data['air_content'],
                water_volume_fraction=mix_data['water_volume_fraction'],
                air_volume_fraction=mix_data['air_volume_fraction'],
                
                # System size parameters (individual X, Y, Z dimensions)
                system_size_x=mix_data['system_size_x'],
                system_size_y=mix_data['system_size_y'],
                system_size_z=mix_data['system_size_z'],
                system_size=mix_data['system_size'],  # Keep for backward compatibility
                
                # Resolution parameter
                resolution=mix_data['resolution'],
                
                # Random seed
                random_seed=mix_data['random_seed'],
                
                # Shape set parameters
                cement_shape_set=mix_data['cement_shape_set'],
                fine_aggregate_shape_set=mix_data['fine_aggregate_shape_set'],
                coarse_aggregate_shape_set=mix_data['coarse_aggregate_shape_set'],
                aggregate_shape_set=mix_data['aggregate_shape_set'],  # Keep for backward compatibility
                
                # Flocculation parameters
                flocculation_enabled=mix_data['flocculation_enabled'],
                flocculation_degree=mix_data['flocculation_degree'],
                
                # Dispersion parameters
                dispersion_factor=mix_data['dispersion_factor'],
                
                # Auto-calculation setting
                auto_calculation_enabled=mix_data['auto_calculation_enabled'],
                
                # Fine aggregate parameters
                fine_aggregate_name=mix_data['fine_aggregate_name'],
                fine_aggregate_mass=mix_data['fine_aggregate_mass'],
                
                # Coarse aggregate parameters
                coarse_aggregate_name=mix_data['coarse_aggregate_name'],
                coarse_aggregate_mass=mix_data['coarse_aggregate_mass'],
                
                # Grading: template names are labels; the points are what Elastic uses
                fine_aggregate_grading_template=mix_data.get('fine_aggregate_grading_template'),
                coarse_aggregate_grading_template=mix_data.get('coarse_aggregate_grading_template'),
                fine_aggregate_grading_data=mix_data.get('fine_aggregate_grading_data'),
                coarse_aggregate_grading_data=mix_data.get('coarse_aggregate_grading_data'),
                
                # Component and properties data
                components=components,
                calculated_properties=properties,
                notes=notes,
                is_template=is_template
            )
            
            # Save to database
            saved_mix = mix_design_service.create(create_data)
            
            # Show success message
            component_count = len(mix_data['components'])
            self.main_window.update_status(f"Mix design '{name}' saved successfully", "success", 3)
            self.logger.info(f"Saved mix design: {name} (ID: {saved_mix.id}, components: {component_count}, template: {is_template})")
            
        except Exception as e:
            self.logger.error(f"Error saving mix design: {e}")
            self.main_window.update_status(f"Error saving mix design: {e}", "error", 5)
    '''
    
    def _populate_ui_from_mix_design(self, mix_design_data: Dict[str, Any]) -> None:
        """Populate ALL UI controls from mix design data."""
        try:
            # Temporarily disable constraint checking during loading
            self._loading_in_progress = True
            
            # Clear existing components
            self._clear_mix_design()
            
            # Set basic parameters
            self.wb_ratio_spin.set_value(mix_design_data.get('water_binder_ratio', 0.40))
            self.water_content_spin.set_value(mix_design_data.get('total_water_content', 0.0))
            self.micro_air_content_spin.set_value(mix_design_data.get('air_volume_fraction', 0.0))
            
            # Set system size parameters (individual X, Y, Z dimensions)
            self.system_size_x_spin.set_value(mix_design_data.get('system_size_x', mix_design_data.get('system_size', 100)))
            self.system_size_y_spin.set_value(mix_design_data.get('system_size_y', mix_design_data.get('system_size', 100)))
            self.system_size_z_spin.set_value(mix_design_data.get('system_size_z', mix_design_data.get('system_size', 100)))
            
            # Set resolution parameter
            self.resolution_spin.set_value(mix_design_data.get('resolution', 1.0))
            
            # Set random seed
            random_seed_value = mix_design_data.get('random_seed', -1)
            self.logger.info(f"Setting random seed to: {random_seed_value}")
            self.random_seed_spin.set_value(random_seed_value)
            
            # Set flocculation parameters
            self.flocculation_check.set_active(mix_design_data.get('flocculation_enabled', False))
            self.flocculation_spin.set_value(mix_design_data.get('flocculation_degree', 0.0))
            
            # Set dispersion parameter
            self.dispersion_factor_spin.set_value(mix_design_data.get('dispersion_factor', 0))
            
            # Set auto-calculation setting
            self.auto_calc_switch.set_active(mix_design_data.get('auto_calculation_enabled', True))
            
            # Set fine aggregate parameters
            fine_agg_name = mix_design_data.get('fine_aggregate_name')
            if fine_agg_name:
                # Find and set fine aggregate selection
                fine_model = self.fine_agg_combo.get_model()
                for i in range(len(fine_model)):
                    if fine_model[i][0] == fine_agg_name:
                        self.fine_agg_combo.set_active(i)
                        break
            self.fine_agg_mass_spin.set_value(mix_design_data.get('fine_aggregate_mass', 0.0))
            
            # Set coarse aggregate parameters
            coarse_agg_name = mix_design_data.get('coarse_aggregate_name')
            if coarse_agg_name:
                # Find and set coarse aggregate selection
                coarse_model = self.coarse_agg_combo.get_model()
                for i in range(len(coarse_model)):
                    if coarse_model[i][0] == coarse_agg_name:
                        self.coarse_agg_combo.set_active(i)
                        break
            self.coarse_agg_mass_spin.set_value(mix_design_data.get('coarse_aggregate_mass', 0.0))
            
            # Set shape sets (support both new and legacy field names)
            cement_shape = mix_design_data.get('cement_shape_set', 'spherical')
            fine_agg_shape = mix_design_data.get('fine_aggregate_shape_set', mix_design_data.get('aggregate_shape_set', 'spherical'))
            coarse_agg_shape = mix_design_data.get('coarse_aggregate_shape_set', 'spherical')
            
            self.logger.info(f"DEBUG Shape Loading: cement={cement_shape}, fine={fine_agg_shape}, coarse={coarse_agg_shape}")
            
            try:
                self.logger.debug(f"DEBUG: Starting cement shape loading...")
                # Set shape combos using a simpler approach
                # Try to find the shape by iterating through combo items
                cement_found = False
                cement_count = self.cement_shape_combo.get_model().iter_n_children(None)
                self.logger.debug(f"DEBUG: Cement combo has {cement_count} items")
                for i in range(cement_count):
                    self.cement_shape_combo.set_active(i)
                    active_id = self.cement_shape_combo.get_active_id()
                    self.logger.debug(f"DEBUG: Cement index {i}: active_id='{active_id}'")
                    if active_id == cement_shape:
                        cement_found = True
                        self.logger.debug(f"DEBUG: Set cement shape to index {i} for shape '{cement_shape}'")
                        break
                if not cement_found:
                    self.logger.warning(f"DEBUG: Could not find cement shape '{cement_shape}' in combo box")
                    self.cement_shape_combo.set_active(0)  # Default to first item
                self.logger.debug(f"DEBUG: Completed cement shape loading")
            except Exception as e:
                self.logger.error(f"DEBUG: Error in cement shape loading: {e}")
                import traceback
                self.logger.error(f"DEBUG: Traceback: {traceback.format_exc()}")
            
            # Set fine aggregate shape using simpler approach
            fine_found = False
            for i in range(self.fine_agg_shape_combo.get_model().iter_n_children(None)):
                self.fine_agg_shape_combo.set_active(i)
                if self.fine_agg_shape_combo.get_active_id() == fine_agg_shape:
                    fine_found = True
                    self.logger.debug(f"DEBUG: Set fine agg shape to index {i} for shape '{fine_agg_shape}'")
                    break
            if not fine_found:
                self.logger.warning(f"DEBUG: Could not find fine agg shape '{fine_agg_shape}' in combo box")
                self.fine_agg_shape_combo.set_active(0)  # Default to first item
            
            # Set coarse aggregate shape using simpler approach
            coarse_found = False
            for i in range(self.coarse_agg_shape_combo.get_model().iter_n_children(None)):
                self.coarse_agg_shape_combo.set_active(i)
                if self.coarse_agg_shape_combo.get_active_id() == coarse_agg_shape:
                    coarse_found = True
                    self.logger.debug(f"DEBUG: Set coarse agg shape to index {i} for shape '{coarse_agg_shape}'")
                    break
            if not coarse_found:
                self.logger.warning(f"DEBUG: Could not find coarse agg shape '{coarse_agg_shape}' in combo box")
                self.coarse_agg_shape_combo.set_active(0)  # Default to first item
            
            # Calculate total mass for component mass calculations
            total_water_content = mix_design_data.get('total_water_content', 0.0)
            wb_ratio = mix_design_data.get('water_binder_ratio', 0.40)
            
            # For loading saved data, calculate total solid mass from stored component mass fractions
            # This preserves the original scaling when the mix was created
            components = mix_design_data.get('components', [])
            total_solid_mass_fractions = 0.0
            water_mass_fraction = 0.0
            
            for comp in components:
                mass_frac = comp.get('mass_fraction', 0.0)
                if comp.get('material_type', '').lower() == 'water':
                    water_mass_fraction = mass_frac
                else:
                    total_solid_mass_fractions += mass_frac
            
            # Check if we have water reference mass for exact reconstruction
            water_reference_mass = mix_design_data.get('water_reference_mass')
            if water_reference_mass and water_mass_fraction > 0:
                # Calculate exact total mass from stored water reference
                total_mass = water_reference_mass / water_mass_fraction
                total_powder_mass = total_mass - water_reference_mass
                self.logger.debug(f"DEBUG: Using water reference mass {water_reference_mass} kg, calculated total_mass={total_mass}, total_powder_mass={total_powder_mass}")
                # Set water content to exact reference value
                self.water_content_spin.set_value(water_reference_mass)
            else:
                # Fallback to old calculation method for mixes without reference mass (backward compatibility)
                if water_mass_fraction > 0:
                    total_powder_mass = total_water_content * total_solid_mass_fractions / water_mass_fraction
                    self.logger.debug(f"DEBUG: Fallback calculation - total_powder_mass={total_powder_mass} from water_content={total_water_content}")
                else:
                    total_powder_mass = total_water_content / wb_ratio if wb_ratio > 0 else 0.0
                    self.logger.debug(f"DEBUG: W/B ratio fallback - total_powder_mass={total_powder_mass}")
            
            # For exact mass reconstruction, use water reference mass instead of stored field
            if water_reference_mass:
                total_mass = total_powder_mass + water_reference_mass
            else:
                total_mass = total_powder_mass + total_water_content
            
            # Process components for UI (skip water - it's handled separately)
            self.logger.info(f"Loading {len(components)} components from mix design: {components}")
            
            for i, comp_data in enumerate(components):
                self.logger.info(f"Processing component {i+1}/{len(components)}: {comp_data}")
                
                # Skip water component - it's set by water_content_spin (case-insensitive check)
                if comp_data.get('material_type', '').lower() == 'water':
                    self.logger.info("Skipping water component")
                    continue
                
                # Handle aggregate components - extract grading data and skip UI creation
                if comp_data.get('material_type', '').lower() == 'aggregate':
                    agg_name = comp_data.get('material_name', '')
                    self.logger.info(f"Processing aggregate component: {agg_name}")
                    
                    # Extract grading data if present
                    grading_data = comp_data.get('grading_data')
                    grading_template = comp_data.get('grading_template')
                    if grading_data:
                        # Determine if this is fine or coarse aggregate
                        if 'fine' in agg_name.lower():
                            self._fine_aggregate_grading_data = grading_data
                            if grading_template:
                                self._fine_aggregate_grading_template_name = grading_template
                            if hasattr(self, 'fine_agg_grading_button'):
                                tooltip_text = f"Grading template: {grading_template} ({len(grading_data)} points)" if grading_template else f"Grading curve set ({len(grading_data)} points)"
                                self.fine_agg_grading_button.set_tooltip_text(tooltip_text)
                            # Update the template label
                            if hasattr(self, 'fine_grading_template_label'):
                                if grading_template:
                                    self.fine_grading_template_label.set_markup(f'<span size="small" style="italic" color="green">Template: {grading_template}</span>')
                                else:
                                    self.fine_grading_template_label.set_markup('<span size="small" style="italic"></span>')
                            self.logger.info(f"Loaded fine aggregate grading data: {len(grading_data)} points" + (f" from template: {grading_template}" if grading_template else ""))
                        elif 'coarse' in agg_name.lower():
                            self._coarse_aggregate_grading_data = grading_data
                            if grading_template:
                                self._coarse_aggregate_grading_template_name = grading_template
                            if hasattr(self, 'coarse_agg_grading_button'):
                                tooltip_text = f"Grading template: {grading_template} ({len(grading_data)} points)" if grading_template else f"Grading curve set ({len(grading_data)} points)"
                                self.coarse_agg_grading_button.set_tooltip_text(tooltip_text)
                            # Update the template label
                            if hasattr(self, 'coarse_grading_template_label'):
                                if grading_template:
                                    self.coarse_grading_template_label.set_markup(f'<span size="small" style="italic" color="green">Template: {grading_template}</span>')
                                else:
                                    self.coarse_grading_template_label.set_markup('<span size="small" style="italic"></span>')
                            self.logger.info(f"Loaded coarse aggregate grading data: {len(grading_data)} points" + (f" from template: {grading_template}" if grading_template else ""))
                    
                    continue
                    
                # Add new component row
                self.logger.info(f"Adding component row {i+1}...")
                row_data = self._create_component_row()
                self.component_rows.append(row_data)
                self.components_box.pack_start(row_data['box'], False, False, 0)
                self.components_box.show_all()

                # Get the last added row
                if self.component_rows:
                    row = self.component_rows[-1]
                    self.logger.info(f"Setting up component row with {len(self.component_rows)} total rows")

                    material_name = comp_data.get('material_name', '')
                    material_id = comp_data.get('material_id')

                    # THAMES: Use material_selector to set the material
                    material_selector = row.get('material_selector')
                    if material_selector and material_name:
                        self.logger.info(f"Setting material via MaterialSelector: {material_name}")
                        # Try to set by ID first (more reliable), then by name
                        if material_id:
                            material_selector.set_material_by_id(material_id)
                        else:
                            material_selector.set_material_by_name(material_name)

                        # Store material_id in row_data for later use
                        row['material_id'] = material_selector.get_selected_material_id()
                        self.logger.info(f"Material set: {material_name} (ID: {row['material_id']})")

                    # Calculate mass from mass fraction (Type 3: use total_mass including water)
                    # Mass fractions in database are Type 3: all components including water sum to 1.0
                    mass_fraction = comp_data.get('mass_fraction', 0.0)
                    component_mass = mass_fraction * total_mass
                    self.logger.info(f"Setting component mass: {component_mass} kg (from fraction {mass_fraction} * total mass {total_mass})")

                    # Set mass
                    row['mass_spin'].set_value(component_mass)

                    self.logger.info(f"Component row setup complete")
            
            # Skip calculation during loading to prevent phantom components
            # The calculation will be triggered naturally when loading flag is cleared
            
            # Update mix name if available (from database)
            if hasattr(self, 'mix_name_entry'):
                # Don't overwrite current mix name - user might be editing
                pass
            
            self.logger.info(f"Populated UI with mix design data ({len(components)} components)")
            
            # Log successful component loading for debugging
            loaded_components = [comp.get('material_name', 'Unknown') for comp in components if comp.get('material_type') != 'water']
            if loaded_components:
                self.logger.info(f"Loaded components: {', '.join(loaded_components)}")
            
            # Restore the applied aggregate gradings (points first, template for older mixes)
            for agg_type in ('fine', 'coarse'):
                self._restore_aggregate_grading(agg_type, mix_design_data)
            
        except Exception as e:
            self.logger.error(f"Error populating UI from mix design: {e}")
            import traceback
            traceback.print_exc()
            raise
        finally:
            # Always clear the loading flag
            self._loading_in_progress = False
            self.logger.info("Loading completed - constraint checking re-enabled")
            # Reconcile aggregate-field sensitivity once everything is loaded.
            # Any orphan metadata (mass=0 with combo/template set) is cleared here.
            self._apply_aggregate_gating()

    def _load_mix_design(self, mix_id: int) -> None:
        """Load a mix design from database."""
        try:
            # Import mix design service
            from app.services.mix_design_service import MixDesignService
            
            mix_design_service = MixDesignService(self.service_container.database_service)
            mix_design = mix_design_service.get_by_id(mix_id)
            
            if not mix_design:
                raise ValueError(f"Mix design with ID {mix_id} not found")
            
            # Convert to dictionary format for UI population with ALL fields
            mix_data = {
                'water_binder_ratio': mix_design.water_binder_ratio,
                'total_water_content': mix_design.total_water_content,
                'air_content': mix_design.air_content,
                'air_volume_fraction': mix_design.air_volume_fraction,
                
                # System size parameters (individual X, Y, Z dimensions)
                'system_size_x': getattr(mix_design, 'system_size_x', mix_design.system_size),
                'system_size_y': getattr(mix_design, 'system_size_y', mix_design.system_size),
                'system_size_z': getattr(mix_design, 'system_size_z', mix_design.system_size),
                'system_size': mix_design.system_size,  # Keep for backward compatibility
                
                # Resolution parameter
                'resolution': getattr(mix_design, 'resolution', 1.0),
                
                # Random seed
                'random_seed': mix_design.random_seed,
                
                # Shape set parameters
                'cement_shape_set': mix_design.cement_shape_set,
                'fine_aggregate_shape_set': getattr(mix_design, 'fine_aggregate_shape_set', mix_design.aggregate_shape_set),
                'coarse_aggregate_shape_set': getattr(mix_design, 'coarse_aggregate_shape_set', 'spherical'),
                'aggregate_shape_set': mix_design.aggregate_shape_set,  # Keep for backward compatibility
                
                # Flocculation parameters
                'flocculation_enabled': getattr(mix_design, 'flocculation_enabled', False),
                'flocculation_degree': getattr(mix_design, 'flocculation_degree', 0.0),
                
                # Dispersion parameters
                'dispersion_factor': getattr(mix_design, 'dispersion_factor', 0),
                
                # Auto-calculation setting
                'auto_calculation_enabled': getattr(mix_design, 'auto_calculation_enabled', True),
                
                # Fine aggregate parameters
                'fine_aggregate_name': getattr(mix_design, 'fine_aggregate_name', None),
                'fine_aggregate_mass': getattr(mix_design, 'fine_aggregate_mass', 0.0),
                
                # Coarse aggregate parameters
                'coarse_aggregate_name': getattr(mix_design, 'coarse_aggregate_name', None),
                'coarse_aggregate_mass': getattr(mix_design, 'coarse_aggregate_mass', 0.0),
                
                # Grading template associations
                'fine_aggregate_grading_template': getattr(mix_design, 'fine_aggregate_grading_template', None),
                'coarse_aggregate_grading_template': getattr(mix_design, 'coarse_aggregate_grading_template', None),
                'fine_aggregate_grading_data': getattr(mix_design, 'fine_aggregate_grading_data', None),
                'coarse_aggregate_grading_data': getattr(mix_design, 'coarse_aggregate_grading_data', None),
                
                # Component and properties data
                'components': mix_design.components,
                'calculated_properties': mix_design.calculated_properties,
                
                # Water reference mass for exact reconstruction  
                'water_reference_mass': mix_design.water_reference_mass
            }
            
            # Populate UI
            self._populate_ui_from_mix_design(mix_data)

            # IMPORTANT: Recalculate volume fractions with the updated equation
            # This ensures loaded mix designs use the correct volume fraction calculation
            self._recalculate_volume_fractions_after_load(mix_design)

            # Set mix name with "_copy" suffix
            copy_name = f"{mix_design.name}_copy"
            self.mix_name_entry.set_text(copy_name)
            
            self.main_window.update_status(f"Loaded mix design '{mix_design.name}' successfully", "success", 3)
            self.logger.info(f"Loaded mix design: {mix_design.name} (ID: {mix_id})")
            
        except Exception as e:
            self.logger.error(f"Error loading mix design: {e}")
            self.main_window.update_status(f"Error loading mix design: {e}", "error", 5)

    def _recalculate_volume_fractions_after_load(self, mix_design) -> None:
        """
        Recalculate volume fractions using the updated equation after loading a mix design.
        This ensures that old mix designs use the corrected volume fraction calculation.
        """
        try:
            # Get current mix service to use updated calculation
            from app.services.mix_service import MixService
            mix_service = MixService(self.service_container.database_service)

            # Recalculate volume fractions using the updated equation
            mix_service._calculate_volume_fractions(mix_design)

            # Update UI with recalculated values
            self._update_ui_with_recalculated_fractions(mix_design)

            self.logger.info("Recalculated volume fractions with updated equation")

        except Exception as e:
            self.logger.error(f"Error recalculating volume fractions: {e}")

    def _update_ui_with_recalculated_fractions(self, mix_design) -> None:
        """Update UI elements that display volume fractions with recalculated values."""
        try:
            # Update any UI elements that show volume fractions
            # This might include status labels, property displays, etc.

            # Log the recalculated values for verification
            for component in mix_design.components:
                if hasattr(component, 'material_type') and component.material_type.name == 'AGGREGATE':
                    self.logger.info(f"Recalculated {component.material_name} volume fraction: {component.volume_fraction:.6f}")

            # Trigger any UI updates that depend on volume fractions
            self._update_calculated_properties()

        except Exception as e:
            self.logger.error(f"Error updating UI with recalculated fractions: {e}")
    
    
    def _generate_unique_mix_name(self, base_name: str, existing_designs: List) -> str:
        """Generate a unique mix design name by appending a counter if needed."""
        # Check if base name is already unique
        existing_names = {design.name for design in existing_designs}
        if base_name not in existing_names:
            return base_name
        
        # Generate unique name with counter
        counter = 1
        while True:
            candidate_name = f"{base_name}_v{counter}"
            if candidate_name not in existing_names:
                return candidate_name
            counter += 1
            # Safety check to avoid infinite loop
            if counter > 999:
                import time
                timestamp = int(time.time())
                return f"{base_name}_{timestamp}"
    
    def _auto_save_mix_design_before_generation(self) -> int:
        """
        Auto-save the current mix design before generating microstructure.
        Automatically generates unique name to prevent overwriting existing designs.
        Returns the saved mix design ID. Raises an exception whose text can be
        shown to the user if the design cannot be saved.
        """
        from pydantic import ValidationError
        try:
            # Get the current mix name
            base_mix_name = self._safe_mix_name(self.mix_name_entry.get_text())
            if not base_mix_name:
                raise ValueError("Mix name is required")
            
            # Get all existing designs to check for conflicts
            from app.services.mix_design_service import MixDesignService
            mix_design_service = MixDesignService(self.service_container.database_service)
            existing_designs = mix_design_service.get_all()
            
            # Generate mix design name with _MixDesign suffix for clear separation
            mix_design_name = f"{base_mix_name}_MixDesign"
            unique_mix_name = self._generate_unique_mix_name(mix_design_name, existing_designs)
            
            # Log the mix design name being saved (but keep operation name in UI unchanged)
            if unique_mix_name != mix_design_name:
                self.logger.info(f"Auto-generated unique mix design name: '{mix_design_name}' -> '{unique_mix_name}'")
                self.main_window.update_status(f"Saving mix design as '{unique_mix_name}' for reuse", "info", 2)
            else:
                self.main_window.update_status(f"Saving mix design as '{unique_mix_name}' for reuse", "info", 2)
            
            # Get current mix design data
            self.logger.info(f"🚨 DEBUG: Extracting current mix design data...")
            mix_design_data = self._extract_current_mix_design_data()
            self.logger.info(f"🚨 DEBUG: Extracted data keys: {list(mix_design_data.keys()) if mix_design_data else 'None'}")
            if mix_design_data:
                self.logger.info(f"🚨 DEBUG: Components count: {len(mix_design_data.get('components', []))}")
                self.logger.info(f"🚨 DEBUG: Water-binder ratio: {mix_design_data.get('water_binder_ratio', 'Missing')}")
            
            # Convert components to proper Pydantic models
            from app.models.mix_design import MixDesignCreate, MixDesignComponentData, MixDesignPropertiesData
            
            # Convert component dictionaries to MixDesignComponentData objects
            component_objects = []
            for comp_dict in mix_design_data.get('components', []):
                # Get material_id - required for THAMES materials
                material_id = comp_dict.get('material_id')
                if material_id is None:
                    # Try to look up material by name if ID not provided
                    material_name = comp_dict.get('material_name')
                    if material_name and hasattr(self, 'material_service'):
                        material = self.material_service.get_by_name(material_name)
                        if material:
                            material_id = material.id
                    if material_id is None:
                        self.logger.warning(f"Skipping component without material_id: {comp_dict.get('material_name')}")
                        continue

                try:
                    component_objects.append(MixDesignComponentData(
                        material_id=material_id,
                        material_name=comp_dict['material_name'],
                        mass_fraction=comp_dict['mass_fraction'],
                        volume_fraction=comp_dict['volume_fraction'],
                        specific_gravity=comp_dict['specific_gravity'],
                        grading_data=comp_dict.get('grading_data'),
                        grading_template=comp_dict.get('grading_template')
                    ))
                except ValidationError as e:
                    # Say which material: the error itself only names the field
                    raise ValueError("\n".join(
                        f"{comp_dict.get('material_name')}: {line}"
                        for line in self._describe_validation_error(e).splitlines())) from e
            
            # Convert properties to Pydantic model if present
            properties = None
            if mix_design_data.get('calculated_properties'):
                properties = MixDesignPropertiesData(**mix_design_data['calculated_properties'])
            
            # Capture water reference mass for exact mass reconstruction
            water_reference_mass = self.water_content_spin.get_value()
            
            # Create MixDesignCreate object with the converted data
            create_data = MixDesignCreate(
                name=unique_mix_name,
                description="Auto-saved before microstructure generation",
                components=component_objects,
                calculated_properties=properties,
                # All other fields from the extracted data
                water_binder_ratio=mix_design_data['water_binder_ratio'],
                total_water_content=mix_design_data['total_water_content'],
                air_content=mix_design_data['air_content'],
                water_volume_fraction=mix_design_data['water_volume_fraction'],
                air_volume_fraction=mix_design_data['air_volume_fraction'],
                system_size_x=mix_design_data['system_size_x'],
                system_size_y=mix_design_data['system_size_y'],
                system_size_z=mix_design_data['system_size_z'],
                system_size=mix_design_data['system_size'],
                resolution=mix_design_data['resolution'],
                random_seed=mix_design_data['random_seed'],
                cement_shape_set=mix_design_data['cement_shape_set'],
                fine_aggregate_shape_set=mix_design_data['fine_aggregate_shape_set'],
                coarse_aggregate_shape_set=mix_design_data['coarse_aggregate_shape_set'],
                aggregate_shape_set=mix_design_data['aggregate_shape_set'],
                flocculation_enabled=mix_design_data['flocculation_enabled'],
                flocculation_degree=mix_design_data['flocculation_degree'],
                dispersion_factor=mix_design_data['dispersion_factor'],
                auto_calculation_enabled=mix_design_data['auto_calculation_enabled'],
                fine_aggregate_name=mix_design_data['fine_aggregate_name'],
                fine_aggregate_mass=mix_design_data['fine_aggregate_mass'],
                coarse_aggregate_name=mix_design_data['coarse_aggregate_name'],
                coarse_aggregate_mass=mix_design_data['coarse_aggregate_mass'],
                # Grading template associations
                fine_aggregate_grading_template=mix_design_data['fine_aggregate_grading_template'],
                coarse_aggregate_grading_template=mix_design_data['coarse_aggregate_grading_template'],
                fine_aggregate_grading_data=mix_design_data.get('fine_aggregate_grading_data'),
                coarse_aggregate_grading_data=mix_design_data.get('coarse_aggregate_grading_data'),
                water_reference_mass=water_reference_mass
            )
            
            # Create new mix design (we know the name is unique now)
            self.logger.info(f"📊 Auto-saving new mix design: {unique_mix_name}")
            self.logger.info(f"🚨 DEBUG: About to call mix_design_service.create()")
            self.logger.info(f"🚨 DEBUG: create_data.name = {create_data.name}")
            self.logger.info(f"🚨 DEBUG: create_data.components count = {len(create_data.components)}")
            self.logger.info(f"🚨 DEBUG: create_data.fine_aggregate_grading_template = {create_data.fine_aggregate_grading_template}")
            self.logger.info(f"🚨 DEBUG: create_data.coarse_aggregate_grading_template = {create_data.coarse_aggregate_grading_template}")
            
            new_design = mix_design_service.create(create_data)
            self.logger.info(f"🚨 DEBUG: mix_design_service.create() completed successfully")
            self.logger.info(f"✅ Auto-save successful: {unique_mix_name} (ID: {new_design.id})")
            return new_design.id
            
        except ValidationError as e:
            raise ValueError(self._describe_validation_error(e)) from e
    
    def _update_mix_design_file_paths(self, mix_name: str, output_dir: str, output_files: List[str]) -> None:
        """Update the mix design with generated microstructure file paths."""
        try:
            from app.services.mix_design_service import MixDesignService
            from datetime import datetime
            
            mix_design_service = MixDesignService(self.service_container.database_service)
            
            # Find the mix design by name
            existing_designs = mix_design_service.get_all()
            mix_design = None
            for design in existing_designs:
                if design.name == mix_name:
                    mix_design = design
                    break
            
            if not mix_design:
                self.logger.warning(f"Mix design '{mix_name}' not found for file path update")
                return
            
            # Find the .img and .pimg files
            img_file = None
            pimg_file = None
            for file_path in output_files:
                filename = os.path.basename(file_path)
                if filename.endswith('.img') and not filename.endswith('.pimg'):
                    img_file = file_path
                elif filename.endswith('.pimg'):
                    pimg_file = file_path
            
            # Update the mix design with file paths
            update_data = {
                'output_directory': output_dir,
                'generation_completed_at': datetime.utcnow()
            }
            
            if img_file:
                update_data['microstructure_img_path'] = img_file
            if pimg_file:
                update_data['microstructure_pimg_path'] = pimg_file
            
            # Update the mix design
            mix_design_service.update(mix_design.id, **update_data)
            self.logger.info(f"Updated mix design '{mix_name}' with file paths: img={img_file}, pimg={pimg_file}")
            
        except Exception as e:
            self.logger.error(f"Error updating mix design file paths: {e}")
    
    def _delete_mix_design(self, mix_id: int, mix_name: str) -> bool:
        """Delete a mix design with confirmation. Returns True if deleted, False if cancelled."""
        try:
            # Confirmation dialog
            confirm_dialog = Gtk.MessageDialog(
                transient_for=self.main_window,
                flags=0,
                message_type=Gtk.MessageType.QUESTION,
                buttons=Gtk.ButtonsType.YES_NO,
                text=f"Delete Mix Design '{mix_name}'?"
            )
            confirm_dialog.format_secondary_text(
                "This action cannot be undone. The mix design will be permanently removed."
            )
            
            response = confirm_dialog.run()
            confirm_dialog.destroy()  # Destroy confirmation dialog immediately
            
            if response == Gtk.ResponseType.YES:
                # Import mix design service
                from app.services.mix_design_service import MixDesignService
                
                mix_design_service = MixDesignService(self.service_container.database_service)
                mix_design_service.delete_by_id(mix_id)
                
                self.main_window.update_status(f"Deleted mix design '{mix_name}'", "success", 3)
                self.logger.info(f"Deleted mix design: {mix_name} (ID: {mix_id})")
                return True
            else:
                return False  # User cancelled
            
        except Exception as e:
            self.logger.error(f"Error deleting mix design: {e}")
            self.main_window.update_status(f"Error deleting mix design: {e}", "error", 5)
            return False
    
    def _capture_ui_parameters(self) -> Dict[str, Any]:
        """Capture all UI parameters for storage with operation."""
        try:
            ui_params = {
                # Basic mix information
                'mix_name': self.mix_name_entry.get_text().strip(),
                'operation_name': self._safe_mix_name(self.mix_name_entry.get_text()) or "UnnamedMix",
                
                # Component data
                'components': [],
                
                # System parameters
                'system_size_x': self.system_size_x_spin.get_value(),
                'system_size_y': self.system_size_y_spin.get_value(), 
                'system_size_z': self.system_size_z_spin.get_value(),
                'resolution_micrometers': self.resolution_spin.get_value(),
                
                # Water parameters
                'wb_ratio': self.wb_ratio_spin.get_value(),
                'water_content_kg_m3': self.water_content_spin.get_value(),
                
                # Advanced parameters
                'flocculation_enabled': self.flocculation_check.get_active(),
                'dispersion_factor': self.dispersion_factor_spin.get_value(),
                # Note: distribution_coefficient, minimum_distance, maximum_iterations widgets don't exist in UI
                
                # Auto-calculation settings
                'auto_calculate_enabled': self.auto_calculate_enabled,
                
                # Capture timestamp
                'captured_at': datetime.now().isoformat()
            }
            
            # Capture component data
            for i, row in enumerate(self.component_rows):
                material_selector = row.get('material_selector')
                material_name = material_selector.get_selected_material_name() if material_selector else None
                material_id = material_selector.get_selected_material_id() if material_selector else None
                component = {
                    'index': i,
                    'type': 'thames_material',
                    'name': material_name,
                    'material_id': material_id,
                    'mass_kg_m3': row['mass_spin'].get_value(),
                    'volume_fraction': row.get('volume_fraction_label', {}).get('text', '0.0')
                }
                ui_params['components'].append(component)
            
            self.logger.info(f"Captured UI parameters: {len(ui_params['components'])} components, "
                           f"system size {ui_params['system_size_x']}x{ui_params['system_size_y']}x{ui_params['system_size_z']}")
            
            return ui_params
            
        except Exception as e:
            self.logger.error(f"Failed to capture UI parameters: {e}")
            return {}

    def _store_ui_parameters_in_operation(self, operation_id: str, ui_parameters: Dict[str, Any]) -> None:
        """Store UI parameters in the operation for reproducibility."""
        try:
            from app.models.operation import Operation
            import json
            
            with self.service_container.database_service.get_session() as session:
                # Find operation by ID (operation_id is actually numeric ID)
                try:
                    op_id = int(operation_id)
                    operation = session.query(Operation).filter_by(id=op_id).first()
                except ValueError:
                    # Fallback: try by name if operation_id is not numeric
                    operation = session.query(Operation).filter_by(name=operation_id).first()
                
                if operation:
                    # Convert to JSON string for storage
                    operation.stored_ui_parameters = json.dumps(ui_parameters)
                    session.commit()
                    self.logger.info(f"✅ Stored UI parameters for operation: {operation_id} (name: {operation.name})")
                else:
                    self.logger.error(f"❌ Operation not found for storing UI parameters: {operation_id}")
                    
        except Exception as e:
            self.logger.error(f"❌ Failed to store UI parameters for operation {operation_id}: {e}")
            import traceback
            self.logger.error(f"Full traceback: {traceback.format_exc()}")



    def _clear_components(self) -> None:
        """Clear all component rows."""
        for row in self.component_rows:
            self.components_box.remove(row['box'])
        self.component_rows.clear()

    def _create_microstructure_operation_record(self, operation_id: str, mix_design_id: Optional[int] = None) -> None:
        """Create a MicrostructureOperation record with all input parameters."""
        try:
            # Import services and models
            from app.models.microstructure_operation import MicrostructureOperation
            from app.models.operation import Operation
            
            # CRITICAL FIX: Do not skip creation if mix_design_id is None
            # Create a warning but proceed to create the record for operation tracking
            if not mix_design_id:
                self.logger.warning(f"⚠️  No mix design ID provided for MicrostructureOperation - proceeding with NULL mix_design_id")
            
            # Get operation from database using operation_id
            with self.service_container.database_service.get_session() as session:
                try:
                    op_id = int(operation_id)
                    operation = session.query(Operation).filter_by(id=op_id).first()
                except ValueError:
                    # Fallback: try by name if operation_id is not numeric
                    operation = session.query(Operation).filter_by(name=operation_id).first()
                
                if not operation:
                    raise Exception(f"❌ Operation {operation_id} not found in database")
                
                self.logger.info(f"📊 Found operation: {operation.name} (ID: {operation.id})")
                
                # Get all microstructure parameters from UI
                microstructure_params = self._get_microstructure_parameters()
                
                # Create MicrostructureOperation record
                micro_op = MicrostructureOperation(
                    operation_id=operation.id,
                    mix_design_id=mix_design_id,  # Can be None
                    system_size_x=microstructure_params.get('system_size_x', 100),
                    system_size_y=microstructure_params.get('system_size_y', 100),
                    system_size_z=microstructure_params.get('system_size_z', 100),
                    resolution=microstructure_params.get('resolution', 1.0),
                    random_seed=int(self.random_seed_spin.get_value()),
                    flocculation_enabled=self.flocculation_check.get_active() if hasattr(self, 'flocculation_check') else False,
                    flocculation_degree=self.flocculation_spin.get_value() if hasattr(self, 'flocculation_spin') else 0.0,
                    dispersion_factor=int(self.dispersion_factor_spin.get_value()),
                    genmic_mode=2,
                    output_img_filename=f"{operation.name}.img",
                    output_pimg_filename=f"{operation.name}.pimg",
                    output_directory=f"/Operations/{operation.name}"
                )
                
                session.add(micro_op)
                session.commit()
                
                self.logger.info(f"✅ Created MicrostructureOperation record: operation_id={operation.id}, mix_design_id={mix_design_id}")
                
        except Exception as e:
            self.logger.error(f"❌ Failed to create MicrostructureOperation record: {e}")
            import traceback
            self.logger.error(f"Full traceback: {traceback.format_exc()}")
            # Don't raise - allow operation to continue even if linking fails
            # raise
    
    def _load_carbon_icon(self, icon_name: str, size: int = 32):
        """Load a Carbon icon from the icons directory."""
        from pathlib import Path
        from gi.repository import GdkPixbuf
        
        try:
            # Build path to Carbon icon - use current working directory as project root
            project_root = Path.cwd()
            icon_path = project_root / "icons" / "carbon" / str(size) / f"{icon_name}.svg"
            
            self.logger.info(f"Attempting to load Carbon icon: {icon_name} from {icon_path}")
            
            if icon_path.exists():
                # Load SVG and scale to desired size
                pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(icon_path), size, size, True)
                self.logger.info(f"Successfully loaded Carbon icon: {icon_name} ({pixbuf.get_width()}x{pixbuf.get_height()})")
                return pixbuf
            else:
                self.logger.warning(f"Carbon icon not found: {icon_path}")
                
        except Exception as e:
            self.logger.error(f"Failed to load Carbon icon {icon_name}: {e}")
        
        return None
    
    def _capture_raw_ui_mass_values(self) -> Dict[str, Any]:
        """Capture the exact UI mass values for restoration during loading."""
        try:
            # Capture powder component masses
            powder_masses = []
            for row in self.component_rows:
                material_selector = row.get('material_selector')
                if not material_selector:
                    continue

                name = material_selector.get_selected_material_name()
                material_id = material_selector.get_selected_material_id()
                mass_kg = row['mass_spin'].get_value()

                if name and mass_kg > 0:
                    powder_masses.append({
                        'name': name,
                        'material_id': material_id,
                        'type': 'thames_material',
                        'mass_kg': mass_kg
                    })

            # Capture water mass
            water_mass_kg = self.water_content_spin.get_value()

            # Return the raw values
            ui_values = {
                'powder_masses': powder_masses,
                'water_mass_kg': water_mass_kg,
                # Also capture aggregate masses (already stored in separate fields but for completeness)
                'fine_aggregate_mass_kg': self.fine_agg_mass_spin.get_value(),
                'coarse_aggregate_mass_kg': self.coarse_agg_mass_spin.get_value()
            }

            self.logger.info(f"Captured raw UI values: {ui_values}")
            return ui_values

        except Exception as e:
            self.logger.error(f"Error capturing raw UI values: {e}")
            return {}
    
    def _restore_ui_mass_values(self, ui_mass_values: Dict[str, Any]) -> None:
        """Restore the exact UI mass values from saved data."""
        try:
            self.logger.info(f"Restoring UI mass values: {ui_mass_values}")

            # Restore powder component masses
            powder_masses = ui_mass_values.get('powder_masses', [])
            for i, powder_data in enumerate(powder_masses):
                # Add new component row
                row_data = self._create_component_row()
                self.component_rows.append(row_data)
                self.components_box.pack_start(row_data['box'], False, False, 0)
                self.components_box.show_all()

                # Get the last added row
                if self.component_rows:
                    row = self.component_rows[-1]

                    material_name = powder_data.get('name', '')
                    material_id = powder_data.get('material_id')

                    # THAMES: Use material_selector to set the material
                    material_selector = row.get('material_selector')
                    if material_selector and material_name:
                        # Try to set by ID first (more reliable), then by name
                        if material_id:
                            material_selector.set_material_by_id(material_id)
                        else:
                            material_selector.set_material_by_name(material_name)

                        # Store material_id in row_data for later use
                        row['material_id'] = material_selector.get_selected_material_id()

                    # Set the exact mass value
                    mass_kg = powder_data.get('mass_kg', 0.0)
                    row['mass_spin'].set_value(mass_kg)

                    self.logger.info(f"Restored powder component: {material_name} = {mass_kg} kg")

            # Restore water mass
            water_mass_kg = ui_mass_values.get('water_mass_kg', 0.0)
            if water_mass_kg > 0:
                self.water_content_spin.set_value(water_mass_kg)
                self.logger.info(f"Restored water mass: {water_mass_kg} kg")

            self.logger.info("UI mass values restoration completed successfully")
            
        except Exception as e:
            self.logger.error(f"Error restoring UI mass values: {e}")
            import traceback
            traceback.print_exc()
    
    def _show_mix_design_management_dialog(self) -> None:
        """Show advanced mix design management dialog with bulk operations."""
        from gi.repository import GdkPixbuf
        
        # Create management dialog
        dialog = Gtk.Dialog(
            title="Mix Design Management",
            transient_for=self.main_window,
            flags=0
        )
        dialog.add_buttons(
            "Close", Gtk.ResponseType.CANCEL
        )
        dialog.set_size_request(800, 600)
        
        # Create content
        content_area = dialog.get_content_area()
        content_area.set_spacing(10)
        content_area.set_margin_left(20)
        content_area.set_margin_right(20)
        content_area.set_margin_top(10)
        content_area.set_margin_bottom(10)
        
        # Toolbar with management actions
        toolbar = Gtk.Toolbar()
        toolbar.set_style(Gtk.ToolbarStyle.BOTH)
        
        # Bulk Delete button - use Carbon icon
        bulk_delete_button = Gtk.ToolButton()
        delete_icon = self._load_carbon_icon("trash-can", 32)
        if delete_icon:
            # Scale down to toolbar size (24px)
            scaled_icon = delete_icon.scale_simple(24, 24, GdkPixbuf.InterpType.BILINEAR)
            delete_image = Gtk.Image.new_from_pixbuf(scaled_icon)
            bulk_delete_button.set_icon_widget(delete_image)
        else:
            bulk_delete_button.set_icon_name("edit-delete")  # Fallback
        bulk_delete_button.set_label("Delete Selected")
        bulk_delete_button.set_tooltip_text("Delete all selected mix designs")
        bulk_delete_button.set_sensitive(False)  # Enable when items are selected
        
        # Duplicate button - use Carbon icon
        duplicate_button = Gtk.ToolButton()
        copy_icon = self._load_carbon_icon("copy", 32)
        if copy_icon:
            # Scale down to toolbar size (24px)
            scaled_icon = copy_icon.scale_simple(24, 24, GdkPixbuf.InterpType.BILINEAR)
            copy_image = Gtk.Image.new_from_pixbuf(scaled_icon)
            duplicate_button.set_icon_widget(copy_image)
        else:
            duplicate_button.set_icon_name("edit-copy")  # Fallback
        duplicate_button.set_label("Duplicate")
        duplicate_button.set_tooltip_text("Create a copy of selected mix design")
        duplicate_button.set_sensitive(False)
        
        # Export button - use Carbon icon  
        export_button = Gtk.ToolButton()
        export_icon = self._load_carbon_icon("document--export", 32)
        if export_icon:
            # Scale down to toolbar size (24px)
            scaled_icon = export_icon.scale_simple(24, 24, GdkPixbuf.InterpType.BILINEAR)
            export_image = Gtk.Image.new_from_pixbuf(scaled_icon)
            export_button.set_icon_widget(export_image)
        else:
            export_button.set_icon_name("document-save")  # Fallback
        export_button.set_label("Export")
        export_button.set_tooltip_text("Export mix design to file")
        export_button.set_sensitive(False)
        
        # Refresh button - use Carbon icon
        refresh_button = Gtk.ToolButton()
        refresh_icon = self._load_carbon_icon("restart", 32)
        if refresh_icon:
            # Scale down to toolbar size (24px)
            scaled_icon = refresh_icon.scale_simple(24, 24, GdkPixbuf.InterpType.BILINEAR)
            refresh_image = Gtk.Image.new_from_pixbuf(scaled_icon)
            refresh_button.set_icon_widget(refresh_image)
        else:
            refresh_button.set_icon_name("view-refresh")  # Fallback
        refresh_button.set_label("Refresh")
        refresh_button.set_tooltip_text("Refresh the list")
        
        toolbar.insert(bulk_delete_button, -1)
        toolbar.insert(duplicate_button, -1)
        toolbar.insert(export_button, -1)
        toolbar.insert(Gtk.SeparatorToolItem(), -1)
        toolbar.insert(refresh_button, -1)
        
        content_area.pack_start(toolbar, False, False, 0)
        
        # Search and filter box
        filter_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        
        search_label = Gtk.Label("Search:")
        search_entry = Gtk.Entry()
        search_entry.set_placeholder_text("Search mix designs...")
        
        sort_label = Gtk.Label("Sort by:")
        sort_combo = Gtk.ComboBoxText()
        sort_combo.append_text("Name (A-Z)")
        sort_combo.append_text("Name (Z-A)")  
        sort_combo.append_text("Date Created (Newest)")
        sort_combo.append_text("Date Created (Oldest)")
        sort_combo.append_text("W/B Ratio (Low to High)")
        sort_combo.append_text("W/B Ratio (High to Low)")
        sort_combo.set_active(0)
        
        filter_box.pack_start(search_label, False, False, 0)
        filter_box.pack_start(search_entry, True, True, 0)
        filter_box.pack_start(sort_label, False, False, 0)
        filter_box.pack_start(sort_combo, False, False, 0)
        
        content_area.pack_start(filter_box, False, False, 0)
        
        # Mix design list with checkboxes for selection
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        
        # Create list store: selected, name, description, created_date, w/b_ratio, has_microstructure, mix_id
        list_store = Gtk.ListStore(bool, str, str, str, str, str, int)
        
        tree_view = Gtk.TreeView(model=list_store)
        tree_view.set_rubber_banding(True)  # Allow multiple selection
        
        # Checkbox column for selection
        checkbox_renderer = Gtk.CellRendererToggle()
        checkbox_renderer.set_property("activatable", True)
        checkbox_column = Gtk.TreeViewColumn("", checkbox_renderer, active=0)
        tree_view.append_column(checkbox_column)
        
        # Name column
        name_renderer = Gtk.CellRendererText()
        name_column = Gtk.TreeViewColumn("Name", name_renderer, text=1)
        name_column.set_sort_column_id(1)
        name_column.set_resizable(True)
        tree_view.append_column(name_column)
        
        # Description column
        desc_renderer = Gtk.CellRendererText()
        desc_renderer.set_property("ellipsize", 3)  # ELLIPSIZE_END
        desc_column = Gtk.TreeViewColumn("Description", desc_renderer, text=2)
        desc_column.set_sort_column_id(2)
        desc_column.set_resizable(True)
        tree_view.append_column(desc_column)
        
        # Created date column
        date_renderer = Gtk.CellRendererText()
        date_column = Gtk.TreeViewColumn("Created", date_renderer, text=3)
        date_column.set_sort_column_id(3)
        date_column.set_resizable(True)
        tree_view.append_column(date_column)
        
        # W/B Ratio column
        wb_renderer = Gtk.CellRendererText()
        wb_column = Gtk.TreeViewColumn("W/B Ratio", wb_renderer, text=4)
        wb_column.set_sort_column_id(4)
        wb_column.set_resizable(True)
        tree_view.append_column(wb_column)
        
        # Has Microstructure column
        micro_renderer = Gtk.CellRendererText()
        micro_column = Gtk.TreeViewColumn("Microstructure", micro_renderer, text=5)
        micro_column.set_sort_column_id(5)
        micro_column.set_resizable(True)
        tree_view.append_column(micro_column)
        
        scrolled.add(tree_view)
        content_area.pack_start(scrolled, True, True, 0)
        
        # Status bar
        status_bar = Gtk.Statusbar()
        context_id = status_bar.get_context_id("mix_management")
        content_area.pack_start(status_bar, False, False, 0)
        
        # Populate the list
        from app.mix_design_management_helpers import populate_management_mix_design_list
        populate_management_mix_design_list(self.service_container, list_store)
        
        # Import helper functions
        from app.mix_design_management_helpers import (
            update_management_button_sensitivity, bulk_delete_mix_designs,
            duplicate_selected_mix_design, export_selected_mix_design,
            filter_management_list, sort_management_list
        )
        
        # Set up event handlers
        def on_checkbox_toggled(renderer, path):
            list_store[path][0] = not list_store[path][0]
            update_management_button_sensitivity(list_store, bulk_delete_button, duplicate_button, export_button)
            
        def on_selection_changed(selection):
            update_management_button_sensitivity(list_store, bulk_delete_button, duplicate_button, export_button)
            
        def on_search_changed(entry):
            search_text = entry.get_text().lower()
            filter_management_list([], list_store, search_text)
            
        def on_sort_changed(combo):
            sort_management_list(list_store, combo.get_active())
            
        def on_bulk_delete_clicked(button):
            bulk_delete_mix_designs(self.service_container, list_store, status_bar, context_id, self.main_window)
            
        def on_duplicate_clicked(button):
            duplicate_selected_mix_design(self.service_container, list_store, status_bar, context_id, self.main_window)
            
        def on_export_clicked(button):
            export_selected_mix_design(self.service_container, list_store, status_bar, context_id, self.main_window)
            
        def on_refresh_clicked(button):
            list_store.clear()
            populate_management_mix_design_list(self.service_container, list_store)
            status_bar.push(context_id, "List refreshed")
        
        checkbox_renderer.connect("toggled", on_checkbox_toggled)
        tree_view.get_selection().connect("changed", on_selection_changed)
        search_entry.connect("changed", on_search_changed)
        sort_combo.connect("changed", on_sort_changed)
        bulk_delete_button.connect("clicked", on_bulk_delete_clicked)
        duplicate_button.connect("clicked", on_duplicate_clicked)
        export_button.connect("clicked", on_export_clicked)
        refresh_button.connect("clicked", on_refresh_clicked)
        
        # Show initial status
        total_designs = len(list_store)
        status_bar.push(context_id, f"Total mix designs: {total_designs}")
        
        dialog.show_all()
        dialog.run()
        dialog.destroy()