// Engineering BOM explorer, 100x macro scale HUD, component inspection card and dyno wiring.
import { Viewer, CAMERAS } from './viewer.js';
import { EngineAudio } from './audio/engine-audio.js';
import { ProcedureRunner } from './procedures.js';
import { exportBlueprintSheet, exportBomCsv } from './export.js';
import SERVICE from './data/service.json';

const SYSTEMS = {
  'SYS-A': 'Frame and chassis',
  'SYS-B': 'Suspension and steering',
  'SYS-C': 'Wheels and brakes',
  'SYS-D': 'Engine and drivetrain',
  'SYS-E': 'Bodywork and lighting',
  'SYS-F': 'Controls and electrics',
};

const FASTENER_RE = /\b(bolt|screw|nut|washer|stud|pin|circlip|clip|stopper_ring|banjo|bleed|cotter|dowel|button_\d)/i;
const SEAL_BEARING_RE = /\b(bearing|seal|o_ring|o-ring|gasket|bush|boot)\b/i;

const LABELS = {
  spec: 'Spec', torque_nm: 'Tightening torque (N·m)', materials_list: 'Materials', size_mm: 'Size (W × H × L)',
  material: 'Material', components: 'Components', travel_mm: 'Travel (mm)', bore_mm: 'Bore (mm)',
  stroke_mm: 'Stroke (mm)', teeth: 'Teeth', ratios: 'Gear pairs', length_mm: 'Length (mm)',
  outer_diameter_mm: 'Outer diameter (mm)', capacity_l: 'Capacity (L)', seat_height_mm: 'Seat height (mm)',
  torque_note: 'Torque note', note: 'Note',
};
const HIDDEN = new Set([
  'bom_code', 'system', 'title', 'explode_dir', 'explode_dist', 'assumed', 'name', 'pivot_gltf',
  'small_end', 'shock_lower_mount', 'slide_axis_gltf', 'lift_axis_gltf', 'rotation_axis', 'steers',
  'level', 'parent', 'spin_axis_gltf', 'fan_rpm', 'switch_on_c', 'switch_off_c',
]);

const MODEL_URL = `./models/kv650.glb?v=${import.meta.env.DEV ? Date.now() : __MODEL_VERSION__}`;

const viewer = new Viewer(document.getElementById('viewport'), SERVICE);
window.kv650 = viewer;

const sidebar = document.getElementById('sidebar');
const drawerBackdrop = document.getElementById('drawer-backdrop');
const mobileBomBtn = document.getElementById('mobile-bom-btn');
const sidebarCloseBtn = document.getElementById('sidebar-close');
const dynoDetails = document.getElementById('dyno');
const status = document.getElementById('status');
const statusBar = document.getElementById('status-bar');
const statusText = document.getElementById('status-text');
const statsEl = document.getElementById('bom-stats');
const list = document.getElementById('parts');
const card = document.getElementById('card');
const search = document.getElementById('search');
const explodeInput = document.getElementById('explode');
const explodeModeSelect = document.getElementById('explode-mode');
const playTeardownBtn = document.getElementById('play-teardown');
const teardownStageEl = document.getElementById('teardown-stage');
const modeSelect = document.getElementById('mode');
const bodyworkSelect = document.getElementById('bodywork');
const cutawayInput = document.getElementById('cutaway');
const projPerspBtn = document.getElementById('proj-persp');
const projOrthoBtn = document.getElementById('proj-ortho');
const measureBtn = document.getElementById('measure-btn');
const calloutsBtn = document.getElementById('callouts-btn');
const caliperHud = document.getElementById('caliper-hud');
const caliperDist = document.getElementById('caliper-dist');
const caliperDelta = document.getElementById('caliper-delta');
const sectionAxisSelect = document.getElementById('section-axis');
const sectionPosInput = document.getElementById('section-pos');
const sectionMmEl = document.getElementById('section-mm');
const sectionFlipBtn = document.getElementById('section-flip');
const measDistBtn = document.getElementById('meas-dist');
const measAngleBtn = document.getElementById('meas-angle');
const measSnapInput = document.getElementById('meas-snap');
const procedureSelect = document.getElementById('procedure-select');
const procedureHud = document.getElementById('procedure-hud');
const procStepBadge = document.getElementById('proc-step-badge');
const procTitle = document.getElementById('proc-title');
const procDetail = document.getElementById('proc-detail');
const procTool = document.getElementById('proc-tool');
const procPrevBtn = document.getElementById('proc-prev');
const procNextBtn = document.getElementById('proc-next');
const caeLegend = document.getElementById('cae-legend');
const caeTitle = document.getElementById('cae-title');
const caePeak = document.getElementById('cae-peak');
const caeBar = document.getElementById('cae-bar');
const caeTicks = document.getElementById('cae-ticks');
const caeHotspot = document.getElementById('cae-hotspot');
const shareBtn = document.getElementById('share-view');

// Responsive mobile/tablet initialization: collapse dyno to compact header & wire slide-over BOM drawer.
const isMobileViewport = () => window.matchMedia?.('(max-width: 960px)').matches;
if (isMobileViewport() && dynoDetails) dynoDetails.open = false;

