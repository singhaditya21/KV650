// Live TFT dashboard: drawn on a canvas and shown through the display panel's emission
// (SYS-F_15_tft_display carries 0-1 UVs as the rider sees it). The layout is an original
// design, not Kawasaki's: a segmented rev bar with a shift light, big speed digits, a gear
// box, clock, odometer and trip, coolant and fuel bar gauges, and FAN, ECO and warning
// lamps. Turning the ignition on sweeps the rev bar; switching off fades the screen out.
import * as THREE from 'three';

const CODE = 'SYS-F_15_tft_display';
const W = 1024;
const H = 576;                       // 16:9, the panel's 94 x 53 mm active area
const MAX_RPM = 11000;
const AMBER_RPM = 8500;
const RED_RPM = 10000;
const SHIFT_RPM = 9800;
const TANK_L = 21;
const C = {
  bg: '#03070b', ink: '#e9f1f6', dim: '#1d2832', mid: '#6d7d8a', green: '#35d07a',
  amber: '#ffb21f', red: '#ff3b30', blue: '#3aa0ff',
};
const FONT = 'system-ui, -apple-system, "Segoe UI", sans-serif';

export class Dashboard {
  constructor(parts) {
    const p = parts.get(CODE);
    this.ok = !!p;
    if (!this.ok) return;
    this.canvas = document.createElement('canvas');
    this.canvas.width = W;
    this.canvas.height = H;
    this.ctx = this.canvas.getContext('2d');
    this.tex = new THREE.CanvasTexture(this.canvas);
    this.tex.colorSpace = THREE.SRGBColorSpace;
    this.tex.flipY = false;                        // glTF UVs put v = 0 at the top
    this.tex.anisotropy = 4;
    this.mat = p.meshes[0].material;
    this.mat.emissive = new THREE.Color(0xffffff);
    this.mat.emissiveMap = this.tex;
    this.mat.emissiveIntensity = 0;
    this.mat.needsUpdate = true;
    this.brightness = 0;
    this.onSince = null;
    this.odo = 4862.0;
    this.trip = 0;
    this.fuel = TANK_L * 0.86;
    this.acc = 0;
    this.drawn = false;
  }

  // r: rig readouts; engine and cooling: the rig's state; ignition: the key (rig.state.running).
  update(dt, r, engine, cooling, ignition) {
    if (!this.ok) return;
    // The screen is lit from ignition on until shortly after the engine has stopped.
    const lit = ignition || engine.mode !== 'off';
    if (lit && this.onSince === null) this.onSince = performance.now();
    if (!lit) this.onSince = null;
    this.brightness += ((lit ? 1 : 0) - this.brightness) * Math.min(1, dt / 0.25);
    this.mat.emissiveIntensity = 1.6 * this.brightness;

    // Distance and fuel run in real time from the dyno roller and the engine.
    const kmh = r.kmh || 0;
    this.odo += (kmh * dt) / 3600;
    this.trip += (kmh * dt) / 3600;
    if (engine.combustion) this.fuel = Math.max(0, this.fuel - (0.0001 + 8e-7 * engine.rpm * (0.2 + engine.load)) * dt);

    // Redraw at about 30 Hz while lit (a canvas upload every frame is wasted work).
    this.acc += dt;
    if (this.brightness < 0.01 && this.drawn) return;
    if (this.acc < 1 / 30 && this.drawn) return;
    this.acc = 0;
    this._draw(r, engine, cooling, ignition);
    this.tex.needsUpdate = true;
    this.drawn = true;
  }

