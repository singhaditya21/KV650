// Configurator: colourway, fork finish and accessories, with live kerb mass and ex-showroom price.
// Options and prices come from data/configurator.json; the choice is kept in the URL hash
// (#cw=lime&fork=black&acc=panniers,topcase) so a configuration can be shared as a link.
import DATA from './data/configurator.json';

const inr = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 });

export class Configurator {
  constructor(viewer, el) {
    this.viewer = viewer;
    this.el = el;
    this.data = DATA;
    this.state = { colourway: DATA.colourways[0].id, fork: DATA.forks[0].id, accessories: new Set() };
    this._readHash();
    this._render();
    window.addEventListener('hashchange', () => { this._readHash(); this._apply(); });
  }

  // Call once the model has loaded.
  attach() { this._apply(); }

  // Price and mass breakdown for the current choice.
  totals() {
    const d = this.data;
    const lines = [{ label: 'Versys 650, ex-showroom', price: d.base.price_inr, mass: d.base.kerb_mass_kg }];
    const cw = d.colourways.find((c) => c.id === this.state.colourway);
    if (cw.price_inr) lines.push({ label: cw.name, price: cw.price_inr, mass: 0 });
    const fork = d.forks.find((f) => f.id === this.state.fork);
    if (fork.price_inr) lines.push({ label: `Fork tubes: ${fork.name}`, price: fork.price_inr, mass: 0, estimated: fork.estimated });
    for (const a of d.accessories) {
      if (this.state.accessories.has(a.id)) lines.push({ label: a.name, price: a.price_inr, mass: a.mass_kg, estimated: a.estimated });
    }
    return {
      lines,
      price: lines.reduce((s, l) => s + l.price, 0),
      mass: lines.reduce((s, l) => s + l.mass, 0),
      estimated: lines.some((l) => l.estimated),
    };
  }

  setColourway(id) { this.state.colourway = id; this._changed(); }
  setFork(id) { this.state.fork = id; this._changed(); }

  // Accessories that need another one (fog lamps on the engine guards) pull it in, and
  // removing a mount removes what hangs off it.
  toggleAccessory(id, on) {
    const acc = this.state.accessories;
    const byId = Object.fromEntries(this.data.accessories.map((a) => [a.id, a]));
    if (on) {
      acc.add(id);
      if (byId[id].requires) acc.add(byId[id].requires);
    } else {
      acc.delete(id);
      for (const a of this.data.accessories) if (a.requires === id) acc.delete(a.id);
    }
    this._changed();
  }

  _changed() {
    this._writeHash();
    this._apply();
  }

  _apply() {
    const d = this.data;
    const cw = d.colourways.find((c) => c.id === this.state.colourway);
    this.viewer.setMaterial('paint_versys_grey', cw.primary);
    this.viewer.setMaterial('paint_accent', cw.accent);
    this.viewer.setMaterial('fork_anodised', d.forks.find((f) => f.id === this.state.fork).finish);
    const fitted = d.accessories.filter((a) => this.state.accessories.has(a.id)).flatMap((a) => a.parts);
    this.viewer.setFitted(fitted);
    this._sync();
  }

  _readHash() {
    const q = new URLSearchParams(location.hash.slice(1));
    const d = this.data;
    if (d.colourways.some((c) => c.id === q.get('cw'))) this.state.colourway = q.get('cw');
    if (d.forks.some((f) => f.id === q.get('fork'))) this.state.fork = q.get('fork');
    if (q.has('acc')) {
      const ids = new Set(d.accessories.map((a) => a.id));
      this.state.accessories = new Set(q.get('acc').split(',').filter((id) => ids.has(id)));
      for (const a of d.accessories) if (this.state.accessories.has(a.id) && a.requires) this.state.accessories.add(a.requires);
    }
  }

  _writeHash() {
    const q = new URLSearchParams({ cw: this.state.colourway, fork: this.state.fork });
    if (this.state.accessories.size) q.set('acc', [...this.state.accessories].join(','));
    history.replaceState(null, '', `#${q.toString().replace(/%2C/g, ',')}`);
  }