function setDrawerOpen(open) {
  sidebar.classList.toggle('drawer-open', open);
  drawerBackdrop.hidden = !open;
  mobileBomBtn?.setAttribute('aria-expanded', String(open));
}
mobileBomBtn?.addEventListener('click', () => setDrawerOpen(!sidebar.classList.contains('drawer-open')));
sidebarCloseBtn?.addEventListener('click', () => setDrawerOpen(false));
drawerBackdrop?.addEventListener('click', () => setDrawerOpen(false));

// 1-Click Share Permalink, Engineering Blueprint PNG & Hierarchical BOM CSV Exporters
shareBtn.addEventListener('click', async () => {
  syncHash(true);
  const url = window.location.href;
  try {
    await navigator.clipboard.writeText(url);
    shareBtn.textContent = 'Copied ✓';
  } catch {
    window.prompt('Copy KV650 engineering deep-link:', url);
    shareBtn.textContent = 'Link ready';
  }
  setTimeout(() => { shareBtn.textContent = 'Share'; }, 1800);
});
document.getElementById('export-blueprint').addEventListener('click', () => exportBlueprintSheet(viewer, SERVICE));
document.getElementById('export-csv').addEventListener('click', () => exportBomCsv(viewer, SERVICE));

let activeFilter = 'all';
let allExpanded = false;

// Camera preset buttons.
const cams = document.getElementById('cameras');
for (const name of Object.keys(CAMERAS)) {
  const b = document.createElement('button');
  b.type = 'button';
  b.textContent = name;
  b.addEventListener('click', () => viewer.view(name));
  cams.appendChild(b);
}

// Quick optical magnification buttons (1x, 10x, 50x, 100x).
const zoomButtons = [...document.querySelectorAll('#scale-hud [data-zoom]')];
for (const b of zoomButtons) {
  b.addEventListener('click', () => viewer.zoomTo(Number(b.dataset.zoom)));
}

function updateTeardownUi(t) {
  explodeInput.value = String(Number(t).toFixed(2));
  const stage = viewer.teardownStageLabel();
  teardownStageEl.textContent = stage;
  teardownStageEl.hidden = t < 0.01;
  playTeardownBtn.setAttribute('aria-pressed', String(viewer.teardownPlaying));
  playTeardownBtn.textContent = viewer.teardownPlaying ? '⏸ Pause' : (t >= 0.98 ? '◀ Reassemble' : '▶ Teardown');
}

explodeInput.addEventListener('input', (e) => {
  viewer.teardownPlaying = false;
  viewer.setExplode(Number(e.target.value));
  syncHash();
});
viewer.on('explode', (t) => updateTeardownUi(t));

playTeardownBtn.addEventListener('click', () => {
  if (explodeModeSelect.value === 'all' && !viewer.selected) {
    explodeModeSelect.value = 'deep';
    viewer.setExplodeMode('deep');
  }
  viewer.toggleTeardownPlay();
  updateTeardownUi(viewer.explodeT || 0);
});

explodeModeSelect.addEventListener('change', (e) => {
  viewer.setExplodeMode(e.target.value);
  syncHash();
});

// CAD Projection (Persp / Ortho), 3D Vernier Caliper, Callouts & X/Y/Z Section Slicer.
function applyProjection(mode) {
  viewer.setProjection(mode);
  projPerspBtn.setAttribute('aria-pressed', String(mode !== 'ortho'));
  projOrthoBtn.setAttribute('aria-pressed', String(mode === 'ortho'));
  syncHash();
}
projPerspBtn.addEventListener('click', () => applyProjection('persp'));
projOrthoBtn.addEventListener('click', () => applyProjection('ortho'));

function toggleMeasure(force) {
  const next = typeof force === 'boolean' ? force : !viewer.cad.measureActive;
  viewer.cad.setMeasureActive(next);
  measureBtn.setAttribute('aria-pressed', String(next));
}
measureBtn.addEventListener('click', () => toggleMeasure());
measDistBtn.addEventListener('click', () => {
  viewer.cad.setMeasureMode('dist');
  measDistBtn.setAttribute('aria-pressed', 'true');
  measAngleBtn.setAttribute('aria-pressed', 'false');
});
measAngleBtn.addEventListener('click', () => {
  viewer.cad.setMeasureMode('angle');
  measDistBtn.setAttribute('aria-pressed', 'false');
  measAngleBtn.setAttribute('aria-pressed', 'true');
});
measSnapInput.addEventListener('change', (e) => viewer.cad.setSnapEnabled(e.target.checked));
document.getElementById('caliper-pin').addEventListener('click', () => viewer.cad.pinCurrentMeasurement());
document.getElementById('caliper-clear').addEventListener('click', () => viewer.cad.clearMeasurement(true));

