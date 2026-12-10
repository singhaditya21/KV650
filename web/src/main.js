// UI wiring: parts list, info card, toolbar.
import { Viewer, CAMERAS } from './viewer.js';
import { Configurator } from './configurator.js';
import { EngineAudio } from './audio/engine-audio.js';
import SERVICE from './data/service.json';

const SYSTEMS = {
  'SYS-A': 'Frame and chassis',
  'SYS-B': 'Suspension and steering',
  'SYS-C': 'Wheels and brakes',
  'SYS-D': 'Engine and drivetrain',
  'SYS-E': 'Bodywork and lighting',
  'SYS-F': 'Controls and electrics',
  'SYS-G': 'Touring accessories',
};

// Extras shown in the card, in order, with readable labels. Others follow.
const LABELS = {
  spec: 'Spec', materials_list: 'Materials', size_mm: 'Size (W x H x L)', material: 'Material', travel_mm: 'Travel (mm)', bore_mm: 'Bore (mm)', stroke_mm: 'Stroke (mm)',
  teeth: 'Teeth', ratios: 'Gear pairs', length_mm: 'Length (mm)', outer_diameter_mm: 'Outer diameter (mm)',
  components: 'Components', capacity_l: 'Capacity (L)', max_load_kg: 'Max load (kg)', tube_mm: 'Tube diameter (mm)', seat_height_mm: 'Seat height (mm)', note: 'Note',
};
// 'name' is added by Three's GLTFLoader (the node's original name) and repeats the code.
const HIDDEN = new Set(['bom_code', 'system', 'title', 'explode_dir', 'explode_dist', 'assumed', 'name', 'pivot_gltf',
  'small_end', 'shock_lower_mount', 'slide_axis_gltf', 'lift_axis_gltf', 'rotation_axis', 'steers',
  'accessory', 'requires', 'level', 'parent']);

// The model URL carries a version so a cached copy is never reused after the model changes:
// a content hash in builds (see vite.config.js), and a timestamp in development, where the
// model is rebuilt in place (a 304 there once handed back a stale copy).
const MODEL_URL = `./models/kv650.glb?v=${import.meta.env.DEV ? Date.now() : __MODEL_VERSION__}`;

const viewer = new Viewer(document.getElementById('viewport'));
if (import.meta.env.DEV) window.kv650 = viewer;   // console access for checks during development
const status = document.getElementById('status');
const list = document.getElementById('parts');
const card = document.getElementById('card');
const search = document.getElementById('search');

const configurator = new Configurator(viewer, document.getElementById('config'));

// Sidebar tabs: Configure and Parts.
const tabs = [['tab-config', 'config'], ['tab-parts', 'parts-panel']];
for (const [tabId] of tabs) {
  document.getElementById(tabId).addEventListener('click', () => {
    for (const [t, panel] of tabs) {
      document.getElementById(t).setAttribute('aria-selected', String(t === tabId));
      document.getElementById(panel).hidden = t !== tabId;
    }
  });
}

// Unfitted accessories drop out of the parts list.
viewer.on('fitted', (fitted) => {
  for (const b of list.querySelectorAll('button[data-code^="SYS-G"]')) b.classList.toggle('unfitted', !fitted.has(b.dataset.code));
  for (const d of list.querySelectorAll('details')) {
    const items = [...d.querySelectorAll('button')];
    const shown = items.filter((b) => !b.classList.contains('unfitted')).length;
    d.classList.toggle('unfitted', items.length > 0 && shown === 0);
    const count = d.querySelector('.count');
    if (count) count.textContent = shown;
  }
});

const cams = document.getElementById('cameras');
for (const name of Object.keys(CAMERAS)) {
  const b = document.createElement('button');
  b.type = 'button';
  b.textContent = name;
  b.addEventListener('click', () => viewer.view(name));
  cams.appendChild(b);
}
document.getElementById('explode').addEventListener('input', (e) => viewer.setExplode(Number(e.target.value)));
document.getElementById('cutaway').addEventListener('change', (e) => viewer.setCutaway(e.target.checked));
document.getElementById('ao').addEventListener('change', (e) => viewer.setAO(e.target.checked));
document.getElementById('mode').addEventListener('change', (e) => viewer.setMode(e.target.value));
document.getElementById('explode-mode').addEventListener('change', (e) => viewer.setExplodeMode(e.target.value));
viewer.on('isolate', (on) => {
  const b = card.querySelector('[data-act="isolate"]');
  if (b) b.setAttribute('aria-pressed', String(on));
});
window.addEventListener('keydown', (e) => {
  if (e.target.closest('input, select, textarea')) return;
  if (e.key === 'Escape') viewer.select(null);
  else if (e.key === 'f' || e.key === 'F') viewer.frameSelected();
  else if (e.key === 'i' || e.key === 'I') viewer.setIsolate(!viewer.isolated);
});

