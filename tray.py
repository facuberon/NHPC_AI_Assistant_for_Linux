"""Indicador de panel superior Linux (StatusNotifierItem + DBusMenu + D-Bus + Notificación en vivo).

Implementado íntegramente con Gio.DBusConnection para funcionar en GTK4 sin conflictos con GTK3/Ayatana.
Compatible con:
- KDE Plasma, XFCE, Cinnamon, Ubuntu, Waybar/Hyprland, Sway, COSMIC (StatusNotifierItem)
- Fedora / GNOME con extensión AppIndicator o con la extensión nativa incluida `nohandspc-indicator`
- Cualquier escritorio Linux mediante notificación reemplazable en vivo (`org.freedesktop.Notifications`)
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from typing import Any, Callable

import gi
gi.require_version("Gio", "2.0")
gi.require_version("GLib", "2.0")
from gi.repository import Gio, GLib

ICON_DIR = Path.home() / ".local" / "share" / "nohandspc" / "icons"
INDICATOR_BUS_NAME = "com.nohandspc.assistant.Indicator"
INDICATOR_OBJECT_PATH = "/com/nohandspc/Indicator"
GNOME_EXT_UUID = "nohandspc-indicator@nohandspc.com"
GNOME_EXT_INSTALL_DIR = Path.home() / ".local" / "share" / "gnome-shell" / "extensions" / GNOME_EXT_UUID

# Iconos SVG vectoriales por estado (insignia nítida en cualquier tema oscuro o claro)
_STATE_BADGE_COLORS = {
    "ready": ("#f26422", "#34d399"),         # Naranja águila + punto verde listo
    "recording": ("#ff453a", "#ff453a"),     # Rojo intenso grabando voz
    "transcribing": ("#f7a44c", "#fbbf24"),  # Ámbar transcribiendo
    "thinking": ("#f7a44c", "#f59e0b"),      # Ámbar pensando
    "executing": ("#38bdf8", "#34d399"),     # Celeste/verde ejecutando
    "success": ("#34d399", "#34d399"),       # Verde completado
    "cancelled": ("#94a3b8", "#f59e0b"),     # Gris/ámbar cancelado
    "error": ("#ef4444", "#ef4444"),         # Rojo error
}

_TRAY_SVG_TEMPLATE = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
  <rect x="6" y="6" width="52" height="52" rx="16" fill="#161820" stroke="{ring}" stroke-width="3.5"/>
  <!-- Silueta simplificada de micrófono / águila -->
  <rect x="24" y="16" width="16" height="22" rx="8" fill="{ring}"/>
  <path d="M 18 32 C 18 41, 46 41, 46 32" fill="none" stroke="#f7ead9" stroke-width="4" stroke-linecap="round"/>
  <line x1="32" y1="39" x2="32" y2="48" stroke="#f7ead9" stroke-width="4" stroke-linecap="round"/>
  <line x1="23" y1="48" x2="41" y2="48" stroke="#f7ead9" stroke-width="4" stroke-linecap="round"/>
  <!-- Punto de actividad -->
  <circle cx="51" cy="14" r="9" fill="#161820"/>
  <circle cx="51" cy="14" r="6.5" fill="{dot}"/>
</svg>
"""


def ensure_status_icons(target_dir: Path | None = None) -> Path:
    candidates = [target_dir] if target_dir else [ICON_DIR, Path(f"/tmp/nohandspc-icons-{os.getuid()}")]
    for d in candidates:
        try:
            d.mkdir(parents=True, exist_ok=True)
            for state, (ring, dot) in _STATE_BADGE_COLORS.items():
                svg_path = d / f"nohandspc-{state}.svg"
                svg_path.write_text(_TRAY_SVG_TEMPLATE.format(ring=ring, dot=dot), encoding="utf-8")
            return d
        except OSError:
            continue
    return ICON_DIR


def get_gnome_extension_status() -> dict[str, Any]:
    source_dir = Path(__file__).resolve().parent / "gnome-extension" / GNOME_EXT_UUID
    installed = GNOME_EXT_INSTALL_DIR.exists()
    enabled = False
    has_tool = bool(shutil.which("gnome-extensions"))
    if has_tool and installed:
        try:
            r = subprocess.run(
                ["gnome-extensions", "info", GNOME_EXT_UUID],
                capture_output=True,
                text=True,
                timeout=4,
            )
            enabled = "ACTIVE" in r.stdout or "ENABLED" in r.stdout or "State: ENABLED" in r.stdout
        except Exception:
            enabled = False
    return {
        "uuid": GNOME_EXT_UUID,
        "source_available": source_dir.exists(),
        "installed": installed,
        "enabled": enabled,
        "has_tool": has_tool,
    }