viewer.cad.onMeasureChange = (m) => {
  caliperHud.hidden = !m.active && m.count === 0 && !m.pinnedCount;
  const fmt = (v) => (Math.abs(v) < 100 ? v.toFixed(2) : v.toFixed(1));
  if (m.count === 0) {
    caliperDist.textContent = m.mode === 'angle' ? '3-Pt Protractor ∠' : 'Vernier Caliper';
    caliperDelta.textContent = m.mode === 'angle'
      ? 'Click Point A → Vertex B → Point C to measure 3D angle'
      : `Click Point A on any surface, bolt, or bore${m.pinnedCount ? ` (${m.pinnedCount} pinned)` : ''}`;
  } else if (m.count === 1) {
    const snapTag = m.a.snapped ? ' [Axis-Snapped]' : '';
    if (m.mode === 'dist' && m.a.diam) {
      caliperDist.textContent = `⌀ ${fmt(m.a.diam.mm)} mm`;
      caliperDelta.textContent = `${m.a.diam.label} on ${m.a.code}${snapTag} · Click B for Pt-Pt span`;
    } else {
      caliperDist.textContent = `A · ${m.a.code || 'Point A'}${snapTag}`;
      caliperDelta.textContent = m.mode === 'angle'
        ? 'Click Vertex B (apex of angle)'
        : 'Click Point B to measure exact 3D distance in mm';
    }
  } else if (m.mode === 'angle' && m.count === 2) {
    caliperDist.textContent = `Vertex B · ${m.b.code || 'Apex'}`;
    caliperDelta.textContent = 'Click Point C to compute ∠ ABC in degrees';
  } else if (m.mode === 'angle' && m.count === 3) {
    caliperDist.textContent = `∠ ${m.angleDeg.toFixed(2)}°`;
    caliperDelta.textContent = `${m.a.code || 'A'} → ${m.b.code || 'B'} → ${m.c.code || 'C'} (click Pin to keep)`;
  } else {
    const snapNote = (m.a.snapped || m.b.snapped) ? ' [Snapped]' : '';
    caliperDist.textContent = `${fmt(m.distMm)} mm${snapNote}`;
    caliperDelta.textContent = `ΔX ${fmt(m.dxMm)} · ΔH ${fmt(m.dyMm)} · ΔL ${fmt(m.dzMm)} mm (${m.a.code || 'A'} → ${m.b.code || 'B'})`;
  }
};

// Guided Service Manual Workshop Procedures
const procedures = new ProcedureRunner(viewer);
procedureSelect.addEventListener('change', (e) => {
  const id = e.target.value;
  if (!id) procedures.stop();
  else procedures.start(id);
});
procPrevBtn.addEventListener('click', () => procedures.prev());
procNextBtn.addEventListener('click', () => procedures.next());
document.getElementById('proc-zoom100').addEventListener('click', () => viewer.zoomTo(100));
document.getElementById('proc-close').addEventListener('click', () => {
  procedureSelect.value = '';
  procedures.stop();
});
procedures.onChange = (st) => {
  if (!st) {
    procedureHud.hidden = true;
    cutawayInput.checked = !!viewer.cutaway;
    return;
  }
  procedureHud.hidden = false;
  cutawayInput.checked = !!viewer.cutaway;
  if (viewer.rig) {
    gearButtons.forEach((b) => {
      const g = b.textContent === 'N' ? 0 : Number(b.textContent);
      b.setAttribute('aria-pressed', String(g === viewer.rig.state.gear));
    });
  }
  procStepBadge.textContent = `STEP ${st.stepIndex + 1} / ${st.totalSteps} · ${st.proc.title}`;
  procTitle.textContent = st.step.title;
  procDetail.textContent = st.step.detail;
  procTool.textContent = st.step.tool;
  procPrevBtn.disabled = st.stepIndex === 0;
  procNextBtn.disabled = st.stepIndex >= st.totalSteps - 1;
};

function toggleCallouts(force) {
  const next = typeof force === 'boolean' ? force : !viewer.cad.calloutsEnabled;
  viewer.cad.setCallouts(next);
  calloutsBtn.setAttribute('aria-pressed', String(next));
  syncHash();
}
calloutsBtn.addEventListener('click', () => toggleCallouts());

function updateSectionUi(axis, resetOffset = false) {
  const on = axis !== 'off';
  sectionPosInput.hidden = !on;
  sectionMmEl.hidden = !on;
  sectionFlipBtn.hidden = !on;
  if (!on) {
    viewer.cad.setSection('off');
    syncHash();
    return;
  }
  const b = viewer.cad.sectionBounds(axis);
  sectionPosInput.min = String(b.min);
  sectionPosInput.max = String(b.max);
  if (resetOffset) sectionPosInput.value = String(b.def);
  const val = Number(sectionPosInput.value);
  sectionMmEl.textContent = `${val >= 0 ? '+' : ''}${Math.round(val * 1000)} mm`;
  viewer.cad.setSection(axis, val, viewer.cad.sectionFlip);
  syncHash();
}
sectionAxisSelect.addEventListener('change', (e) => updateSectionUi(e.target.value, true));
sectionPosInput.addEventListener('input', () => updateSectionUi(sectionAxisSelect.value, false));
sectionFlipBtn.addEventListener('click', () => {
  viewer.cad.sectionFlip = !viewer.cad.sectionFlip;
  sectionFlipBtn.setAttribute('aria-pressed', String(viewer.cad.sectionFlip));
  updateSectionUi(sectionAxisSelect.value, false);
});
cutawayInput.addEventListener('change', (e) => {
  viewer.setCutaway(e.target.checked);
  syncHash();
});
function syncCaeLegendUi(mode) {
  const isThermal = mode === 'cae_thermal';
  const isStress = mode === 'cae_stress';
  caeLegend.hidden = !isThermal && !isStress;
  if (!isThermal && !isStress) return;
  caeTitle.textContent = isThermal ? 'CAE Thermal Field (°C)' : 'CAE von Mises Stress (MPa)';
  caeBar.className = `cae-bar ${isThermal ? 'thermal' : 'stress'}`;
  caeTicks.innerHTML = isThermal
    ? '<span>30</span><span>220</span><span>430</span><span>620</span><span>780 °C</span>'
    : '<span>0</span><span>90</span><span>180</span><span>270</span><span>360 MPa</span>';
}

