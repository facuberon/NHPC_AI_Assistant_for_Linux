#!/usr/bin/env python3
"""Entrypoint single-instance de No Hands PC (GTK4 + Libadwaita + Panel Superior + D-Bus)."""

from __future__ import annotations

import os
import sys

# Asegurar importación de módulos locales
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, GLib

from engine import AssistantEngine
from assistant_ui import AssistantWindow
from shortcuts import register_desktop_shortcuts
from tray import TrayController, get_gnome_extension_status


class NoHandsPCApp(Adw.Application):
    def __init__(self):
        super().__init__(
            application_id="com.nohandspc.assistant",
            flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE,
        )
        self.engine = AssistantEngine()
        self.window: AssistantWindow | None = None
        self.tray: TrayController | None = None
        self._held = False

    def _ensure_initialized(self):
        if not self._held:
            self.hold()
            self._held = True
            register_desktop_shortcuts(self.engine.config.get("custom_shortcut", "<Super>v"))

        if not self.tray:
            self.tray = TrayController(
                on_toggle_mic=self._tray_toggle_mic,
                on_show_window=self._tray_toggle_window,
                on_open_tab=self._tray_open_tab,
                on_quit=self.quit,
                enable_tray=bool(self.engine.config.get("enable_tray_icon", True)),
                enable_live_notifications=bool(self.engine.config.get("enable_live_notifications", True)),
            )
            self.tray.start()

        if not self.window:
            self.window = AssistantWindow(self, self.engine, self.tray)

    def _should_stay_in_top_bar(self) -> bool:
        """Devuelve True si debe grabar silenciosamente solo desde el panel superior sin abrir ventana."""
        if not self.engine.config.get("silent_record_mode", True):
            return False
        ext = get_gnome_extension_status()
        return bool(ext.get("enabled"))

    def _tray_toggle_mic(self):
        if not self.window:
            return
        if not self.window.get_visible() and not self._should_stay_in_top_bar():
            self.window.set_compact_mode(True)
            self.window.set_visible(True)
            self.window.present()
        self.window.on_mic_toggle()

    def _tray_toggle_window(self):
        if not self.window:
            return
        if self.window.get_visible():
            self.window.set_visible(False)
        else:
            self.window.set_compact_mode(False)
            self.window.set_visible(True)
            self.window.present()

    def _tray_open_tab(self, tab: str):
        if not self.window:
            return
        self.window.set_compact_mode(False)
        self.window.set_visible(True)
        self.window.present()
        self.window.open_tab(tab)

    def do_command_line(self, command_line):
        args = command_line.get_arguments()[1:]

        if "--quit" in args:
            self.quit()
            return 0

        self._ensure_initialized()

        if "--background" in args:
            return 0

        if "--toggle-mic" in args:
            # Si la extensión de la barra superior está activa y silent_record_mode está activo,
            # graba y ejecuta sin abrir ninguna ventana (solo se ve arriba junto al reloj).
            if not self.window.get_visible() and not self._should_stay_in_top_bar():
                self.window.set_compact_mode(True)
                self.window.set_visible(True)
                self.window.present()
            GLib.timeout_add(60, lambda: self.window.on_mic_toggle() or False)
            return 0

        if "--compact" in args:
            self.window.set_compact_mode(True)
        else:
            self.window.set_compact_mode(False)

        self.window.set_visible(True)
        self.window.present()

        if "--tab" in args:
            idx = args.index("--tab")
            if idx + 1 < len(args):
                self.window.open_tab(args[idx + 1])

        return 0

    def do_activate(self):
        self._ensure_initialized()
        self.window.set_compact_mode(False)
        self.window.set_visible(True)
        self.window.present()

    def do_shutdown(self):
        if self.engine:
            self.engine.shutdown()
        if self.tray:
            self.tray.shutdown()
        Adw.Application.do_shutdown(self)


def main():
    app = NoHandsPCApp()
    return app.run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