  _render() {
    const d = this.data;
    const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
    this.el.innerHTML = `
      <div class="price-box">
        <div class="price" id="cfg-price"></div>
        <div class="price-sub">ex-showroom India · kerb mass <strong id="cfg-mass"></strong></div>
      </div>
      <fieldset>
        <legend>Colourway</legend>
        <div class="swatches">${d.colourways.map((c) => `
          <button type="button" class="swatch" data-cw="${c.id}" aria-label="${esc(c.name)}" title="${esc(c.name)}"
            style="--c1:${c.primary.color};--c2:${c.accent.color}"></button>`).join('')}
        </div>
        <div class="cw-name" id="cfg-cw-name"></div>
      </fieldset>
      <fieldset>
        <legend>Fork tubes</legend>
        ${d.forks.map((f) => `
          <label class="choice"><input type="radio" name="fork" value="${f.id}" />
            <span>${esc(f.name)}<small>${esc(f.detail)}</small></span>
            <span class="delta">${f.price_inr ? `+${inr.format(f.price_inr)}` : 'included'}</span></label>`).join('')}
      </fieldset>
      <fieldset>
        <legend>Touring accessories</legend>
        ${d.accessories.map((a) => `
          <label class="choice acc"><input type="checkbox" value="${a.id}" />
            <span><span class="acc-name">${esc(a.name)}</span><small>${esc(a.detail)}</small></span>
            <span class="delta">+${inr.format(a.price_inr)}<small>+${a.mass_kg.toFixed(1)} kg</small></span></label>`).join('')}
      </fieldset>
      <details class="breakdown"><summary>Price breakdown</summary><dl id="cfg-lines"></dl></details>
      <div class="cfg-actions"><button type="button" id="cfg-copy">Copy link</button></div>
      <p class="fineprint">Base price and kerb mass are Kawasaki India figures. Accessory prices and masses are
        estimates (Kawasaki India doesn't publish them), marked with *. On-road price adds registration and insurance.</p>`;

    this.el.querySelectorAll('[data-cw]').forEach((b) => b.addEventListener('click', () => this.setColourway(b.dataset.cw)));
    this.el.querySelectorAll('input[name="fork"]').forEach((r) => r.addEventListener('change', () => this.setFork(r.value)));
    this.el.querySelectorAll('.acc input').forEach((c) => c.addEventListener('change', () => this.toggleAccessory(c.value, c.checked)));
    const copy = this.el.querySelector('#cfg-copy');
    copy.addEventListener('click', async () => {
      this._writeHash();
      try {
        await navigator.clipboard.writeText(location.href);
        copy.textContent = 'Link copied';
      } catch {
        copy.textContent = 'Copy the address bar';
      }
      setTimeout(() => { copy.textContent = 'Copy link'; }, 1600);
    });
    this._sync();
  }

  // Reflect the state in the panel.
  _sync() {
    const d = this.data;
    const t = this.totals();
    const star = t.estimated ? '*' : '';
    this.el.querySelector('#cfg-price').textContent = `${inr.format(t.price)}${star}`;
    this.el.querySelector('#cfg-mass').textContent = `${t.mass.toFixed(1)} kg${star}`;
    this.el.querySelector('#cfg-cw-name').textContent = d.colourways.find((c) => c.id === this.state.colourway).name;
    this.el.querySelectorAll('[data-cw]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.cw === this.state.colourway)));
    this.el.querySelectorAll('input[name="fork"]').forEach((r) => { r.checked = r.value === this.state.fork; });
    this.el.querySelectorAll('.acc input').forEach((c) => { c.checked = this.state.accessories.has(c.value); });
    this.el.querySelector('#cfg-lines').innerHTML = t.lines.map((l) => `<dt>${l.label.replace(/[&<>]/g, '')}${l.estimated ? '*' : ''}</dt>
      <dd>${inr.format(l.price)}${l.mass ? ` · ${l.mass.toFixed(1)} kg` : ''}</dd>`).join('');
  }
}