document.getElementById('ao').addEventListener('change', (e) => viewer.setAO(e.target.checked));
modeSelect.addEventListener('change', (e) => {
  viewer.setMode(e.target.value);
  syncCaeLegendUi(e.target.value);
  syncHash();
});
bodyworkSelect.addEventListener('change', (e) => {
  viewer.setBodywork(e.target.value);
  syncHash();
});

viewer.on('isolate', (on) => {
  const b = card.querySelector('[data-act="isolate"]');
  if (b) b.setAttribute('aria-pressed', String(on));
});

function explodeSelectedAssembly() {
  const asm = viewer.selectedAssembly();
  if (!asm) return;
  explodeModeSelect.value = 'assembly';
  viewer.setExplodeMode('assembly');
  if ((viewer.explodeT || 0) < 0.25) {
    explodeInput.value = '0.85';
    viewer.setExplode(0.85);
  }
  viewer.frame(viewer.parts.get(asm).object);
  syncHash();
}

window.addEventListener('keydown', (e) => {
  if (e.target.closest('input, select, textarea')) return;
  if (e.key === 'Escape') {
    if (viewer.cad.measureActive) toggleMeasure(false);
    else viewer.select(null);
  } else if (e.key === 'f' || e.key === 'F') viewer.frameSelected();
  else if (e.key === 'z' || e.key === 'Z') viewer.zoomTo(100);
  else if (e.key === 'e' || e.key === 'E') explodeSelectedAssembly();
  else if (e.key === 'i' || e.key === 'I') viewer.setIsolate(!viewer.isolated);
  else if (e.key === 'o' || e.key === 'O') applyProjection(viewer.isOrtho ? 'persp' : 'ortho');
  else if (e.key === 'm' || e.key === 'M') toggleMeasure();
  else if (e.key === 'c' || e.key === 'C') toggleCallouts();
  else if (e.key === 'b' || e.key === 'B') {
    const order = ['shown', 'ghosted', 'hidden'];
    const next = order[(order.indexOf(bodyworkSelect.value) + 1) % order.length];
    bodyworkSelect.value = next;
    viewer.setBodywork(next);
    syncHash();
  }
});

// Kinematics & dyno panel.
const gearsEl = document.getElementById('gears');
const gearButtons = ['N', 1, 2, 3, 4, 5, 6].map((g) => {
  const b = document.createElement('button');
  b.type = 'button';
  b.textContent = g;
  b.setAttribute('aria-pressed', String(g === 'N'));
  b.addEventListener('click', () => {
    if (!viewer.rig) return;
    viewer.rig.state.gear = g === 'N' ? 0 : g;
    viewer.markDirty(75);
    gearButtons.forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
  });
  gearsEl.appendChild(b);
  return b;
});

const runBtn = document.getElementById('run');
const audio = new EngineAudio();
if (import.meta.env.DEV) window.kv650audio = audio;
runBtn.addEventListener('click', async () => {
  if (!viewer.rig) return;
  const st = viewer.rig.state;
  st.running = !st.running;
  viewer.markDirty(90);
  runBtn.setAttribute('aria-pressed', String(st.running));
  if (st.running) {
    try {
      await audio.start();
    } catch (err) {
      console.warn('Engine sound unavailable:', err);
    }
  }
});
document.getElementById('sound').addEventListener('change', (e) => audio.setMuted(!e.target.checked));
document.getElementById('volume').addEventListener('input', (e) => audio.setVolume(Number(e.target.value)));
const bind = (id, fn) => document.getElementById(id).addEventListener('input', (e) => {
  if (!viewer.rig) return;
  fn(Number(e.target.value));
  viewer.markDirty(75);
});
bind('rpm', (v) => { viewer.rig.state.rpm = v; });
bind('clutch', (v) => { viewer.rig.state.clutch = v; });
bind('brake', (v) => { viewer.rig.state.brake = v; });
bind('front', (v) => { viewer.rig.state.front = v / 1000; });
bind('rear', (v) => { viewer.rig.state.rear = v / 1000; });
bind('steer', (v) => { viewer.rig.state.steer = v; });
document.getElementById('slowmo').addEventListener('change', (e) => {
  if (viewer.rig) {
    viewer.rig.state.timeScale = Number(e.target.value);
    viewer.markDirty(30);
  }
});
document.getElementById('windscreen').addEventListener('change', (e) => {
  if (viewer.rig) {
    viewer.rig.state.windscreen = Number(e.target.value);
    viewer.markDirty(75);
  }
});
const standBtn = document.getElementById('sidestand');
standBtn.addEventListener('click', () => {
  if (!viewer.rig) return;
  const next = viewer.rig.state.sideStand ? 0 : 1;
  viewer.rig.state.sideStand = next;
  standBtn.setAttribute('aria-pressed', String(!!next));
  standBtn.textContent = next ? 'Stand: Down' : 'Stand: Up';
  viewer.markDirty(90);
});

