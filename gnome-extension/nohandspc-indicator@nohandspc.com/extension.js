import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import St from 'gi://St';

import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';

const BUS_NAME = 'com.nohandspc.assistant.Indicator';
const OBJECT_PATH = '/com/nohandspc/Indicator';

const IFACE_XML = `
<node>
  <interface name="${BUS_NAME}">
    <method name="GetState">
      <arg name="state" type="a{sv}" direction="out"/>
    </method>
    <method name="ToggleMic"/>
    <method name="ShowWindow"/>
    <method name="OpenTab">
      <arg name="tab" type="s" direction="in"/>
    </method>
    <method name="Quit"/>
    <signal name="StateChanged">
      <arg name="state" type="a{sv}"/>
    </signal>
  </interface>
</node>
`;

const NoHandsProxy = Gio.DBusProxy.makeProxyWrapper(IFACE_XML);

export default class NoHandsPCIndicatorExtension extends Extension {
    enable() {
        this._pulseId = 0;
        this._pulseHigh = true;

        this._button = new PanelMenu.Button(0.5, 'No Hands PC', false);
        this._pill = new St.BoxLayout({
            style_class: 'nhpc-pill nhpc-pill-offline',
            y_align: Clutter.ActorAlign.CENTER,
        });

        this._dot = new St.Label({
            text: '●',
            y_align: Clutter.ActorAlign.CENTER,
            style_class: 'nhpc-dot nhpc-state-offline',
        });
        this._label = new St.Label({
            text: 'No Hands',
            y_align: Clutter.ActorAlign.CENTER,
            style_class: 'nhpc-label',
        });
        this._pill.add_child(this._dot);
        this._pill.add_child(this._label);
        this._button.add_child(this._pill);

        // Clic central alterna el micrófono directamente
        this._button.connect('button-press-event', (_actor, event) => {
            if (event.get_button() === 2) {
                this._call('ToggleMic');
                return Clutter.EVENT_STOP;
            }
            return Clutter.EVENT_PROPAGATE;
        });

        this._statusItem = new PopupMenu.PopupMenuItem('En reposo', {reactive: false});
        this._providerItem = new PopupMenu.PopupMenuItem('IA: —', {reactive: false});
        this._quotaItem = new PopupMenu.PopupMenuItem('Consumo: —', {reactive: false});
        this._button.menu.addMenuItem(this._statusItem);
        this._button.menu.addMenuItem(this._providerItem);
        this._button.menu.addMenuItem(this._quotaItem);
        this._button.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());

        this._micItem = new PopupMenu.PopupMenuItem('Hablar / Detener');
        this._micItem.connect('activate', () => this._call('ToggleMic'));
        this._button.menu.addMenuItem(this._micItem);

        const openItem = new PopupMenu.PopupMenuItem('Abrir No Hands PC');
        openItem.connect('activate', () => this._call('ShowWindow'));
        this._button.menu.addMenuItem(openItem);

        const actItem = new PopupMenu.PopupMenuItem('Actividad en vivo');
        actItem.connect('activate', () => this._callTab('activity'));
        this._button.menu.addMenuItem(actItem);

        const usageItem = new PopupMenu.PopupMenuItem('Consumo y cuota');
        usageItem.connect('activate', () => this._callTab('usage'));
        this._button.menu.addMenuItem(usageItem);

        const setItem = new PopupMenu.PopupMenuItem('Ajustes y cuenta');
        setItem.connect('activate', () => this._callTab('settings'));
        this._button.menu.addMenuItem(setItem);

        this._button.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
        const quitItem = new PopupMenu.PopupMenuItem('Salir');
        quitItem.connect('activate', () => this._call('Quit'));
        this._button.menu.addMenuItem(quitItem);

        // Colocar justo junto al reloj y calendario en la zona central del panel superior
        Main.panel.addToStatusArea(this.uuid, this._button, 1, 'center');

        this._proxy = new NoHandsProxy(Gio.DBus.session, BUS_NAME, OBJECT_PATH, (_proxy, error) => {
            if (error) {
                this._setOffline();
                return;
            }
            this._refreshState();
        });

