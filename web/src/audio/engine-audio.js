// Engine sound: owns the AudioContext and the synthesizer worklet, fed from the rig each frame.
// Browsers only allow audio after a user gesture, so start() is called from the Start engine
// button. Sound always plays at the engine's real speed: slow motion slows only the picture.
import workletUrl from './engine-worklet.js?url';

export class EngineAudio {
  constructor() {
    this.ctx = null;
    this.node = null;
    this.muted = false;
    this.volume = 0.8;
    this.idleSince = null;
  }

  async start() {
    if (!this.ctx) {
      this.ctx = new AudioContext({ latencyHint: 'interactive' });
      await this.ctx.audioWorklet.addModule(workletUrl);
      this.node = new AudioWorkletNode(this.ctx, 'kv650-engine', { numberOfInputs: 0, outputChannelCount: [2] });
      // A gentle compressor keeps pops and the limiter from clipping.
      this.comp = new DynamicsCompressorNode(this.ctx, { threshold: -10, knee: 8, ratio: 4, attack: 0.003, release: 0.15 });
      this.gain = new GainNode(this.ctx, { gain: this.muted ? 0 : this.volume });
      this.node.connect(this.comp).connect(this.gain).connect(this.ctx.destination);
    }
    if (this.ctx.state !== 'running') await this.ctx.resume();
  }

  setMuted(muted) {
    this.muted = muted;
    if (this.gain) this.gain.gain.setTargetAtTime(muted ? 0 : this.volume, this.ctx.currentTime, 0.03);
  }

  setVolume(v) {
    this.volume = v;
    if (this.gain && !this.muted) this.gain.gain.setTargetAtTime(v, this.ctx.currentTime, 0.03);
  }

  // Called every frame with the rig's engine state and road speed.
  update(engine, kmh, fan = 0) {
    if (!this.node || this.ctx.state === 'closed') return;
    const t = this.ctx.currentTime;
    const p = this.node.parameters;
    p.get('rpm').setTargetAtTime(engine.rpm, t, 0.012);
    p.get('load').setTargetAtTime(engine.load, t, 0.02);
    p.get('combustion').setValueAtTime(engine.combustion ? 1 : 0, t);
    p.get('starter').setValueAtTime(engine.mode === 'cranking' ? 1 : 0, t);
    p.get('speed').setTargetAtTime(kmh, t, 0.1);
    p.get('fan').setTargetAtTime(fan, t, 0.05);
    // Suspend the audio thread a few seconds after the engine stops, to save power.
    if (engine.mode === 'off' && fan < 0.01) {
      this.idleSince ??= t;
      if (t - this.idleSince > 3 && this.ctx.state === 'running') this.ctx.suspend();
    } else {
      this.idleSince = null;
      if (this.ctx.state === 'suspended') this.ctx.resume();
    }
  }
}