const rpmOut = document.getElementById('rpm-out');
const gearOut = document.getElementById('gear-out');
const kmhOut = document.getElementById('kmh-out');
const tempOut = document.getElementById('temp-out');
const fanOut = document.getElementById('fan-out');
const dynoMini = document.getElementById('dyno-mini');
const zoomOut = document.getElementById('zoom-out');
const fovOut = document.getElementById('fov-out');
const scaleBar = document.getElementById('scale-bar');
const scaleLabel = document.getElementById('scale-label');
const RUN_LABELS = { off: 'Start engine', cranking: 'Starting…', running: 'Stop engine', stopping: 'Start engine' };

viewer.onTick = (r, zm, cae) => {
  audio.update(viewer.rig.engine, r.kmh, viewer.rig.cooling.fanSpeed);
  runBtn.textContent = RUN_LABELS[r.mode];
  const rpmRound = Math.round(r.rpm / 10) * 10;
  const gearText = r.gear || 'N';
  const kmhRound = Math.round(r.kmh);
  rpmOut.textContent = rpmRound;
  gearOut.textContent = gearText;
  kmhOut.textContent = kmhRound;
  tempOut.textContent = Math.round(r.coolant);
  tempOut.classList.toggle('hot', r.coolant >= 110);
  fanOut.hidden = !r.fanOn;
  dynoMini.textContent = `${rpmRound} rpm · ${gearText} · ${kmhRound} km/h`;

  if (cae && cae.mode !== 'off' && !caeLegend.hidden) {
    caePeak.textContent = `Peak ${cae.peakVal} ${cae.unit}`;
    caeHotspot.textContent = cae.hotspot;
  }

  if (zm) {
    zoomOut.textContent = `${zm.zoom >= 10 ? zm.zoom.toFixed(0) : zm.zoom.toFixed(1)}×`;
    fovOut.textContent = zm.fovWidthMm >= 1000
      ? `FOV ${(zm.fovWidthMm / 1000).toFixed(2)} m`
      : `FOV ${zm.fovWidthMm >= 100 ? Math.round(zm.fovWidthMm) : zm.fovWidthMm.toFixed(1)} mm`;
    scaleBar.style.width = `${zm.barPx}px`;
    scaleLabel.textContent = zm.barMm >= 1000 ? `${zm.barMm / 1000} m` : `${zm.barMm} mm`;
    for (const b of zoomButtons) {
      const target = Number(b.dataset.zoom);
      b.setAttribute('aria-pressed', String(Math.abs(zm.zoom - target) / target < 0.14));
    }
  }
};

function prettyMaterials(matList) {
  return matList.split(', ').map((m) => {
    const t = m.replace(/^paint_(.+)$/, '$1 paint').replace(/^led_(.+)$/, '$1 LED').replace(/_/g, ' ');
    return t.charAt(0).toUpperCase() + t.slice(1);
  }).join(', ');
}

function label(key) {
  return LABELS[key] || key.replace(/_/g, ' ').replace(/^./, (c) => c.toUpperCase());
}

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

function serviceHtml(code, parentCode) {
  const svc = SERVICE.parts[code] || (parentCode ? SERVICE.parts[parentCode] : null);
  if (!svc) return '';
  const inherited = !SERVICE.parts[code] && parentCode;
  const tag = (e) => {
    const src = SERVICE.sources[e.src];
    const href = e.url || src.url;
    const lbl = src.kind === 'manual' ? 'Manual' : 'Schedule';
    return `<a class="src src-${src.kind}" href="${escapeHtml(href || '#')}" target="_blank" rel="noopener"
      title="${escapeHtml(src.label)}">${lbl}</a>`;
  };
  let html = '';
  if (svc.torques?.length) {
    html += `<h3>Tightening torques${inherited ? ' (assembly)' : ''}</h3><table class="torques">${svc.torques.map((t) => `<tr>
      <td>${escapeHtml(t.fastener)}</td><td class="nm">${t.nm} N·m</td><td>${tag(t)}</td></tr>`).join('')}</table>`;
  }
  if (svc.service?.length) {
    html += `<h3>Service${inherited ? ' (assembly)' : ''}</h3><ul class="service">${svc.service.map((e) => `<li>${escapeHtml(e.text)} ${tag(e)}</li>`).join('')}</ul>`;
  }
  return `<section class="svc">${html}<p class="svc-note">Manual: Kawasaki owner's manual (2014/2015).
    Schedule: third-party, from the 2021 manual. Verify against the KLE650 service manual.</p></section>`;
}