        this._sigId = this._proxy.connectSignal('StateChanged', (_proxy, _sender, [stateDict]) => {
            this._applyState(stateDict);
        });
        this._ownerId = this._proxy.connect('notify::g-name-owner', () => {
            if (this._proxy.g_name_owner)
                this._refreshState();
            else
                this._setOffline();
        });
    }

    _startPulse() {
        if (this._pulseId)
            return;
        this._pulseHigh = true;
        this._pulseId = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 480, () => {
            if (!this._dot)
                return GLib.SOURCE_REMOVE;
            this._pulseHigh = !this._pulseHigh;
            this._dot.opacity = this._pulseHigh ? 255 : 95;
            return GLib.SOURCE_CONTINUE;
        });
    }

    _stopPulse() {
        if (this._pulseId) {
            GLib.source_remove(this._pulseId);
            this._pulseId = 0;
        }
        if (this._dot)
            this._dot.opacity = 255;
    }

    _call(method) {
        if (!this._proxy)
            return;
        try {
            if (this._proxy.g_name_owner) {
                this._proxy[`${method}Remote`](() => {});
            } else if (method !== 'Quit') {
                const argv = method === 'ToggleMic' ? ['nohandspc', '--toggle-mic'] : ['nohandspc'];
                Gio.Subprocess.new(argv, Gio.SubprocessFlags.NONE);
            }
        } catch (_e) {
            // Ignore when app is not running
        }
    }

    _callTab(tab) {
        if (!this._proxy)
            return;
        try {
            if (this._proxy.g_name_owner) {
                this._proxy.OpenTabRemote(tab, () => {});
            } else {
                Gio.Subprocess.new(['nohandspc', '--tab', tab], Gio.SubprocessFlags.NONE);
            }
        } catch (_e) {
            // Ignore
        }
    }

    _refreshState() {
        if (!this._proxy || !this._proxy.g_name_owner) {
            this._setOffline();
            return;
        }
        this._proxy.GetStateRemote((result, error) => {
            if (!error && result && result[0])
                this._applyState(result[0]);
        });
    }

    _setOffline() {
        this._stopPulse();
        this._pill.style_class = 'nhpc-pill nhpc-pill-offline';
        this._dot.style_class = 'nhpc-dot nhpc-state-offline';
        this._label.text = 'No Hands';
        this._statusItem.label.text = 'En reposo (clic para iniciar)';
        this._providerItem.label.text = 'IA: —';
        this._quotaItem.label.text = 'Consumo: —';
        this._micItem.label.text = 'Iniciar y hablar';
    }

    _applyState(raw) {
        const get = (k, fallback) => (raw[k] ? raw[k].deepUnpack() : fallback);
        const state = get('state', 'ready');
        const shortLabel = get('short_label', 'Listo');
        const title = get('title', 'Listo');
        const detail = get('detail', '');
        const provider = get('provider', '—');
        const quota = get('quota', '—');
        const recording = get('recording', false);

        this._pill.style_class = `nhpc-pill nhpc-pill-${state}`;
        this._dot.style_class = `nhpc-dot nhpc-state-${state}`;

        if (state === 'recording' || state === 'transcribing' || state === 'thinking' || state === 'executing') {
            this._label.text = shortLabel;
            this._startPulse();
        } else {
            this._stopPulse();
            this._label.text = state === 'success' ? 'Listo' : (state === 'error' ? 'Error' : provider);
        }

        this._statusItem.label.text = detail ? `${title} — ${detail}` : title;
        this._providerItem.label.text = `IA: ${provider}`;
        this._quotaItem.label.text = quota;
        this._micItem.label.text = recording ? 'Detener y ejecutar' : 'Hablar ahora';
    }

    disable() {
        this._stopPulse();
        if (this._proxy) {
            if (this._sigId)
                this._proxy.disconnectSignal(this._sigId);
            if (this._ownerId)
                this._proxy.disconnect(this._ownerId);
            this._proxy = null;
        }
        if (this._button) {
            this._button.destroy();
            this._button = null;
        }
    }
}