  _draw(r, engine, cooling, ignition) {
    const g = this.ctx;
    const t = this.onSince === null ? 99 : (performance.now() - this.onSince) / 1000;
    const sweep = t < 1.6;
    // Key-on sweep: the rev bar fills to the top and back while the wordmark shows.
    const rpm = sweep ? MAX_RPM * Math.sin(Math.min(1, t / 1.6) * Math.PI) : r.rpm;

    g.fillStyle = C.bg;
    g.fillRect(0, 0, W, H);

    this._revBar(g, rpm, !sweep && rpm >= SHIFT_RPM);

    if (sweep) {
      g.fillStyle = C.ink;
      g.globalAlpha = Math.min(1, t / 0.3) * Math.min(1, (1.6 - t) / 0.3);
      g.font = `700 120px ${FONT}`;
      g.textAlign = 'center';
      g.textBaseline = 'alphabetic';
      g.fillText('KV650', W / 2, 360);
      g.font = `400 30px ${FONT}`;
      g.fillStyle = C.mid;
      g.fillText('VERSYS 650 · 649 cc PARALLEL TWIN', W / 2, 410);
      g.globalAlpha = 1;
      return;
    }

    // Speed.
    g.textBaseline = 'alphabetic';
    g.textAlign = 'right';
    g.fillStyle = C.ink;
    g.font = `700 210px ${FONT}`;
    g.fillText(String(Math.round(r.kmh || 0)), 600, 392);
    g.textAlign = 'left';
    g.font = `500 34px ${FONT}`;
    g.fillStyle = C.mid;
    g.fillText('km/h', 612, 392);

    // Gear box.
    this._roundRect(g, 760, 178, 200, 232, 18);
    g.strokeStyle = C.dim;
    g.lineWidth = 4;
    g.stroke();
    g.fillStyle = C.mid;
    g.font = `600 24px ${FONT}`;
    g.textAlign = 'center';
    g.fillText('GEAR', 860, 214);
    const neutral = !r.gear;
    g.fillStyle = neutral ? C.green : C.ink;
    g.font = `700 170px ${FONT}`;
    g.fillText(neutral ? 'N' : String(r.gear), 860, 384);

    // Left column: clock, ECO, warning lamps while the engine isn't running.
    const now = new Date();
    g.textAlign = 'left';
    g.fillStyle = C.ink;
    g.font = `600 46px ${FONT}`;
    g.fillText(`${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`, 44, 230);
    const eco = engine.combustion && engine.load < 0.35 && engine.rpm > 1800 && engine.rpm < 6000 && r.gear;
    const lamps = [];
    if (eco) lamps.push(['ECO', C.green]);
    if (cooling.fanOn) lamps.push(['FAN', C.amber]);
    if (engine.mode !== 'running' && ignition) lamps.push(['OIL', C.red], ['BATT', C.red]);
    if (cooling.temp >= 115) lamps.push(['TEMP', C.red]);
    lamps.forEach(([label, col], i) => this._lamp(g, 44 + (i % 2) * 112, 262 + Math.floor(i / 2) * 58, label, col));

    // Bottom strip: odometer and trip, coolant and fuel gauges.
    g.fillStyle = C.dim;
    g.fillRect(36, 440, W - 72, 3);
    g.fillStyle = C.mid;
    g.font = `500 24px ${FONT}`;
    g.fillText('ODO', 44, 486);
    g.fillText('TRIP A', 44, 532);
    g.fillStyle = C.ink;
    g.font = `600 32px ${FONT}`;
    g.fillText(`${Math.floor(this.odo).toLocaleString('en-IN')} km`, 140, 488);
    g.fillText(`${this.trip.toFixed(1)} km`, 140, 534);

    const tempFrac = Math.min(1, Math.max(0, (cooling.temp - 40) / (120 - 40)));
    this._barGauge(g, 470, 474, 'C', 'H', tempFrac, cooling.temp >= 110 ? C.red : C.blue,
      `${Math.round(cooling.temp)}°C`);
    this._barGauge(g, 750, 474, 'E', 'F', this.fuel / TANK_L, this.fuel < 3.5 ? C.amber : C.ink,
      `${this.fuel.toFixed(1)} L`);
  }

  _revBar(g, rpm, flash) {
    const n = 44;
    const x0 = 40;
    const x1 = W - 40;
    const gap = 5;
    const segW = (x1 - x0 - gap * (n - 1)) / n;
    const blinkOff = flash && Math.floor(performance.now() / 60) % 2 === 0;
    for (let i = 0; i < n; i++) {
      const segRpm = ((i + 1) / n) * MAX_RPM;
      const h = 34 + (i / (n - 1)) * 46;               // the bar rises towards the redline
      const x = x0 + i * (segW + gap);
      const lit = rpm >= segRpm - MAX_RPM / n / 2 && !blinkOff;
      let col = segRpm > RED_RPM ? C.red : segRpm > AMBER_RPM ? C.amber : C.ink;
      g.fillStyle = lit ? col : segRpm > RED_RPM ? '#3a1210' : C.dim;
      g.fillRect(x, 110 - h, segW, h);
    }
    g.fillStyle = C.mid;
    g.font = `500 22px ${FONT}`;
    g.textAlign = 'center';
    g.textBaseline = 'alphabetic';
    for (let k = 0; k <= 11; k++) g.fillText(String(k), x0 + (k / 11) * (x1 - x0), 140);
    g.textAlign = 'right';
    g.font = `500 18px ${FONT}`;
    g.fillText('x1000 r/min', x1, 166);
  }

  _barGauge(g, x, y, lo, hi, frac, col, value) {
    const n = 8;
    const segW = 22;
    const gap = 5;
    g.font = `600 22px ${FONT}`;
    g.textAlign = 'left';
    g.fillStyle = C.mid;
    g.fillText(lo, x, y + 26);
    for (let i = 0; i < n; i++) {
      g.fillStyle = (i + 0.5) / n <= frac ? col : C.dim;
      g.fillRect(x + 26 + i * (segW + gap), y + 4, segW, 26);
    }
    g.fillStyle = C.mid;
    g.fillText(hi, x + 30 + n * (segW + gap), y + 26);
    g.fillStyle = C.ink;
    g.font = `600 26px ${FONT}`;
    g.fillText(value, x + 26, y + 66);
  }

  _lamp(g, x, y, label, col) {
    this._roundRect(g, x, y, 100, 42, 8);
    g.fillStyle = col;
    g.fill();
    g.fillStyle = '#05080b';
    g.font = `700 22px ${FONT}`;
    g.textAlign = 'center';
    g.fillText(label, x + 50, y + 29);
    g.textAlign = 'left';
  }

  _roundRect(g, x, y, w, h, r) {
    g.beginPath();
    g.roundRect(x, y, w, h, r);
  }
}