function showCard(x) {
  if (!x) {
    card.hidden = true;
    return;
  }
  const rank = (k) => (k in LABELS ? Object.keys(LABELS).indexOf(k) : 99);
  const rows = Object.keys(x)
    .filter((k) => !HIDDEN.has(k))
    .sort((a, b) => rank(a) - rank(b))
    .map((k) => `<dt>${escapeHtml(label(k))}</dt><dd>${escapeHtml(k === 'materials_list' ? prettyMaterials(x[k]) : x[k])}</dd>`)
    .join('');
  const assumed = x.assumed ? `<dl class="assumed"><dt>Reference note</dt><dd>${escapeHtml(x.assumed)}</dd></dl>` : '';
  const service = serviceHtml(x.bom_code, x.parent);
  const hasAsm = !!viewer.selectedAssembly();
  card.innerHTML = `<button class="close" type="button" aria-label="Close">×</button>
    <h2>${escapeHtml(x.title)}</h2>
    <div class="code">${escapeHtml(x.bom_code)} · ${escapeHtml(SYSTEMS[x.system] || x.system)}${x.parent
      ? ` › <a href="#" class="crumb" data-code="${escapeHtml(x.parent)}">${escapeHtml(viewer.parts.get(x.parent)?.extras.title || x.parent)}</a>` : ''}</div>
    <dl>${rows}</dl>${assumed}${service}
    <div class="actions">
      <button type="button" data-act="frame">Frame</button>
      <button type="button" data-act="zoom100">100× Macro</button>
      ${hasAsm ? '<button type="button" data-act="explode-asm">Explode asm</button>' : ''}
      <button type="button" data-act="isolate" aria-pressed="${viewer.isolated ? 'true' : 'false'}">Isolate 360°</button>
    </div>
    <div class="keys">Esc clears · F frame · Z 100× · E explode · I isolate · O ortho · M measure · C callouts</div>`;
  card.querySelector('.close').addEventListener('click', () => viewer.select(null));
  card.querySelector('.crumb')?.addEventListener('click', (e) => {
    e.preventDefault();
    viewer.select(e.target.dataset.code, { frame: true });
  });
  card.querySelector('[data-act="frame"]').addEventListener('click', () => viewer.frameSelected());
  card.querySelector('[data-act="zoom100"]').addEventListener('click', () => viewer.zoomTo(100));
  card.querySelector('[data-act="explode-asm"]')?.addEventListener('click', () => explodeSelectedAssembly());
  card.querySelector('[data-act="isolate"]').addEventListener('click', () => viewer.setIsolate(!viewer.isolated));
  card.hidden = false;
}

function classifyPart(code, title, isAsm) {
  const hay = `${code} ${title}`;
  return {
    isAsm,
    isFastener: FASTENER_RE.test(hay),
    isSeal: SEAL_BEARING_RE.test(hay),
  };
}

function partButton(code, title, depth, isAsm = false, childCount = 0) {
  const b = document.createElement('button');
  b.type = 'button';
  b.className = 'part-btn';
  if (depth) b.classList.add('component');
  if (isAsm) b.classList.add('asm-btn');
  b.dataset.code = code;
  b.dataset.search = `${code} ${title}`.toLowerCase();
  const tags = classifyPart(code, title, isAsm);
  if (tags.isAsm) b.dataset.asm = '1';
  if (tags.isFastener) b.dataset.fastener = '1';
  if (tags.isSeal) b.dataset.seal = '1';
  b.innerHTML = `<span class="ptitle">${escapeHtml(title)}</span>${childCount ? `<span class="count">${childCount}</span>` : ''}`;
  b.addEventListener('click', () => {
    viewer.select(code, { frame: true });
    if (isMobileViewport()) setDrawerOpen(false);
  });
  return b;
}

function setAssemblyExpanded(group, open) {
  group.classList.toggle('open', open);
  const toggle = group.querySelector('.asm-toggle');
  const kids = group.querySelector('.asm-children');
  if (toggle) {
    toggle.setAttribute('aria-expanded', String(open));
    toggle.textContent = open ? '▾' : '▸';
  }
  if (kids) kids.hidden = !open;
}