def _preenable_gnome_extension_gsettings() -> None:
    """Agrega el UUID a org.gnome.shell enabled-extensions para que arranque solo al iniciar sesión."""
    if not shutil.which("gsettings"):
        return
    try:
        res = subprocess.run(
            ["gsettings", "get", "org.gnome.shell", "enabled-extensions"],
            capture_output=True,
            text=True,
            timeout=4,
        )
        if res.returncode != 0:
            return
        raw = res.stdout.strip()
        items = []
        if raw and not raw.startswith("@as []") and raw != "[]":
            for part in raw.strip("[]").split(","):
                p = part.strip().strip("'").strip('"')
                if p:
                    items.append(p)
        if GNOME_EXT_UUID not in items:
            items.append(GNOME_EXT_UUID)
            formatted = "[" + ", ".join(f"'{p}'" for p in items) + "]"
            subprocess.run(
                ["gsettings", "set", "org.gnome.shell", "enabled-extensions", formatted],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=4,
            )
    except Exception:
        pass


def install_gnome_extension() -> tuple[bool, str]:
    source_dir = Path(__file__).resolve().parent / "gnome-extension" / GNOME_EXT_UUID
    if not source_dir.exists():
        return False, "No se encontraron los archivos de la extensión GNOME."
    try:
        if shutil.which("gnome-extensions"):
            import tempfile
            with tempfile.TemporaryDirectory() as td:
                pack = subprocess.run(
                    ["gnome-extensions", "pack", str(source_dir), "--force", "-o", td],
                    capture_output=True,
                    text=True,
                    timeout=8,
                )
                zips = list(Path(td).glob("*.shell-extension.zip"))
                if pack.returncode == 0 and zips:
                    subprocess.run(
                        ["gnome-extensions", "install", "--force", str(zips[0])],
                        capture_output=True,
                        text=True,
                        timeout=8,
                    )
                else:
                    GNOME_EXT_INSTALL_DIR.parent.mkdir(parents=True, exist_ok=True)
                    if GNOME_EXT_INSTALL_DIR.exists():
                        shutil.rmtree(GNOME_EXT_INSTALL_DIR)
                    shutil.copytree(source_dir, GNOME_EXT_INSTALL_DIR)

            r = subprocess.run(
                ["gnome-extensions", "enable", GNOME_EXT_UUID],
                capture_output=True,
                text=True,
                timeout=6,
            )
            _preenable_gnome_extension_gsettings()
            if r.returncode == 0:
                return True, "Indicador del panel superior instalado y activo."
        else:
            GNOME_EXT_INSTALL_DIR.parent.mkdir(parents=True, exist_ok=True)
            if GNOME_EXT_INSTALL_DIR.exists():
                shutil.rmtree(GNOME_EXT_INSTALL_DIR)
            shutil.copytree(source_dir, GNOME_EXT_INSTALL_DIR)
            _preenable_gnome_extension_gsettings()
        return True, "Extensión pre-activada. Cierra sesión y vuelve a entrar una vez para verla fija junto al reloj."
    except Exception as e:
        return False, f"No se pudo instalar la extensión: {e}"


_SNI_XML = """
<node>
  <interface name="org.kde.StatusNotifierItem">
    <property name="Category" type="s" access="read"/>
    <property name="Id" type="s" access="read"/>
    <property name="Title" type="s" access="read"/>
    <property name="Status" type="s" access="read"/>
    <property name="IconName" type="s" access="read"/>
    <property name="IconThemePath" type="s" access="read"/>
    <property name="AttentionIconName" type="s" access="read"/>
    <property name="Menu" type="o" access="read"/>
    <property name="ItemIsMenu" type="b" access="read"/>
    <property name="ToolTip" type="(sa(iiay)ss)" access="read"/>
    <property name="XAyatanaLabel" type="s" access="read"/>
    <property name="XAyatanaLabelGuide" type="s" access="read"/>
    <method name="Activate">
      <arg name="x" type="i" direction="in"/>
      <arg name="y" type="i" direction="in"/>
    </method>
    <method name="SecondaryActivate">
      <arg name="x" type="i" direction="in"/>
      <arg name="y" type="i" direction="in"/>
    </method>
    <method name="ContextMenu">
      <arg name="x" type="i" direction="in"/>
      <arg name="y" type="i" direction="in"/>
    </method>
    <method name="Scroll">
      <arg name="delta" type="i" direction="in"/>
      <arg name="orientation" type="s" direction="in"/>
    </method>
    <signal name="NewIcon"/>
    <signal name="NewToolTip"/>
    <signal name="NewStatus"><arg name="status" type="s"/></signal>
    <signal name="XAyatanaNewLabel">
      <arg name="label" type="s"/>
      <arg name="guide" type="s"/>
    </signal>
  </interface>
</node>
"""

