#!/usr/bin/env python3
"""
VCCTL Keyboard Shortcuts Manager

Provides comprehensive keyboard navigation and shortcuts for VCCTL application.
Implements accessibility standards and scientific software conventions.
"""

import gi
import logging
from typing import Dict, Optional, Callable, List, Tuple, Any
from dataclasses import dataclass
from enum import Enum

gi.require_version('Gtk', '3.0')
gi.require_version('Gdk', '3.0')
from gi.repository import Gtk, Gdk, GObject


class ShortcutCategory(Enum):
    """Categories of keyboard shortcuts."""
    FILE = "file"
    EDIT = "edit"
    VIEW = "view"
    NAVIGATION = "navigation"
    OPERATION = "operation"
    HELP = "help"


@dataclass
class KeyboardShortcut:
    """Represents a keyboard shortcut."""
    key: str
    modifiers: Gdk.ModifierType
    callback: Callable
    description: str
    category: ShortcutCategory
    context: Optional[str] = None  # Widget context where shortcut is active
    enabled: bool = True


class KeyboardManager(GObject.Object):
    """
    Manages keyboard shortcuts and navigation for VCCTL.
    
    Features:
    - Application-wide keyboard shortcuts
    - Context-sensitive shortcuts
    - Accessibility navigation
    - Customizable key bindings
    - Help system integration
    """
    
    __gsignals__ = {
        'shortcut-activated': (GObject.SignalFlags.RUN_FIRST, None, (str, str)),
    }
    
    def __init__(self, main_window: Gtk.ApplicationWindow):
        super().__init__()
        self.logger = logging.getLogger('VCCTL.KeyboardManager')
        self.main_window = main_window
        
        # Shortcut registry
        self.shortcuts: Dict[str, KeyboardShortcut] = {}
        self.accelerator_group = Gtk.AccelGroup()
        
        # Add accelerator group to main window
        self.main_window.add_accel_group(self.accelerator_group)
        
        # Setup default shortcuts
        self._setup_default_shortcuts()
        
        # Connect keyboard events
        self.main_window.connect('key-press-event', self._on_key_press)
        
        self.logger.info("Keyboard manager initialized")
    
    def _setup_default_shortcuts(self) -> None:
        """Register the THAMES keyboard shortcuts.

        Register only shortcuts that do something. A registered key is taken
        from the whole window, so a shortcut on Ctrl+C, for example, would
        stop copying from working in text boxes.
        """
        self.register_shortcut(
            'file_quit', 'q', Gdk.ModifierType.CONTROL_MASK,
            self._on_file_quit, "Quit THAMES", ShortcutCategory.FILE
        )
        
        self.register_shortcut(
            'view_fullscreen', 'F11', Gdk.ModifierType(0),
            self._on_view_fullscreen, "Enter or leave fullscreen", ShortcutCategory.VIEW
        )
        
        self.register_shortcut(
            'help_page', 'F1', Gdk.ModifierType(0),
            self._on_help_page, "User Manual section for this page", ShortcutCategory.HELP
        )
        
        self.register_shortcut(
            'help_shortcuts', 'question', Gdk.ModifierType.CONTROL_MASK,
            self._on_help_shortcuts, "Show keyboard shortcuts", ShortcutCategory.HELP
        )
    
    def register_shortcut(self, 
                         name: str,
                         key: str, 
                         modifiers: Gdk.ModifierType,
                         callback: Callable,
                         description: str,
                         category: ShortcutCategory,
                         context: Optional[str] = None) -> None:
        """Register a keyboard shortcut."""
        try:
            # Parse key
            keyval = Gdk.keyval_from_name(key)
            if keyval == Gdk.KEY_VoidSymbol:
                self.logger.warning(f"Invalid key name: {key}")
                return
            
            # Create shortcut
            shortcut = KeyboardShortcut(
                key=key,
                modifiers=modifiers,
                callback=callback,
                description=description,
                category=category,
                context=context
            )
            
            # Store shortcut
            self.shortcuts[name] = shortcut
            
            # Add to accelerator group
            self.accelerator_group.connect(
                keyval, modifiers, Gtk.AccelFlags.VISIBLE,
                lambda *args: self._execute_shortcut(name)
            )
            
            self.logger.debug(f"Registered shortcut: {name} ({key})")
            
        except Exception as e:
            self.logger.error(f"Failed to register shortcut {name}: {e}")
    
    def unregister_shortcut(self, name: str) -> None:
        """Unregister a keyboard shortcut."""
        if name in self.shortcuts:
            shortcut = self.shortcuts[name]
            keyval = Gdk.keyval_from_name(shortcut.key)
            
            # Remove from accelerator group
            self.accelerator_group.disconnect_key(keyval, shortcut.modifiers)
            
            # Remove from registry
            del self.shortcuts[name]
            
            self.logger.debug(f"Unregistered shortcut: {name}")
    
    def enable_shortcut(self, name: str) -> None:
        """Enable a keyboard shortcut."""
        if name in self.shortcuts:
            self.shortcuts[name].enabled = True
    
    def disable_shortcut(self, name: str) -> None:
        """Disable a keyboard shortcut."""
        if name in self.shortcuts:
            self.shortcuts[name].enabled = False
    
    def get_shortcuts_by_category(self, category: ShortcutCategory) -> List[KeyboardShortcut]:
        """Get all shortcuts in a category."""
        return [shortcut for shortcut in self.shortcuts.values() 
                if shortcut.category == category]
    
    def get_all_shortcuts(self) -> Dict[str, KeyboardShortcut]:
        """Get all registered shortcuts."""
        return self.shortcuts.copy()
    
    def _execute_shortcut(self, name: str) -> bool:
        """Execute a keyboard shortcut."""
        if name not in self.shortcuts:
            return False
        
        shortcut = self.shortcuts[name]
        
        if not shortcut.enabled:
            return False
        
        try:
            # Check context if specified
            if shortcut.context:
                focused_widget = self.main_window.get_focus()
                if not self._widget_matches_context(focused_widget, shortcut.context):
                    return False
            
            # Execute callback
            result = shortcut.callback()
            
            # Emit signal
            self.emit('shortcut-activated', name, shortcut.description)
            
            self.logger.debug(f"Executed shortcut: {name}")
            return result if result is not None else True
            
        except Exception as e:
            self.logger.error(f"Error executing shortcut {name}: {e}")
            return False
    
    def _widget_matches_context(self, widget: Optional[Gtk.Widget], context: str) -> bool:
        """Check if widget matches the specified context."""
        if not widget:
            return False
        
        # Simple context matching - can be extended
        widget_name = widget.__class__.__name__.lower()
        return context.lower() in widget_name
    
    def _on_key_press(self, widget: Gtk.Widget, event: Gdk.EventKey) -> bool:
        """Handle key press events for custom shortcuts."""
        # This is handled by the accelerator group, but can be extended
        # for context-sensitive shortcuts
        return False
    
    def show_shortcuts_dialog(self) -> None:
        """Show keyboard shortcuts help dialog."""
        dialog = Gtk.Dialog(
            title="Keyboard Shortcuts",
            parent=self.main_window,
            flags=Gtk.DialogFlags.MODAL | Gtk.DialogFlags.DESTROY_WITH_PARENT
        )
        dialog.add_button("Close", Gtk.ResponseType.CLOSE)
        dialog.set_default_size(600, 500)
        
        content_area = dialog.get_content_area()
        
        # Create notebook for different categories
        notebook = Gtk.Notebook()
        
        for category in ShortcutCategory:
            shortcuts = self.get_shortcuts_by_category(category)
            if not shortcuts:
                continue
            
            # Create scrolled window for category
            scrolled = Gtk.ScrolledWindow()
            scrolled.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
            
            # Create list store
            store = Gtk.ListStore(str, str)  # Shortcut, Description
            
            for shortcut in shortcuts:
                shortcut_text = self._format_shortcut_text(shortcut)
                store.append([shortcut_text, shortcut.description])
            
            # Create tree view
            treeview = Gtk.TreeView(model=store)
            
            # Add columns
            shortcut_column = Gtk.TreeViewColumn("Shortcut")
            shortcut_renderer = Gtk.CellRendererText()
            shortcut_renderer.set_property("font", "monospace")
            shortcut_column.pack_start(shortcut_renderer, True)
            shortcut_column.add_attribute(shortcut_renderer, "text", 0)
            treeview.append_column(shortcut_column)
            
            desc_column = Gtk.TreeViewColumn("Description")
            desc_renderer = Gtk.CellRendererText()
            desc_column.pack_start(desc_renderer, True)
            desc_column.add_attribute(desc_renderer, "text", 1)
            treeview.append_column(desc_column)
            
            scrolled.add(treeview)
            
            # Add to notebook
            label = Gtk.Label(category.value.replace('_', ' ').title())
            notebook.append_page(scrolled, label)
        
        content_area.pack_start(notebook, True, True, 0)
        dialog.show_all()
        dialog.run()
        dialog.destroy()
    
    def _format_shortcut_text(self, shortcut: KeyboardShortcut) -> str:
        """Format shortcut for display."""
        parts = []
        
        if shortcut.modifiers & Gdk.ModifierType.CONTROL_MASK:
            parts.append("Ctrl")
        if shortcut.modifiers & Gdk.ModifierType.SHIFT_MASK:
            parts.append("Shift")
        if shortcut.modifiers & Gdk.ModifierType.MOD1_MASK:  # Alt
            parts.append("Alt")
        
        # Format key name
        key_name = shortcut.key
        if key_name.startswith("F") and key_name[1:].isdigit():
            # Function key
            parts.append(key_name)
        elif key_name == "Tab":
            parts.append("Tab")
        elif key_name == "Return":
            parts.append("Enter")
        elif key_name == "space":
            parts.append("Space")
        elif key_name == "question":
            parts.append("?")
        else:
            parts.append(key_name.upper())
        
        return " + ".join(parts)
    
    # Default shortcut handlers
    
        # Implementation depends on main window structure
    
    def _on_file_quit(self) -> None:
        """Handle file quit shortcut."""
        self.main_window.close()
    
    def _on_view_fullscreen(self) -> None:
        """Handle view fullscreen shortcut (same toggle as View → Fullscreen)."""
        self.main_window.toggle_fullscreen()
    
    def _on_help_page(self) -> None:
        """Open the User Manual at the current page's section."""
        self.main_window.show_page_help()
    
    def _on_help_shortcuts(self) -> None:
        """Handle help shortcuts shortcut."""
        self.show_shortcuts_dialog()
    
def create_keyboard_manager(main_window: Gtk.ApplicationWindow) -> KeyboardManager:
    """Create and configure keyboard manager."""
    return KeyboardManager(main_window)