#!/usr/bin/env python3
import sys
import os

# Asegurar importación de módulos locales
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, GLib

from engine import AssistantEngine
from assistant_ui import AssistantWindow
from server import start_handy_bridge_server
from shortcuts import register_gnome_shortcuts


class NoHandsPCApp(Adw.Application):
    def __init__(self):
        super().__init__(
            application_id="com.nohandspc.assistant",
            flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE
        )
        self.engine = AssistantEngine()
        self.window = None
        self._server_started = False
        self._held = False

    def _ensure_initialized(self):
        if not self._held:
            self.hold()
            self._held = True
            # Registrar automáticamente los botones físicos de Micrófono / Record en GNOME
            register_gnome_shortcuts(self.engine.config.get("custom_shortcut", "<Super>v"))

        if not self.window:
            self.window = AssistantWindow(self, self.engine)

        if not self._server_started and self.engine.config.get("enable_handy_bridge", True):
            self._server_started = True
            port = self.engine.config.get("handy_port", 5000)
            start_handy_bridge_server(self.engine, self.window, port=port)

    def do_command_line(self, command_line):
        args = command_line.get_arguments()[1:]

        if "--quit" in args:
            self.quit()
            return 0

        self._ensure_initialized()

        if "--background" in args:
            # Inicia silenciosamente en segundo plano listo para el botón de Micrófono / Record
            return 0

        self.window.set_visible(True)
        self.window.present()

        if "--compact" in args:
            self.window._set_compact_size(True)

        if "--toggle-mic" in args:
            # Si fue invocado por la tecla de Micrófono / Record del teclado, alternar grabación al instante
            GLib.timeout_add(80, lambda: self.window.on_mic_toggle() or False)

        return 0

    def do_activate(self):
        self._ensure_initialized()
        self.window.set_visible(True)
        self.window.present()


def main():
    app = NoHandsPCApp()
    return app.run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