_DBUSMENU_XML = """
<node>
  <interface name="com.canonical.dbusmenu">
    <property name="Version" type="u" access="read"/>
    <property name="TextDirection" type="s" access="read"/>
    <property name="Status" type="s" access="read"/>
    <method name="GetLayout">
      <arg name="parentId" type="i" direction="in"/>
      <arg name="recursionDepth" type="i" direction="in"/>
      <arg name="propertyNames" type="as" direction="in"/>
      <arg name="revision" type="u" direction="out"/>
      <arg name="layout" type="(ia{sv}av)" direction="out"/>
    </method>
    <method name="GetGroupProperties">
      <arg name="ids" type="ai" direction="in"/>
      <arg name="propertyNames" type="as" direction="in"/>
      <arg name="properties" type="a(ia{sv})" direction="out"/>
    </method>
    <method name="GetProperty">
      <arg name="id" type="i" direction="in"/>
      <arg name="name" type="s" direction="in"/>
      <arg name="value" type="v" direction="out"/>
    </method>
    <method name="Event">
      <arg name="id" type="i" direction="in"/>
      <arg name="eventId" type="s" direction="in"/>
      <arg name="data" type="v" direction="in"/>
      <arg name="timestamp" type="u" direction="in"/>
    </method>
    <method name="EventGroup">
      <arg name="events" type="a(isvu)" direction="in"/>
      <arg name="idErrors" type="ai" direction="out"/>
    </method>
    <method name="AboutToShow">
      <arg name="id" type="i" direction="in"/>
      <arg name="needUpdate" type="b" direction="out"/>
    </method>
    <method name="AboutToShowGroup">
      <arg name="ids" type="ai" direction="in"/>
      <arg name="updatesNeeded" type="ai" direction="out"/>
      <arg name="idErrors" type="ai" direction="out"/>
    </method>
    <signal name="LayoutUpdated">
      <arg name="revision" type="u"/>
      <arg name="parent" type="i"/>
    </signal>
  </interface>
</node>
"""

_INDICATOR_XML = f"""
<node>
  <interface name="{INDICATOR_BUS_NAME}">
    <method name="GetState">
      <arg name="state" type="a{{sv}}" direction="out"/>
    </method>
    <method name="ToggleMic"/>
    <method name="ShowWindow"/>
    <method name="OpenTab">
      <arg name="tab" type="s" direction="in"/>
    </method>
    <method name="Quit"/>
    <signal name="StateChanged">
      <arg name="state" type="a{{sv}}"/>
    </signal>
    <signal name="LevelChanged">
      <arg name="level" type="d"/>
    </signal>
  </interface>
</node>
"""


