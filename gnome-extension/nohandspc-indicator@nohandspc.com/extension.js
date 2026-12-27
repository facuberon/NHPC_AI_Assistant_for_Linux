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
    <signal name="LevelChanged">
      <arg name="level" type="d"/>
    </signal>
  </interface>
</node>
`;

const NoHandsProxy = Gio.DBusProxy.makeProxyWrapper(IFACE_XML);

const WING_BARS = 6; // 6 barras a izquierda + núcleo Jarvis central + 6 barras a derecha

function hslToRgb(h, s, l) {
    const hue = ((h % 1) + 1) % 1;
    const q = l < 0.5 ? l * (1 + s) : l + s - l * s;
    const p = 2 * l - q;
    const f = t => {
        let u = ((t % 1) + 1) % 1;
        if (u < 1 / 6) return p + (q - p) * 6 * u;
        if (u < 1 / 2) return q;
        if (u < 2 / 3) return p + (q - p) * (2 / 3 - u) * 6;
        return p;
    };
    return [f(hue + 1 / 3), f(hue), f(hue - 1 / 3)];
}

export default class NoHandsPCIndicatorExtension extends Extension {
    enable() {
        this._animId = 0;
        this._animIntervalMs = 0;
        this._state = 'offline';
        this._phase = 0.0;
        this._stateElapsed = 0.0;
        this._targetLevel = 0.0;
        this._smoothLevel = 0.0;
        this._wingTrail = new Array(WING_BARS).fill(0.08);
        this._wingBars = new Array(WING_BARS).fill(0.15);

        this._button = new PanelMenu.Button(0.5, 'No Hands PC', false);
        this._pill = new St.BoxLayout({
            style_class: 'nhpc-pill nhpc-pill-offline',
            y_align: Clutter.ActorAlign.CENTER,
        });

        // Píldora puramente visual estilo Jarvis (sin texto estático en la barra superior)
        this._canvas = new St.DrawingArea({
            style_class: 'nhpc-canvas',
            width: 32,
            height: 22,
            y_align: Clutter.ActorAlign.CENTER,
        });
        this._canvas.connect('repaint', area => this._onRepaint(area));
        this._pill.add_child(this._canvas);
        this._button.add_child(this._pill);

        // Clic central alterna el micrófono al instante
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

        const openItem = new PopupMenu.PopupMenuItem('Abrir panel');
        openItem.connect('activate', () => this._call('ShowWindow'));
        this._button.menu.addMenuItem(openItem);

        const actItem = new PopupMenu.PopupMenuItem('Actividad en vivo');
        actItem.connect('activate', () => this._callTab('activity'));
        this._button.menu.addMenuItem(actItem);

        const usageItem = new PopupMenu.PopupMenuItem('Consumo y cuota');
        usageItem.connect('activate', () => this._callTab('usage'));
        this._button.menu.addMenuItem(usageItem);

        const setItem = new PopupMenu.PopupMenuItem('Ajustes y modelos');
        setItem.connect('activate', () => this._callTab('settings'));
        this._button.menu.addMenuItem(setItem);

        this._button.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
        const quitItem = new PopupMenu.PopupMenuItem('Salir');
        quitItem.connect('activate', () => this._call('Quit'));
        this._button.menu.addMenuItem(quitItem);

        // Ubicado en la zona central junto al reloj y calendario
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
        this._lvlSigId = this._proxy.connectSignal('LevelChanged', (_proxy, _sender, [level]) => {
            this._onAudioLevel(level);
        });
        this._ownerId = this._proxy.connect('notify::g-name-owner', () => {
            if (this._proxy.g_name_owner)
                this._refreshState();
            else
                this._setOffline();
        });
    }

    _onAudioLevel(level) {
        const clamped = Math.max(0.0, Math.min(1.0, Number(level) || 0.0));
        this._targetLevel = clamped;
        // Propagar onda de voz desde el núcleo central hacia ambos extremos
        for (let i = WING_BARS - 1; i > 0; i--)
            this._wingTrail[i] = this._wingTrail[i - 1] * 0.92;
        this._wingTrail[0] = clamped;
    }

    _setAnimRate(intervalMs) {
        if (intervalMs <= 0) {
            this._stopAnim();
            return;
        }
        if (this._animId && this._animIntervalMs === intervalMs)
            return;
        this._stopAnim();
        this._animIntervalMs = intervalMs;
        const dt = intervalMs / 1000.0;
        this._animId = GLib.timeout_add(GLib.PRIORITY_DEFAULT, intervalMs, () => {
            if (!this._canvas)
                return GLib.SOURCE_REMOVE;
            this._phase += dt;
            this._stateElapsed += dt;
            const k = this._targetLevel > this._smoothLevel ? 0.56 : 0.24;
            this._smoothLevel += (this._targetLevel - this._smoothLevel) * k;
            this._canvas.queue_repaint();
            return GLib.SOURCE_CONTINUE;
        });
    }

    _stopAnim() {
        if (this._animId) {
            GLib.source_remove(this._animId);
            this._animId = 0;
        }
        this._animIntervalMs = 0;
    }

    _drawCapsule(cr, cx, cy, w, h) {
        const halfH = Math.max(w * 0.5, h * 0.5);
        const r = w * 0.5;
        cr.newSubPath();
        cr.arc(cx, cy - halfH + r, r, Math.PI, 0);
        cr.arc(cx, cy + halfH - r, r, 0, Math.PI);
        cr.closePath();
        cr.fill();
    }

    _drawSegmentedRing(cr, cx, cy, radius, lineW, segments, rot, gapRad, r, g, b, a) {
        const step = (Math.PI * 2) / segments;
        cr.setSourceRGBA(r, g, b, a);
        cr.setLineWidth(lineW);
        for (let s = 0; s < segments; s++) {
            const a0 = rot + s * step + gapRad * 0.5;
            const a1 = rot + (s + 1) * step - gapRad * 0.5;
            cr.newSubPath();
            cr.arc(cx, cy, radius, a0, a1);
            cr.stroke();
        }
    }

    _drawJarvisCore(cr, cx, cy, t, energy, hueShift, speed) {
        const [r1, g1, b1] = hslToRgb(hueShift, 0.92, 0.60);
        const [r2, g2, b2] = hslToRgb(hueShift + 0.18, 0.95, 0.62);
        const [r3, g3, b3] = hslToRgb(hueShift + 0.42, 0.90, 0.64);

        // Halo ambiental holográfico
        const haloR = 7.4 + energy * 3.2;
        cr.setSourceRGBA(r1, g1, b1, 0.16 + energy * 0.16);
        cr.arc(cx, cy, haloR, 0, Math.PI * 2);
        cr.fill();

        // Anillo exterior segmentado girando en sentido horario
        this._drawSegmentedRing(
            cr, cx, cy,
            7.4 + energy * 1.3, 1.35, 3,
            t * speed, 0.52,
            r1, g1, b1, 0.92
        );

        // Anillo medio girando en sentido antihorario en segundo color
        this._drawSegmentedRing(
            cr, cx, cy,
            4.8 + energy * 0.9, 1.25, 2,
            -t * speed * 1.45 + 0.7, 0.85,
            r2, g2, b2, 0.95
        );

        // Núcleo central luminoso pulsante
        const coreR = 2.0 + energy * 1.2 + 0.28 * Math.sin(t * 5.0);
        cr.setSourceRGBA(r3, g3, b3, 0.40);
        cr.arc(cx, cy, coreR + 1.2, 0, Math.PI * 2);
        cr.fill();

        cr.setSourceRGBA(0.96, 0.99, 1.0, 0.96);
        cr.arc(cx, cy, coreR * 0.72, 0, Math.PI * 2);
        cr.fill();
    }

    _onRepaint(area) {
        const cr = area.get_context();
        const [width, height] = area.get_surface_size();
        const cx = width * 0.5;
        const cy = height * 0.5;
        const st = this._state;
        const t = this._phase;

        if (st === 'offline') {
            this._drawSegmentedRing(cr, cx, cy, 6.2, 1.2, 3, 0.4, 0.6, 0.52, 0.56, 0.64, 0.52);
            cr.setSourceRGBA(0.55, 0.60, 0.68, 0.55);
            cr.arc(cx, cy, 1.8, 0, Math.PI * 2);
            cr.fill();
            cr.$dispose();
            return;
        }

        if (st === 'ready') {
            // Núcleo Jarvis en reposo vivo: rotación suave cian <-> índigo <-> ámbar sutil
            const breath = 0.08 + 0.06 * Math.sin(t * 1.8);
            const hue = 0.52 + 0.06 * Math.sin(t * 0.65);
            this._drawJarvisCore(cr, cx, cy, t, breath, hue, 0.95);
            // Dos micro-barras laterales suaves como alas del HUD
            for (const dir of [-1, 1]) {
                for (let i = 0; i < 2; i++) {
                    const bx = cx + dir * (11.5 + i * 3.6);
                    const bh = (i === 0 ? 6.0 : 3.6) + Math.sin(t * 2.2 - i) * 0.9;
                    const [rr, gg, bb] = hslToRgb(hue + i * 0.14, 0.85, 0.60);
                    cr.setSourceRGBA(rr, gg, bb, i === 0 ? 0.62 : 0.36);
                    this._drawCapsule(cr, bx, cy, 1.9, bh);
                }
            }
            cr.$dispose();
            return;
        }

        if (st === 'recording') {
            // MODO ESCUCHANDO A LO JARVIS: núcleo arc central + 12 barras espectrales multicolor reactivas a la voz
            const energy = Math.min(1.0, 0.18 + this._smoothLevel * 0.95);
            const baseHue = 0.52 - Math.min(0.48, this._smoothLevel * 0.46) + 0.05 * Math.sin(t * 2.4);

            // Alas espectrales simétricas (izquierda y derecha)
            for (let i = 0; i < WING_BARS; i++) {
                const decay = 1.0 - (i / WING_BARS) * 0.42;
                const trail = this._wingTrail[i] || 0.05;
                const live = Math.max(this._smoothLevel * 0.78, trail);
                const ripple = 0.14 + 0.08 * Math.sin(t * 8.5 - i * 0.9);
                const target = Math.min(1.0, Math.max(0.14, (ripple + live * (0.85 + 0.25 * Math.cos(t * 13.0 + i))) * decay));
                this._wingBars[i] += (target - this._wingBars[i]) * 0.46;

                const h = 3.2 + this._wingBars[i] * (height - 4.4);
                // Gradiente multicolor dinámico desde el núcleo hacia afuera: cian -> azul -> violeta -> coral/dorado en picos
                const hue = (0.53 + i * 0.075 + t * 0.14 - live * 0.22);
                const [r, g, b] = hslToRgb(hue, 0.95, 0.56 + live * 0.12);
                const alpha = 0.65 + this._wingBars[i] * 0.35;

                for (const dir of [-1, 1]) {
                    const bx = cx + dir * (13.0 + i * 4.7);
                    if (this._wingBars[i] > 0.52) {
                        cr.setSourceRGBA(r, g, b, 0.24);
                        this._drawCapsule(cr, bx, cy, 4.4, h + 2.4);
                    }
                    cr.setSourceRGBA(r, g, b, alpha);
                    this._drawCapsule(cr, bx, cy, 2.3, h);
                }
            }

            // Núcleo Jarvis central brillante reactivo al volumen
            this._drawJarvisCore(cr, cx, cy, t, energy, baseHue, 3.2 + energy * 2.4);
            cr.$dispose();
            return;
        }

        if (st === 'thinking' || st === 'transcribing') {
            // MODO PENSANDO A LO JARVIS: doble cinta neuronal multicolor + 3 partículas orbitales + núcleo acelerado
            const fast = st === 'thinking' ? 1.0 : 0.78;
            const span = width * 0.42;

            // Dos ondas holográficas entrelazadas de colores cambiantes (cian -> índigo -> violeta -> ámbar)
            for (let waveIdx = 0; waveIdx < 2; waveIdx++) {
                const steps = 26;
                const phaseOff = waveIdx * Math.PI;
                for (let k = 0; k < steps; k++) {
                    const u = k / (steps - 1); // 0..1
                    const x = cx - span + u * span * 2.0;
                    const env = Math.sin(u * Math.PI);
                    const y = cy + Math.sin(u * Math.PI * 3.0 - t * 6.2 * fast + phaseOff) * 5.8 * env;
                    const hue = (0.52 + u * 0.42 + t * 0.26 + waveIdx * 0.18);
                    const [r, g, b] = hslToRgb(hue, 0.96, 0.62);
                    const rad = (1.15 + 0.95 * env) * (waveIdx === 0 ? 1.0 : 0.85);
                    cr.setSourceRGBA(r, g, b, 0.24 + 0.65 * env);
                    cr.arc(x, y, rad, 0, Math.PI * 2);
                    cr.fill();
                }
            }

            // 3 orbes luminosos tipo cometa orbitando en trayectoria Lissajous
            for (let p = 0; p < 3; p++) {
                const ang = t * 3.8 * fast + p * (Math.PI * 2 / 3);
                const px = cx + Math.sin(ang) * (span * 0.92);
                const py = cy + Math.sin(ang * 2.0) * 5.0;
                const [r, g, b] = hslToRgb(0.54 + p * 0.24 + t * 0.22, 1.0, 0.66);
                cr.setSourceRGBA(r, g, b, 0.30);
                cr.arc(px, py, 3.8, 0, Math.PI * 2);
                cr.fill();
                cr.setSourceRGBA(1.0, 1.0, 1.0, 0.95);
                cr.arc(px, py, 1.35, 0, Math.PI * 2);
                cr.fill();
            }

            // Núcleo central Jarvis girando rápido
            const coreHue = 0.56 + 0.22 * Math.sin(t * 1.9);
            this._drawJarvisCore(cr, cx, cy, t, 0.55 + 0.2 * Math.sin(t * 6.0), coreHue, 5.2);
            cr.$dispose();
            return;
        }

        if (st === 'executing') {
            // MODO EJECUTANDO: pulsos expansivos neón cian -> esmeralda -> dorado desde el núcleo
            const span = width * 0.43;
            for (let p = 0; p < 3; p++) {
                const prog = (t * 2.1 + p / 3.0) % 1.0;
                const dist = prog * span;
                const alpha = (1.0 - prog) * 0.92;
                const [r, g, b] = hslToRgb(0.50 - prog * 0.32, 0.95, 0.60);
                for (const dir of [-1, 1]) {
                    cr.setSourceRGBA(r, g, b, alpha * 0.32);
                    this._drawCapsule(cr, cx + dir * dist, cy, 4.2, 11.0 * (1.0 - prog * 0.45));
                    cr.setSourceRGBA(r, g, b, alpha);
                    this._drawCapsule(cr, cx + dir * dist, cy, 2.2, 8.5 * (1.0 - prog * 0.45));
                }
            }
            this._drawJarvisCore(cr, cx, cy, t, 0.72, 0.46, 6.0);
            cr.$dispose();
            return;
        }

        if (st === 'success') {
            // RESPUESTA COMPLETADA: doble onda holográfica esmeralda-cian + tilde luminosa
            const p = Math.min(1.0, this._stateElapsed / 0.7);
            const r1 = 5.0 + p * 12.0;
            const a1 = Math.max(0.0, 0.78 * (1.0 - p));
            if (a1 > 0.02) {
                cr.setSourceRGBA(0.18, 0.92, 0.68, a1);
                cr.setLineWidth(1.6);
                cr.arc(cx, cy, r1, 0, Math.PI * 2);
                cr.stroke();
            }
            const p2 = Math.min(1.0, Math.max(0.0, (this._stateElapsed - 0.14) / 0.7));
            const a2 = Math.max(0.0, 0.65 * (1.0 - p2));
            if (p2 > 0 && a2 > 0.02) {
                cr.setSourceRGBA(0.14, 0.84, 0.94, a2);
                cr.setLineWidth(1.3);
                cr.arc(cx, cy, 4.5 + p2 * 13.5, 0, Math.PI * 2);
                cr.stroke();
            }
            cr.setSourceRGBA(0.18, 0.88, 0.64, 0.24);
            cr.arc(cx, cy, 7.6, 0, Math.PI * 2);
            cr.fill();

            cr.setSourceRGBA(0.30, 0.98, 0.74, 1.0);
            cr.setLineWidth(2.1);
            cr.moveTo(cx - 4.0, cy + 0.3);
            cr.lineTo(cx - 1.1, cy + 3.2);
            cr.lineTo(cx + 4.4, cy - 3.2);
            cr.stroke();
            cr.$dispose();
            return;
        }

        // ERROR / CANCELADO: micro-sacudida holográfica roja o ámbar
        const shakeX = this._stateElapsed < 0.55
            ? Math.sin(this._stateElapsed * 44.0) * 2.6 * (1.0 - this._stateElapsed / 0.55)
            : 0.0;
        const hue = st === 'error' ? 0.0 : 0.11;
        this._drawJarvisCore(cr, cx + shakeX, cy, t, 0.45, hue, 3.6);
        cr.$dispose();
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
            // Ignore when app is closed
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
        this._state = 'offline';
        this._targetLevel = 0.0;
        this._smoothLevel = 0.0;
        this._stopAnim();
        this._pill.style_class = 'nhpc-pill nhpc-pill-offline';
        this._canvas.set_size(32, 22);
        this._statusItem.label.text = 'En reposo (clic para iniciar)';
        this._providerItem.label.text = 'IA: —';
        this._quotaItem.label.text = 'Consumo: —';
        this._micItem.label.text = 'Iniciar y hablar';
        this._canvas.queue_repaint();
    }

    _applyState(raw) {
        const get = (k, fallback) => (raw[k] ? raw[k].deepUnpack() : fallback);
        const state = get('state', 'ready');
        const title = get('title', 'Listo');
        const detail = get('detail', '');
        const provider = get('provider', '—');
        const quota = get('quota', '—');
        const recording = get('recording', false);

        if (state !== this._state) {
            this._state = state;
            this._stateElapsed = 0.0;
            if (state !== 'recording') {
                this._targetLevel = 0.0;
                this._wingTrail.fill(0.06);
            }
        }

        this._pill.style_class = `nhpc-pill nhpc-pill-${state}`;

        if (state === 'ready') {
            this._canvas.set_size(44, 22);
            this._setAnimRate(95); // Respiración holográfica suave (~10 FPS, consumo mínimo)
        } else if (state === 'recording' || state === 'thinking' || state === 'transcribing' || state === 'executing') {
            this._canvas.set_size(90, 22);
            this._setAnimRate(36); // Animación fluida ~28 FPS estilo Jarvis
        } else if (state === 'success') {
            this._canvas.set_size(46, 22);
            this._setAnimRate(36);
        } else {
            this._canvas.set_size(46, 22);
            this._setAnimRate(36);
        }

        this._statusItem.label.text = detail ? `${title} — ${detail}` : title;
        this._providerItem.label.text = `IA activa: ${provider}`;
        this._quotaItem.label.text = quota;
        this._micItem.label.text = recording ? 'Detener y enviar' : 'Hablar ahora';
        this._canvas.queue_repaint();
    }

    disable() {
        this._stopAnim();
        if (this._proxy) {
            if (this._sigId)
                this._proxy.disconnectSignal(this._sigId);
            if (this._lvlSigId)
                this._proxy.disconnectSignal(this._lvlSigId);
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