// Dyno panel: drives the rig's state. Ranges follow the spec sheet (travel, steering lock).
const gearsEl = document.getElementById('gears');
const gearButtons = ['N', 1, 2, 3, 4, 5, 6].map((g) => {
  const b = document.createElement('button');
  b.type = 'button';
  b.textContent = g;
  b.setAttribute('aria-pressed', String(g === 'N'));
  b.addEventListener('click', () => {
    if (!viewer.rig) return;
    viewer.rig.state.gear = g === 'N' ? 0 : g;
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
  runBtn.setAttribute('aria-pressed', String(st.running));
  // The click is the user gesture browsers need before they allow sound.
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
const bind = (id, fn) => document.getElementById(id).addEventListener('input', (e) => viewer.rig && fn(Number(e.target.value)));
bind('rpm', (v) => { viewer.rig.state.rpm = v; });
bind('front', (v) => { viewer.rig.state.front = v / 1000; });
bind('rear', (v) => { viewer.rig.state.rear = v / 1000; });
bind('steer', (v) => { viewer.rig.state.steer = v; });
document.getElementById('slowmo').addEventListener('change', (e) => viewer.rig && (viewer.rig.state.timeScale = Number(e.target.value)));
const rpmOut = document.getElementById('rpm-out');
const gearOut = document.getElementById('gear-out');
const kmhOut = document.getElementById('kmh-out');
const tempOut = document.getElementById('temp-out');
const fanOut = document.getElementById('fan-out');
const RUN_LABELS = { off: 'Start engine', cranking: 'Starting…', running: 'Stop engine', stopping: 'Start engine' };
viewer.onTick = (r) => {
  audio.update(viewer.rig.engine, r.kmh, viewer.rig.cooling.fanSpeed);
  runBtn.textContent = RUN_LABELS[r.mode];
  rpmOut.textContent = Math.round(r.rpm / 10) * 10;
  gearOut.textContent = r.gear || 'N';
  kmhOut.textContent = Math.round(r.kmh);
  tempOut.textContent = Math.round(r.coolant);
  tempOut.classList.toggle('hot', r.coolant >= 110);
  fanOut.hidden = !r.fanOn;
};

// 'paint_versys_grey, black_anodised' -> 'Versys grey paint, Black anodised'
function prettyMaterials(list) {
  return list.split(', ').map((m) => {
    let t = m.replace(/^paint_(.+)$/, '$1 paint').replace(/^led_(.+)$/, '$1 LED').replace(/_/g, ' ');
    return t.charAt(0).toUpperCase() + t.slice(1);
  }).join(', ');
}

function label(key) {
  return LABELS[key] || key.replace(/_/g, ' ').replace(/^./, (c) => c.toUpperCase());
}

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

// Tightening torques and service notes from data/service.json, each tagged with its source:
// Kawasaki's owner's manual, or a third-party schedule.
function serviceHtml(code) {
  const svc = SERVICE.parts[code];
  if (!svc) return '';
  const tag = (e) => {
    const src = SERVICE.sources[e.src];
    const href = e.url || src.url;
    const label = src.kind === 'manual' ? 'Manual' : 'Schedule';
    return `<a class="src src-${src.kind}" href="${escapeHtml(href || '#')}" target="_blank" rel="noopener"
      title="${escapeHtml(src.label)}">${label}</a>`;
  };
  let html = '';
  if (svc.torques?.length) {
    html += `<h3>Tightening torques</h3><table class="torques">${svc.torques.map((t) => `<tr>
      <td>${escapeHtml(t.fastener)}</td><td class="nm">${t.nm} N·m</td><td>${tag(t)}</td></tr>`).join('')}</table>`;
  }
  if (svc.service?.length) {
    html += `<h3>Service</h3><ul class="service">${svc.service.map((e) => `<li>${escapeHtml(e.text)} ${tag(e)}</li>`).join('')}</ul>`;
  }
  return `<section class="svc">${html}<p class="svc-note">Manual: Kawasaki owner's manual (2014/2015).
    Schedule: third-party, from the 2021 manual. Check the manual for your model year.</p></section>`;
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
  const assumed = x.assumed ? `<dl class="assumed"><dt>Estimated</dt><dd>${escapeHtml(x.assumed)}</dd></dl>` : '';
  const service = serviceHtml(x.bom_code);
  card.innerHTML = `<button class="close" type="button" aria-label="Close">×</button>
    <h2>${escapeHtml(x.title)}</h2>
    <div class="code">${escapeHtml(x.bom_code)} · ${escapeHtml(SYSTEMS[x.system] || x.system)}${x.parent
      ? ` › <a href="#" class="crumb" data-code="${escapeHtml(x.parent)}">${escapeHtml(viewer.parts.get(x.parent)?.extras.title || x.parent)}</a>` : ''}</div>
    <dl>${rows}</dl>${assumed}${service}
    <div class="actions">
      <button type="button" data-act="frame">Frame</button>
      <button type="button" data-act="isolate" aria-pressed="${viewer.isolated ? 'true' : 'false'}">Isolate 360°</button>
    </div>
    <div class="keys">Esc clears · F frames · I isolates</div>`;
  card.querySelector('.close').addEventListener('click', () => viewer.select(null));
  card.querySelector('.crumb')?.addEventListener('click', (e) => { e.preventDefault(); viewer.select(e.target.dataset.code); });
  card.querySelector('[data-act="frame"]').addEventListener('click', () => viewer.frameSelected());
  card.querySelector('[data-act="isolate"]').addEventListener('click', () => viewer.setIsolate(!viewer.isolated));
  card.hidden = false;
}

function partButton(code, title, depth) {
  const b = document.createElement('button');
  b.type = 'button';
  b.dataset.code = code;
  b.dataset.search = `${code} ${title}`.toLowerCase();
  b.textContent = title;
  if (depth) b.classList.add('component');
  b.addEventListener('click', () => viewer.select(code, { frame: true }));
  return b;
}

// Parts tree: system > part, and assembly > components (collapsed until opened or selected).
function buildList(parts) {
  const bySystem = new Map();
  for (const [code, p] of parts) {
    if (p.parentCode) continue;
    if (!bySystem.has(p.system)) bySystem.set(p.system, []);
    bySystem.get(p.system).push(code);
  }
  list.innerHTML = '';
  for (const sys of Object.keys(SYSTEMS)) {
    const codes = (bySystem.get(sys) || []).sort();
    if (!codes.length) continue;
    const det = document.createElement('details');
    det.open = true;
    det.innerHTML = `<summary>${escapeHtml(SYSTEMS[sys])} <span class="count">${codes.length}</span></summary>`;
    for (const code of codes) {
      const p = parts.get(code);
      if (!p.children.length) {
        det.appendChild(partButton(code, p.extras.title, 0));
        continue;
      }
      const asm = document.createElement('details');
      asm.className = 'asm';
      const sum = document.createElement('summary');
      const b = partButton(code, p.extras.title, 0);
      b.insertAdjacentHTML('beforeend', ` <span class="count">${p.children.length}</span>`);
      sum.appendChild(b);
      asm.appendChild(sum);
      for (const c of p.children) asm.appendChild(partButton(c, parts.get(c).extras.title, 1));
      det.appendChild(asm);
    }
    list.appendChild(det);
  }
}

search.addEventListener('input', () => {
  const q = search.value.trim().toLowerCase();
  for (const b of list.querySelectorAll('button')) b.hidden = q && !b.dataset.search.includes(q);
  // Inner assemblies first, so a match inside one keeps its whole branch visible and open.
  for (const d of [...list.querySelectorAll('details')].reverse()) {
    const any = [...d.querySelectorAll('button')].some((b) => !b.hidden);
    d.hidden = !any;
    if (any && q && d.classList.contains('asm')) {
      d.open = true;
      d.querySelector('summary button').hidden = false;
    }
  }
});

viewer.on('select', (x) => {
  showCard(x);
  for (const b of list.querySelectorAll('button')) {
    const on = !!x && b.dataset.code === x.bom_code;
    b.setAttribute('aria-current', String(on));
    if (on && x.parent) b.closest('details.asm').open = true;
    if (on && !document.getElementById('parts-panel').hidden) b.scrollIntoView({ block: 'nearest' });
  }
});

viewer
  .load(MODEL_URL, (f) => { status.textContent = `Loading model… ${Math.round(f * 100)}%`; })
  .then((parts) => {
    buildList(parts);
    configurator.attach();
    status.textContent = `${parts.size} parts`;
  })
  .catch((err) => {
    status.textContent = `Couldn't load the model: ${err.message}`;
    console.error(err);
  });