class TrayController:
    """Gestiona StatusNotifierItem, DBusMenu, servicio D-Bus para GNOME y notificaciones en vivo."""

    def __init__(
        self,
        on_toggle_mic: Callable[[], None],
        on_show_window: Callable[[], None],
        on_open_tab: Callable[[str], None],
        on_quit: Callable[[], None],
        enable_tray: bool = True,
        enable_live_notifications: bool = True,
    ):
        self.on_toggle_mic = on_toggle_mic
        self.on_show_window = on_show_window
        self.on_open_tab = on_open_tab
        self.on_quit = on_quit
        self.enable_tray = enable_tray
        self.enable_live_notifications = enable_live_notifications

        self._icon_dir = ensure_status_icons()
        self._conn: Gio.DBusConnection | None = None
        self._sni_bus_name = f"org.kde.StatusNotifierItem-{os.getpid()}-1"
        self._sni_owner_id = 0
        self._ind_owner_id = 0
        self._menu_revision = 1
        self._notif_id = 0
        self._watcher_sub_id = 0

        self._state: dict[str, Any] = {
            "state": "ready",
            "short_label": "Listo",
            "title": "No Hands PC · Listo",
            "detail": "Esperando orden",
            "provider": "Antigravity",
            "quota": "Hoy: sin consultas",
            "recording": False,
            "busy": False,
            "level": 0.0,
        }

    def start(self) -> None:
        try:
            self._conn = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        except Exception as e:
            print(f"Aviso: No se pudo conectar a la sesión D-Bus: {e}")
            return

        # 1. Publicar servicio D-Bus para la extensión nativa de GNOME Shell y scripts
        self._register_indicator_service()

        # 2. Publicar StatusNotifierItem + DBusMenu (si está habilitado)
        if self.enable_tray:
            self._register_sni()

    def _register_indicator_service(self) -> None:
        if not self._conn:
            return
        try:
            info = Gio.DBusNodeInfo.new_for_xml(_INDICATOR_XML)
            self._conn.register_object(
                INDICATOR_OBJECT_PATH,
                info.interfaces[0],
                self._on_indicator_call,
                None,
                None,
            )
            self._ind_owner_id = Gio.bus_own_name_on_connection(
                self._conn,
                INDICATOR_BUS_NAME,
                Gio.BusNameOwnerFlags.REPLACE,
                None,
                None,
            )
        except Exception as e:
            print(f"Aviso registrando servicio D-Bus del indicador: {e}")

    def _register_sni(self) -> None:
        if not self._conn:
            return
        try:
            sni_info = Gio.DBusNodeInfo.new_for_xml(_SNI_XML)
            menu_info = Gio.DBusNodeInfo.new_for_xml(_DBUSMENU_XML)

            self._conn.register_object(
                "/StatusNotifierItem",
                sni_info.interfaces[0],
                self._on_sni_call,
                self._on_sni_get_prop,
                None,
            )
            self._conn.register_object(
                "/MenuBar",
                menu_info.interfaces[0],
                self._on_menu_call,
                self._on_menu_get_prop,
                None,
            )

            self._sni_owner_id = Gio.bus_own_name_on_connection(
                self._conn,
                self._sni_bus_name,
                Gio.BusNameOwnerFlags.NONE,
                lambda *_: self._announce_to_watcher(),
                None,
            )

            # Re-registrar si el panel o AppIndicator se reinicia
            self._watcher_sub_id = self._conn.signal_subscribe(
                "org.freedesktop.DBus",
                "org.freedesktop.DBus",
                "NameOwnerChanged",
                "/org/freedesktop/DBus",
                "org.kde.StatusNotifierWatcher",
                Gio.DBusSignalFlags.NONE,
                lambda _c, _s, _p, _i, _sig, params: self._on_watcher_changed(params),
            )
        except Exception as e:
            print(f"Aviso registrando StatusNotifierItem: {e}")

    def _on_watcher_changed(self, params: GLib.Variant) -> None:
        try:
            _name, _old_owner, new_owner = params.unpack()
            if new_owner:
                self._announce_to_watcher()
        except Exception:
            pass

    def _announce_to_watcher(self) -> None:
        if not self._conn:
            return
        try:
            self._conn.call(
                "org.kde.StatusNotifierWatcher",
                "/StatusNotifierWatcher",
                "org.kde.StatusNotifierWatcher",
                "RegisterStatusNotifierItem",
                GLib.Variant("(s)", (self._sni_bus_name,)),
                None,
                Gio.DBusCallFlags.NONE,
                2000,
                None,
                None,
            )
        except Exception:
            pass

    def set_preferences(self, enable_tray: bool, enable_live_notifications: bool) -> None:
        self.enable_live_notifications = enable_live_notifications
        if enable_tray and not self.enable_tray and self._conn and not self._sni_owner_id:
            self.enable_tray = True
            self._register_sni()
        else:
            self.enable_tray = enable_tray
            if self._conn and self._sni_owner_id:
                try:
                    self._conn.emit_signal(
                        None,
                        "/StatusNotifierItem",
                        "org.kde.StatusNotifierItem",
                        "NewStatus",
                        GLib.Variant("(s)", ("Active" if enable_tray else "Passive",)),
                    )
                except Exception:
                    pass

    def update_state(
        self,
        state: str,
        title: str,
        detail: str = "",
        provider: str | None = None,
        quota: str | None = None,
        short_label: str | None = None,
        notify_live: bool = False,
    ) -> None:
        norm = state if state in _STATE_BADGE_COLORS else "ready"
        if short_label is None:
            short_map = {
                "ready": "Listo",
                "recording": "Grabando",
                "transcribing": "Transcribiendo…",
                "thinking": "Pensando…",
                "executing": "Ejecutando…",
                "success": "Listo",
                "cancelled": "Cancelado",
                "error": "Error",
            }
            short_label = short_map.get(norm, "Listo")

        self._state.update({
            "state": norm,
            "short_label": short_label,
            "title": title,
            "detail": detail or "",
            "recording": norm == "recording",
            "busy": norm in ("transcribing", "thinking", "executing"),
        })
        if provider is not None:
            self._state["provider"] = provider
        if quota is not None:
            self._state["quota"] = quota

        GLib.idle_add(self._emit_updates_idle, notify_live)

    def _emit_updates_idle(self, notify_live: bool) -> bool:
        if self._conn:
            # Notificar a StatusNotifierItem
            if self._sni_owner_id:
                try:
                    self._conn.emit_signal(
                        None,
                        "/StatusNotifierItem",
                        "org.kde.StatusNotifierItem",
                        "NewIcon",
                        None,
                    )
                    self._conn.emit_signal(
                        None,
                        "/StatusNotifierItem",
                        "org.kde.StatusNotifierItem",
                        "NewToolTip",
                        None,
                    )
                    self._conn.emit_signal(
                        None,
                        "/StatusNotifierItem",
                        "org.kde.StatusNotifierItem",
                        "XAyatanaNewLabel",
                        GLib.Variant("(ss)", (self._compact_panel_text(), "No Hands PC")),
                    )
                    self._menu_revision += 1
                    self._conn.emit_signal(
                        None,
                        "/MenuBar",
                        "com.canonical.dbusmenu",
                        "LayoutUpdated",
                        GLib.Variant("(ui)", (self._menu_revision, 0)),
                    )
                except Exception:
                    pass

            # Notificar a la extensión nativa de GNOME Shell
            try:
                self._conn.emit_signal(
                    None,
                    INDICATOR_OBJECT_PATH,
                    INDICATOR_BUS_NAME,
                    "StateChanged",
                    GLib.Variant("(a{sv})", (self._state_as_gvdict(),)),
                )
            except Exception:
                pass

            # Notificación reemplazable en vivo (funciona en cualquier escritorio Linux sin extensiones)
            if notify_live and self.enable_live_notifications:
                self._send_live_notification()

        return False

    def emit_audio_level(self, level: float) -> None:
        """Emite el nivel real del micrófono (0.0..1.0) al indicador del panel superior."""
        lvl = max(0.0, min(1.0, float(level)))
        self._state["level"] = lvl
        if not self._conn:
            return
        GLib.idle_add(self._emit_level_idle, lvl)

    def _emit_level_idle(self, lvl: float) -> bool:
        if self._conn:
            try:
                self._conn.emit_signal(
                    None,
                    INDICATOR_OBJECT_PATH,
                    INDICATOR_BUS_NAME,
                    "LevelChanged",
                    GLib.Variant("(d)", (lvl,)),
                )
            except Exception:
                pass
        return False

    def _compact_panel_text(self) -> str:
        st = self._state["state"]
        if st in ("recording", "transcribing", "thinking", "executing", "error"):
            return self._state["short_label"]
        return ""

    def _state_as_gvdict(self) -> dict[str, GLib.Variant]:
        return {
            "state": GLib.Variant("s", str(self._state["state"])),
            "short_label": GLib.Variant("s", str(self._state["short_label"])),
            "title": GLib.Variant("s", str(self._state["title"])),
            "detail": GLib.Variant("s", str(self._state["detail"])),
            "provider": GLib.Variant("s", str(self._state["provider"])),
            "quota": GLib.Variant("s", str(self._state["quota"])),
            "recording": GLib.Variant("b", bool(self._state["recording"])),
            "busy": GLib.Variant("b", bool(self._state["busy"])),
            "level": GLib.Variant("d", float(self._state.get("level", 0.0))),
        }

    def _send_live_notification(self) -> None:
        if not self._conn:
            return
        st = self._state["state"]
        icon = str(self._icon_dir / f"nohandspc-{st}.svg")
        summary = f"No Hands PC — {self._state['title']}"
        body = self._state["detail"] or f"Proveedor: {self._state['provider']}"
        timeout_ms = 0 if st in ("recording", "transcribing", "thinking", "executing") else 2800
        urgency = 2 if st == "recording" else (1 if st == "error" else 0)
        hints = {
            "transient": GLib.Variant("b", st in ("recording", "transcribing", "thinking", "executing")),
            "urgency": GLib.Variant("y", urgency),
            "category": GLib.Variant("s", "device"),
        }
        try:
            self._conn.call(
                "org.freedesktop.Notifications",
                "/org/freedesktop/Notifications",
                "org.freedesktop.Notifications",
                "Notify",
                GLib.Variant(
                    "(susssasa{sv}i)",
                    (
                        "No Hands PC",
                        self._notif_id,
                        icon,
                        summary,
                        body,
                        [],
                        hints,
                        timeout_ms,
                    ),
                ),
                GLib.VariantType("(u)"),
                Gio.DBusCallFlags.NONE,
                1500,
                None,
                self._on_notify_done,
            )
        except Exception:
            pass

    def _on_notify_done(self, conn: Gio.DBusConnection, res: Gio.AsyncResult) -> None:
        try:
            ret = conn.call_finish(res)
            if ret:
                self._notif_id = int(ret.unpack()[0])
        except Exception:
            pass

    def _on_indicator_call(self, _conn, _sender, _path, _iface, method, params, invocation):
        if method == "GetState":
            invocation.return_value(GLib.Variant("(a{sv})", (self._state_as_gvdict(),)))
        elif method == "ToggleMic":
            GLib.idle_add(lambda: self.on_toggle_mic() or False)
            invocation.return_value(None)
        elif method == "ShowWindow":
            GLib.idle_add(lambda: self.on_show_window() or False)
            invocation.return_value(None)
        elif method == "OpenTab":
            tab = params.unpack()[0]
            GLib.idle_add(lambda: self.on_open_tab(tab) or False)
            invocation.return_value(None)
        elif method == "Quit":
            GLib.idle_add(lambda: self.on_quit() or False)
            invocation.return_value(None)
        else:
            invocation.return_dbus_error("org.freedesktop.DBus.Error.UnknownMethod", method)

    def _on_sni_get_prop(self, _conn, _sender, _path, _iface, prop_name):
        st = self._state["state"]
        icon_name = f"nohandspc-{st}"
        if prop_name == "Category":
            return GLib.Variant("s", "ApplicationStatus")
        if prop_name == "Id":
            return GLib.Variant("s", "nohandspc")
        if prop_name == "Title":
            return GLib.Variant("s", "No Hands PC")
        if prop_name == "Status":
            return GLib.Variant("s", "Active" if self.enable_tray else "Passive")
        if prop_name == "IconName":
            return GLib.Variant("s", icon_name)
        if prop_name == "IconThemePath":
            return GLib.Variant("s", str(self._icon_dir))
        if prop_name == "AttentionIconName":
            return GLib.Variant("s", "nohandspc-recording")
        if prop_name == "Menu":
            return GLib.Variant("o", "/MenuBar")
        if prop_name == "ItemIsMenu":
            return GLib.Variant("b", False)
        if prop_name == "ToolTip":
            tip_body = f"{self._state['provider']} · {self._state['detail']}\n{self._state['quota']}".strip()
            return GLib.Variant("(sa(iiay)ss)", (icon_name, [], self._state["title"], tip_body))
        if prop_name == "XAyatanaLabel":
            return GLib.Variant("s", self._compact_panel_text())
        if prop_name == "XAyatanaLabelGuide":
            return GLib.Variant("s", "● Grabando")
        return None

    def _on_sni_call(self, _conn, _sender, _path, _iface, method, _params, invocation):
        if method in ("Activate", "SecondaryActivate"):
            GLib.idle_add(lambda: self.on_toggle_mic() or False)
            invocation.return_value(None)
        elif method in ("ContextMenu", "Scroll"):
            invocation.return_value(None)
        else:
            invocation.return_dbus_error("org.freedesktop.DBus.Error.UnknownMethod", method)

    def _menu_items(self) -> list[tuple[int, dict[str, GLib.Variant]]]:
        mic_label = "Detener y ejecutar" if self._state["recording"] else "Hablar ahora"
        return [
            (1, {"label": GLib.Variant("s", f"{self._state['short_label']} · {self._state['provider']}"), "enabled": GLib.Variant("b", False)}),
            (2, {"label": GLib.Variant("s", self._state["quota"] or "Consumo: —"), "enabled": GLib.Variant("b", False)}),
            (3, {"type": GLib.Variant("s", "separator")}),
            (10, {"label": GLib.Variant("s", mic_label), "enabled": GLib.Variant("b", True)}),
            (11, {"label": GLib.Variant("s", "Mostrar / Ocultar panel"), "enabled": GLib.Variant("b", True)}),
            (12, {"label": GLib.Variant("s", "Actividad en vivo"), "enabled": GLib.Variant("b", True)}),
            (13, {"label": GLib.Variant("s", "Consumo y cuota"), "enabled": GLib.Variant("b", True)}),
            (14, {"label": GLib.Variant("s", "Ajustes y cuenta"), "enabled": GLib.Variant("b", True)}),
            (19, {"type": GLib.Variant("s", "separator")}),
            (20, {"label": GLib.Variant("s", "Salir"), "enabled": GLib.Variant("b", True)}),
        ]

    def _build_layout(self, parent_id: int) -> GLib.Variant:
        if parent_id != 0:
            return GLib.Variant("(ia{sv}av)", (parent_id, {}, []))
        children = [
            GLib.Variant("(ia{sv}av)", (item_id, props, []))
            for item_id, props in self._menu_items()
        ]
        return GLib.Variant(
            "(ia{sv}av)",
            (0, {"children-display": GLib.Variant("s", "submenu")}, children),
        )

    def _on_menu_get_prop(self, _conn, _sender, _path, _iface, prop_name):
        if prop_name == "Version":
            return GLib.Variant("u", 3)
        if prop_name == "TextDirection":
            return GLib.Variant("s", "ltr")
        if prop_name == "Status":
            return GLib.Variant("s", "normal")
        return None

    def _on_menu_call(self, _conn, _sender, _path, _iface, method, params, invocation):
        if method == "GetLayout":
            parent_id, _depth, _props = params.unpack()
            invocation.return_value(GLib.Variant("(u(ia{sv}av))", (self._menu_revision, self._build_layout(parent_id))))
        elif method == "GetGroupProperties":
            ids, _props = params.unpack()
            item_map = dict(self._menu_items())
            out = [(i, item_map[i]) for i in ids if i in item_map]
            invocation.return_value(GLib.Variant("(a(ia{sv}))", (out,)))
        elif method == "GetProperty":
            item_id, name = params.unpack()
            item_map = dict(self._menu_items())
            val = item_map.get(item_id, {}).get(name, GLib.Variant("s", ""))
            invocation.return_value(GLib.Variant("(v)", (val,)))
        elif method == "Event":
            item_id, event_id, _data, _ts = params.unpack()
            if event_id == "clicked":
                if item_id == 10:
                    GLib.idle_add(lambda: self.on_toggle_mic() or False)
                elif item_id == 11:
                    GLib.idle_add(lambda: self.on_show_window() or False)
                elif item_id == 12:
                    GLib.idle_add(lambda: self.on_open_tab("activity") or False)
                elif item_id == 13:
                    GLib.idle_add(lambda: self.on_open_tab("usage") or False)
                elif item_id == 14:
                    GLib.idle_add(lambda: self.on_open_tab("settings") or False)
                elif item_id == 20:
                    GLib.idle_add(lambda: self.on_quit() or False)
            invocation.return_value(None)
        elif method == "EventGroup":
            invocation.return_value(GLib.Variant("(ai)", ([],)))
        elif method == "AboutToShow":
            invocation.return_value(GLib.Variant("(b)", (True,)))
        elif method == "AboutToShowGroup":
            invocation.return_value(GLib.Variant("(aiai)", ([], [])))
        else:
            invocation.return_dbus_error("org.freedesktop.DBus.Error.UnknownMethod", method)

    def shutdown(self) -> None:
        if self._conn and self._watcher_sub_id:
            try:
                self._conn.signal_unsubscribe(self._watcher_sub_id)
            except Exception:
                pass
            self._watcher_sub_id = 0
        if self._sni_owner_id:
            Gio.bus_unown_name(self._sni_owner_id)
            self._sni_owner_id = 0
        if self._ind_owner_id:
            Gio.bus_unown_name(self._ind_owner_id)
            self._ind_owner_id = 0