// Accessible BOM tree without nested <button> inside <summary>.
function buildList(parts) {
  const bySystem = new Map();
  let asmCount = 0;
  let compCount = 0;
  let fastenerCount = 0;
  for (const [code, p] of parts) {
    if (FASTENER_RE.test(`${code} ${p.extras.title}`)) fastenerCount++;
    if (p.parentCode) {
      compCount++;
      continue;
    }
    if (p.children.length) asmCount++;
    if (!bySystem.has(p.system)) bySystem.set(p.system, []);
    bySystem.get(p.system).push(code);
  }
  statsEl.textContent = `${parts.size} BOM items · ${asmCount} assemblies · ${compCount} sub-components · ${fastenerCount} fasteners`;

  list.innerHTML = '';
  for (const sys of Object.keys(SYSTEMS)) {
    const codes = (bySystem.get(sys) || []).sort();
    if (!codes.length) continue;
    const det = document.createElement('details');
    det.className = 'sys-group';
    det.open = true;
    const totalInSys = [...parts.values()].filter((p) => p.system === sys && (p.children.length === 0)).length;
    det.innerHTML = `<summary><span>${escapeHtml(sys)} · ${escapeHtml(SYSTEMS[sys])}</span><span class="count">${totalInSys}</span></summary>`;
    for (const code of codes) {
      const p = parts.get(code);
      if (!p.children.length) {
        det.appendChild(partButton(code, p.extras.title, 0));
        continue;
      }
      const group = document.createElement('div');
      group.className = 'asm-group';
      group.dataset.asmCode = code;

      const row = document.createElement('div');
      row.className = 'asm-row';

      const toggle = document.createElement('button');
      toggle.type = 'button';
      toggle.className = 'asm-toggle';
      toggle.setAttribute('aria-expanded', 'false');
      toggle.setAttribute('aria-label', `Expand ${p.extras.title}`);
      toggle.textContent = '▸';

      const selectBtn = partButton(code, p.extras.title, 0, true, p.children.length);
      row.append(toggle, selectBtn);

      const kids = document.createElement('div');
      kids.className = 'asm-children';
      kids.hidden = true;
      for (const child of p.children.sort()) {
        kids.appendChild(partButton(child, parts.get(child).extras.title, 1));
      }

      toggle.addEventListener('click', () => setAssemblyExpanded(group, !group.classList.contains('open')));
      group.append(row, kids);
      det.appendChild(group);
    }
    list.appendChild(det);
  }
}

function applyFilter() {
  const q = search.value.trim().toLowerCase();
  const matchBtn = (b) => {
    if (q && !b.dataset.search.includes(q)) return false;
    if (activeFilter === 'assemblies') return b.dataset.asm === '1';
    if (activeFilter === 'fasteners') return b.dataset.fastener === '1';
    if (activeFilter === 'seals') return b.dataset.seal === '1';
    return true;
  };

  for (const b of list.querySelectorAll('.part-btn')) {
    b.hidden = !matchBtn(b);
  }
  for (const group of list.querySelectorAll('.asm-group')) {
    const headBtn = group.querySelector('.asm-row > .part-btn');
    const childBtns = [...group.querySelectorAll('.asm-children > .part-btn')];
    const anyChild = childBtns.some((b) => !b.hidden);
    if (anyChild) {
      headBtn.hidden = false;
      if (q || activeFilter === 'fasteners' || activeFilter === 'seals') setAssemblyExpanded(group, true);
    } else if (!q && activeFilter === 'all' && !allExpanded) {
      // Keep user's manual expand state when clearing filters unless nothing matched.
    }
    group.hidden = headBtn.hidden && !anyChild;
  }
  for (const sys of list.querySelectorAll('details.sys-group')) {
    const anyVisible = [...sys.querySelectorAll('.part-btn')].some((b) => !b.hidden);
    sys.hidden = !anyVisible;
  }
}

search.addEventListener('input', applyFilter);

for (const b of document.querySelectorAll('#filters [data-filter]')) {
  b.addEventListener('click', () => {
    activeFilter = b.dataset.filter;
    for (const x of document.querySelectorAll('#filters [data-filter]')) {
      x.setAttribute('aria-pressed', String(x === b));
    }
    applyFilter();
  });
}

const expandAllBtn = document.getElementById('expand-all');
expandAllBtn.addEventListener('click', () => {
  allExpanded = !allExpanded;
  expandAllBtn.textContent = allExpanded ? 'Collapse all' : 'Expand all';
  for (const group of list.querySelectorAll('.asm-group')) setAssemblyExpanded(group, allExpanded);
});

function syncHash(includeCamera = false) {
  const q = new URLSearchParams();
  if (viewer.selected) q.set('part', viewer.selected);
  if ((viewer.explodeT || 0) > 0.005) q.set('exp', Number(viewer.explodeT).toFixed(2));
  if (explodeModeSelect.value !== 'all') q.set('em', explodeModeSelect.value);
  if (modeSelect.value !== 'solid') q.set('mode', modeSelect.value);
  if (bodyworkSelect.value !== 'shown') q.set('bw', bodyworkSelect.value);
  if (cutawayInput.checked) q.set('cut', '1');
  if (viewer.isOrtho) q.set('proj', 'ortho');
  if (viewer.cad.calloutsEnabled) q.set('cal', '1');
  if (sectionAxisSelect.value !== 'off') {
    q.set('sec', `${sectionAxisSelect.value}:${Number(sectionPosInput.value).toFixed(3)}:${viewer.cad.sectionFlip ? 1 : 0}`);
  }
  if (procedures.activeId) {
    q.set('proc', `${procedures.activeId}:${procedures.stepIndex}`);
  }
  if (includeCamera) {
    const cp = viewer.camera.position;
    const ct = viewer.controls.target;
    const camVals = [cp.x, cp.y, cp.z, ct.x, ct.y, ct.z].map((v) => v.toFixed(3));
    if (viewer.isOrtho) camVals.push(viewer.orthoCamera.zoom.toFixed(2));
    q.set('cam', camVals.join(','));
  }
  const s = q.toString();
  history.replaceState(null, '', s ? `#${s}` : location.pathname + location.search);
}

