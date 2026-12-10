// AudioWorklet: a physically shaped synthesizer for the Versys 650's 180-degree parallel twin.
//
// The worklet keeps its own crank angle (0-720 degrees, one four-stroke cycle) and fires
// sound events at the engine's real event angles, matching the rig's valve timing:
//   exhaust valves open at 140 (right cylinder) and 320 (left): two pulses 180 then 540
//   degrees apart, the uneven beat that gives a 180-degree twin its lope;
//   intake valves open at 340 and 520; valves seat at 380/560 (exhaust) and 580/40 (intake).
// Each exhaust pulse is a short blowdown burst (its length is a fixed crank angle, so it
// shortens as revs rise) that rings through a header-and-collector waveguide (a 1.3 m pipe,
// open end reflecting inverted) and a muffler (body resonance plus a load-dependent low-pass).
// Intake roar, valve ticks, cam-chain whir, primary-gear whine, the starter motor and dyno
// roller noise are layered on top, then gently saturated.
//
// Parameters (k-rate) come from the rig each frame: rpm, load (0-1), combustion (0/1),
// starter (0/1), speed (km/h), fan (0-1, how fast the radiator fan is turning).

const EXHAUST_OPEN = [140, 320];
const INTAKE_OPEN = [340, 520];
const VALVE_SEAT = [380, 560, 580, 40];
const PRIMARY_TEETH = 42;

class Biquad {
  constructor() { this.b0 = 1; this.b1 = 0; this.b2 = 0; this.a1 = 0; this.a2 = 0; this.x1 = 0; this.x2 = 0; this.y1 = 0; this.y2 = 0; }

  // RBJ cookbook filters.
  set(type, f, q, sr) {
    const w = 2 * Math.PI * Math.min(f, sr * 0.45) / sr;
    const cs = Math.cos(w);
    const al = Math.sin(w) / (2 * q);
    let b0, b1, b2;
    if (type === 'lp') { b0 = (1 - cs) / 2; b1 = 1 - cs; b2 = b0; }
    else if (type === 'hp') { b0 = (1 + cs) / 2; b1 = -(1 + cs); b2 = b0; }
    else { b0 = al; b1 = 0; b2 = -al; }                       // band-pass, 0 dB peak
    const a0 = 1 + al;
    this.b0 = b0 / a0; this.b1 = b1 / a0; this.b2 = b2 / a0;
    this.a1 = (-2 * cs) / a0; this.a2 = (1 - al) / a0;
  }

  run(x) {
    const y = this.b0 * x + this.b1 * this.x1 + this.b2 * this.x2 - this.a1 * this.y1 - this.a2 * this.y2;
    this.x2 = this.x1; this.x1 = x; this.y2 = this.y1; this.y1 = y;
    return y;
  }
}

class EngineProcessor extends AudioWorkletProcessor {
  static get parameterDescriptors() {
    return [
      { name: 'rpm', defaultValue: 0, minValue: 0, maxValue: 12000, automationRate: 'k-rate' },
      { name: 'load', defaultValue: 0, minValue: 0, maxValue: 1, automationRate: 'k-rate' },
      { name: 'combustion', defaultValue: 0, minValue: 0, maxValue: 1, automationRate: 'k-rate' },
      { name: 'starter', defaultValue: 0, minValue: 0, maxValue: 1, automationRate: 'k-rate' },
      { name: 'speed', defaultValue: 0, minValue: 0, maxValue: 300, automationRate: 'k-rate' },
      { name: 'fan', defaultValue: 0, minValue: 0, maxValue: 1, automationRate: 'k-rate' },
    ];
  }

  constructor() {
    super();
    const sr = sampleRate;
    this.phase = 0;
    this.seed = 0x9e3779b9;
    this.pulses = [];
    // Header and collector: round trip of a 1.3 m pipe at about 520 m/s (hot gas).
    this.delay = new Float32Array(4096);
    this.dlen = Math.round(sr * (2 * 1.3) / 520);
    this.dpos = 0;
    this.loopLp = 0;
    this.muffLp = new Biquad();
    this.muffLp2 = new Biquad();
    this.boom = new Biquad();
    this.boom.set('bp', 135, 1.6, sr);
    this.intakeBp = new Biquad();
    this.intakeEnv = 0;
    this.tickHp = new Biquad();
    this.tickHp.set('hp', 3200, 0.7, sr);
    this.tickEnv = 0;
    this.whirBp = new Biquad();
    this.whirBp.set('bp', 2600, 0.9, sr);
    this.windLp = new Biquad();
    this.windLp.set('lp', 420, 0.7, sr);
    // Radiator fan: broadband air rush plus a hum at the blade-pass frequency
    // (5 blades x 40 rev/s = 200 Hz).
    this.fanLp = new Biquad();
    this.fanLp.set('lp', 900, 0.6, sr);
    this.fanBp = new Biquad();
    this.fanBp.set('bp', 200, 6, sr);
    this.gearPh = 0;
    this.starterPh = 0;
    this.dcX = 0;
    this.dcY = 0;
    this.pops = [];
  }

  rand() {                                                   // xorshift32, 0..1
    let x = this.seed;
    x ^= x << 13; x ^= x >>> 17; x ^= x << 5;
    this.seed = x >>> 0;
    return this.seed / 4294967296;
  }

  noise() { return this.rand() * 2 - 1; }

  gauss() { return (this.rand() + this.rand() + this.rand() - 1.5) * 1.15; }

  crossed(prev, cur, angles) {
    for (const a of angles) {
      if (cur >= prev ? prev < a && a <= cur : a > prev || a <= cur) return true;
    }
    return false;
  }

  process(_inputs, outputs, params) {
    const out = outputs[0];
    const n = out[0].length;
    const sr = sampleRate;
    const rpm = params.rpm[0];
    const load = params.load[0];
    const burning = params.combustion[0] > 0.5;
    const starter = params.starter[0] > 0.5;
    const speed = params.speed[0];
    const fan = params.fan[0];

    // Per-block filter settings: the muffler opens up with load and revs.
    const fc = 650 + 2600 * load + 0.12 * rpm;
    this.muffLp.set('lp', fc, 0.75, sr);
    this.muffLp2.set('lp', fc * 1.6, 0.6, sr);
    this.intakeBp.set('bp', 1300 + 0.12 * rpm, 2.5, sr);
    const degPerSample = (rpm / 60) * 360 / sr;
    // Blowdown lasts about 35 crank degrees, capped for cranking speeds.
    const tau = Math.min(0.006, Math.max(0.0005, 35 / Math.max(rpm * 6, 1)));
    const wind = 0.05 * Math.min(1, (speed / 150) ** 2);

    for (let i = 0; i < n; i++) {
      const prev = this.phase;
      this.phase = (this.phase + degPerSample) % 720;

      if (rpm > 1) {
        if (this.crossed(prev, this.phase, EXHAUST_OPEN)) {
          // Combustion pulses vary a little cycle to cycle; without combustion it's just
          // the compression puff of a cranking or coasting engine.
          let amp = burning ? (0.3 + 0.7 * load) * (1 + 0.09 * this.gauss()) : 0.14;
          this.pulses.push({ age: 0, amp, tau });
          // Overrun pops: unburnt mixture lighting in the hot pipe when shutting the throttle.
          if (burning && load < 0.06 && rpm > 3500 && this.rand() < 0.05) {
            this.pops.push({ wait: Math.round(sr * (0.004 + 0.016 * this.rand())), amp: 1.5 });
          }
        }
        if (this.crossed(prev, this.phase, INTAKE_OPEN)) this.intakeEnv = burning ? 1 : 0.35;
        if (this.crossed(prev, this.phase, VALVE_SEAT)) this.tickEnv = 1;
      }

      // Scheduled pops become very short, sharp pulses.
      for (let k = this.pops.length - 1; k >= 0; k--) {
        if (--this.pops[k].wait <= 0) {
          this.pulses.push({ age: 0, amp: this.pops[k].amp, tau: 0.0007 });
          this.pops.splice(k, 1);
        }
      }

      // Sum the live blowdown pulses: a fast-rising, exponentially decaying burst with
      // turbulent noise on it.
      let x = 0;
      for (let k = this.pulses.length - 1; k >= 0; k--) {
        const p = this.pulses[k];
        const t = p.age / sr;
        const env = Math.exp(-t / p.tau) - Math.exp(-t / (p.tau * 0.2));
        x += p.amp * env * (0.7 + 0.6 * this.rand());
        if (++p.age > sr * p.tau * 10) this.pulses.splice(k, 1);
      }

      // Header waveguide: the open end reflects the wave back inverted, slightly dulled.
      const back = this.delay[(this.dpos - this.dlen + 4096) % 4096];
      this.loopLp += 0.45 * (back - this.loopLp);
      const pipe = x - 0.55 * this.loopLp;
      this.delay[this.dpos] = pipe;
      this.dpos = (this.dpos + 1) % 4096;

      // Muffler: low-passed pipe sound plus the body's low boom.
      const exhaust = this.muffLp2.run(this.muffLp.run(pipe)) * 1.1 + this.boom.run(pipe) * 0.9;

      // Intake roar on each intake stroke.
      this.intakeEnv *= Math.exp(-1 / (sr * 0.007));
      const intake = this.intakeBp.run(this.noise() * this.intakeEnv) * 0.14 * (0.25 + load);

      // Mechanical: valve seating ticks, cam-chain whir and primary-gear whine.
      this.tickEnv *= Math.exp(-1 / (sr * 0.00035));
      const tick = this.tickHp.run(this.noise() * this.tickEnv) * 0.05;
      const whir = this.whirBp.run(this.noise()) * 0.012 * Math.min(1, rpm / 4000);
      this.gearPh = (this.gearPh + (rpm / 60) * PRIMARY_TEETH / sr) % 1;
      const whine = Math.sin(2 * Math.PI * this.gearPh) * 0.004 * Math.min(1, rpm / 6000);

      // Starter motor: a buzzy whine with brush noise.
      let start = 0;
      if (starter) {
        this.starterPh = (this.starterPh + 410 / sr) % 1;
        start = ((this.starterPh * 2 - 1) * 0.05 + this.noise() * 0.015);
      }

      const roller = wind ? this.windLp.run(this.noise()) * wind : 0;
      let fanSound = 0;
      if (fan > 0.001) {
        const nz = this.noise();
        fanSound = (this.fanLp.run(nz) * 0.05 + this.fanBp.run(nz) * 0.10) * fan;
      }

      let y = exhaust + intake + tick + whir + whine + start + roller + fanSound;
      y = Math.tanh(y * 1.6) * 0.62;
      // DC blocker.
      const dc = y - this.dcX + 0.995 * this.dcY;
      this.dcX = y;
      this.dcY = dc;
      for (let c = 0; c < out.length; c++) out[c][i] = dc;
    }
    return true;
  }
}

registerProcessor('kv650-engine', EngineProcessor);