function restoreHash() {
  if (!location.hash.startsWith('#')) return;
  const q = new URLSearchParams(location.hash.slice(1));
  if (q.get('mode')) {
    modeSelect.value = q.get('mode');
    viewer.setMode(modeSelect.value);
    syncCaeLegendUi(modeSelect.value);
  }
  if (q.get('bw')) {
    bodyworkSelect.value = q.get('bw');
    viewer.setBodywork(bodyworkSelect.value);
  }
  if (q.get('cut') === '1') {
    cutawayInput.checked = true;
    viewer.setCutaway(true);
  }
  if (q.get('proj') === 'ortho') applyProjection('ortho');
  if (q.get('cal') === '1') toggleCallouts(true);
  if (q.get('sec')) {
    const [ax, offStr, flStr] = q.get('sec').split(':');
    if (['x', 'y', 'z'].includes(ax)) {
      sectionAxisSelect.value = ax;
      viewer.cad.sectionFlip = flStr === '1';
      sectionFlipBtn.setAttribute('aria-pressed', String(viewer.cad.sectionFlip));
      updateSectionUi(ax, true);
      if (offStr !== undefined && !Number.isNaN(Number(offStr))) {
        sectionPosInput.value = String(Number(offStr));
        updateSectionUi(ax, false);
      }
    }
  }
  if (q.get('em')) {
    explodeModeSelect.value = q.get('em');
    viewer.setExplodeMode(explodeModeSelect.value);
  }
  if (q.get('exp')) {
    const t = Math.min(1, Math.max(0, Number(q.get('exp')) || 0));
    explodeInput.value = String(t);
    viewer.setExplode(t);
  }
  if (q.get('proc')) {
    const [pid, stepStr] = q.get('proc').split(':');
    if (pid) {
      procedureSelect.value = pid;
      procedures.start(pid);
      const targetStep = Number(stepStr) || 0;
      while (procedures.activeId === pid && procedures.stepIndex < targetStep) procedures.next();
    }
  }
  const hasExplicitCam = Boolean(q.get('cam'));
  if (q.get('part') && viewer.parts.has(q.get('part'))) {
    viewer.select(q.get('part'), { frame: !hasExplicitCam && !q.get('proc') });
  }
  if (hasExplicitCam) {
    const nums = q.get('cam').split(',').map(Number);
    if (nums.length >= 6 && nums.every((n) => Number.isFinite(n))) {
      viewer.camera.position.set(nums[0], nums[1], nums[2]);
      viewer.controls.target.set(nums[3], nums[4], nums[5]);
      if (viewer.isOrtho && nums[6] > 0) {
        viewer.orthoCamera.zoom = nums[6];
        viewer.orthoCamera.updateProjectionMatrix();
      }
      viewer.controls.update();
      viewer.markDirty(30);
    }
  } else if (q.get('zoom')) {
    const z = Number(q.get('zoom'));
    if (z > 0) setTimeout(() => viewer.zoomTo(z), 50);
  }
}

viewer.on('select', (extras) => {
  showCard(extras);
  for (const b of list.querySelectorAll('.part-btn')) {
    const on = extras && b.dataset.code === extras.bom_code;
    b.setAttribute('aria-current', on ? 'true' : 'false');
    if (on) {
      const grp = b.closest('.asm-group');
      if (grp && b.classList.contains('component')) setAssemblyExpanded(grp, true);
      b.scrollIntoView({ block: 'nearest' });
    }
  }
  syncHash();
});

viewer.onContextLost = (lost) => {
  if (lost) {
    status.hidden = false;
    statusText.textContent = 'WebGL context paused by browser/GPU — restoring automatically…';
  } else {
    status.hidden = true;
  }
};

try {
  const parts = await viewer.load(MODEL_URL, (prog) => {
    const mb = ((prog.loaded || 0) / (1024 * 1024)).toFixed(1);
    const totalMb = ((prog.expected || 13_750_000) / (1024 * 1024)).toFixed(1);
    const pct = Math.max(4, Math.round((prog.fraction || 0) * 100));
    if (statusBar) statusBar.style.width = `${pct}%`;
    if (statusText) {
      statusText.textContent = prog.loaded
        ? `${mb} / ${totalMb} MB (${pct}%) · Meshopt + Int16 glTF`
        : 'Connecting to 1,242-part glTF binary…';
    }
  });
  buildList(parts);
  restoreHash();
  status.hidden = true;
} catch (err) {
  if (statusText) statusText.textContent = `Could not load ${MODEL_URL}: ${err.message}`;
  else status.textContent = `Could not load ${MODEL_URL}: ${err.message}`;
  console.error(err);
}
