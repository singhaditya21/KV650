// Engineering Deliverables Exporter:
//  1. 1-click ISO Technical Blueprint Drawing Sheet (.png) with engineering border, title block,
//     projection/scale/section telemetry, physical mm scale bar, and BOM callout torque schedule.
//  2. 1-click Complete Hierarchical Bill of Materials (.csv) download across all 1,230+ BOM items.

const SYSTEMS = {
  'SYS-A': 'Frame & Chassis',
  'SYS-B': 'Suspension & Steering',
  'SYS-C': 'Wheels, Brakes & ABS',
  'SYS-D': '649cc DOHC Engine & Drivetrain',
  'SYS-E': 'Bodywork, Optics & Stays',
  'SYS-F': 'Controls, Hydraulics & Electrics',
};

function csvCell(val) {
  const s = String(val ?? '');
  return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
}

export function exportBomCsv(viewer, serviceData) {
  const headers = [
    'BOM_Code', 'Level', 'System', 'System_Name', 'Parent_Assembly',
    'Title', 'Spec', 'Materials', 'Torque_Nm', 'Explode_Dist_mm',
  ];
  const rows = [headers.join(',')];
  const codes = [...viewer.parts.keys()].sort();

  for (const code of codes) {
    const p = viewer.parts.get(code);
    const x = p.extras || {};
    let torque = x.torque_nm ?? '';
    if (torque === '' && serviceData?.parts?.[code]?.torques?.length) {
      torque = serviceData.parts[code].torques.map((t) => `${t.fastener}: ${t.nm}`).join(' | ');
    }
    rows.push([
      code,
      p.level || (p.parentCode ? 2 : 1),
      p.system || '',
      SYSTEMS[p.system] || '',
      p.parentCode || '',
      x.title || '',
      x.spec || '',
      x.materials_list || x.material || '',
      torque,
      Math.round((p.dist || 0) * 1000),
    ].map(csvCell).join(','));
  }

  const blob = new Blob([rows.join('\n')], { type: 'text/csv;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = 'kv650-kle650-engineering-bom.csv';
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}

export function exportBlueprintSheet(viewer, serviceData) {
  // Render a fresh frame so the WebGL canvas has current content.
  viewer.renderNow();
  const srcCanvas = viewer.renderer.domElement;
  const W = 2200;
  const H = 1480;
  const pad = 36;
  const out = document.createElement('canvas');
  out.width = W;
  out.height = H;
  const ctx = out.getContext('2d');

  // Crisp technical vellum background & ISO double drawing border
  ctx.fillStyle = '#f4f6f8';
  ctx.fillRect(0, 0, W, H);
  ctx.strokeStyle = '#1d232a';
  ctx.lineWidth = 3;
  ctx.strokeRect(pad, pad, W - pad * 2, H - pad * 2);
  ctx.lineWidth = 1;
  ctx.strokeRect(pad + 8, pad + 8, W - (pad + 8) * 2, H - (pad + 8) * 2);

  // Coordinate zone ticks (A..F vertical, 1..8 horizontal)
  ctx.font = '600 13px ui-monospace, SFMono-Regular, Menlo, monospace';
  ctx.fillStyle = '#4a525d';
  for (let i = 0; i < 8; i++) {
    const x = pad + ((W - pad * 2) * (i + 0.5)) / 8;
    ctx.fillText(String(i + 1), x - 4, pad - 10);
    ctx.fillText(String(i + 1), x - 4, H - pad + 22);
  }
  const letters = ['A', 'B', 'C', 'D', 'E', 'F'];
  for (let j = 0; j < letters.length; j++) {
    const y = pad + ((H - pad * 2) * (j + 0.5)) / letters.length;
    ctx.fillText(letters[j], 14, y + 4);
    ctx.fillText(letters[j], W - 24, y + 4);
  }

  // Viewport drawing area (left 72%) + BOM / Torque schedule table (right 28%)
  const tableW = 540;
  const titleH = 156;
  const vpX = pad + 18;
  const vpY = pad + 18;
  const vpW = W - pad * 2 - tableW - 44;
  const vpH = H - pad * 2 - 36;

  // Composite WebGL render preserving aspect ratio inside vpW x vpH
  ctx.fillStyle = '#d6d9de';
  ctx.fillRect(vpX, vpY, vpW, vpH);
  const srcAspect = srcCanvas.width / Math.max(1, srcCanvas.height);
  const dstAspect = vpW / vpH;
  let dw = vpW, dh = vpH;
  if (srcAspect > dstAspect) dh = vpW / srcAspect;
  else dw = vpH * srcAspect;
  ctx.drawImage(srcCanvas, vpX + (vpW - dw) / 2, vpY + (vpH - dh) / 2, dw, dh);
  ctx.strokeStyle = '#2d343d';
  ctx.lineWidth = 1.5;
  ctx.strokeRect(vpX, vpY, vpW, vpH);

  // Physical scale bar drawn onto lower-left of viewport box
  const zm = viewer.zoomMetrics();
  const scaleRatio = dw / Math.max(1, viewer.container.clientWidth);
  const barPx = Math.round(zm.barPx * scaleRatio);
  const sbX = vpX + 24;
  const sbY = vpY + vpH - 28;
  ctx.strokeStyle = '#11161c';
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.moveTo(sbX, sbY - 8);
  ctx.lineTo(sbX, sbY);
  ctx.lineTo(sbX + barPx, sbY);
  ctx.lineTo(sbX + barPx, sbY - 8);
  ctx.stroke();
  ctx.fillStyle = '#11161c';
  ctx.font = '700 16px ui-monospace, SFMono-Regular, Menlo, monospace';
  ctx.fillText(`${zm.barMm >= 1000 ? `${zm.barMm / 1000} m` : `${zm.barMm} mm`}  (${zm.zoom.toFixed(1)}× ${zm.isOrtho ? 'ORTHO TRUE-SCALE' : 'PERSP'})`, sbX + barPx + 14, sbY - 1);

  // Right-hand Fastener & Component Schedule Table above ISO Title Block
  const tbX = vpX + vpW + 16;
  const tbY = vpY;
  const schedH = vpH - titleH - 12;
  ctx.fillStyle = '#ffffff';
  ctx.fillRect(tbX, tbY, tableW, schedH);
  ctx.strokeStyle = '#1d232a';
  ctx.lineWidth = 1.5;
  ctx.strokeRect(tbX, tbY, tableW, schedH);

  const focusAsm = viewer.selectedAssembly();
  const focusPart = viewer.selected ? viewer.parts.get(viewer.selected) : null;
  const tableHeading = focusAsm
    ? `ASSEMBLY SCHEDULE: ${focusAsm}`
    : 'SYSTEM SCHEDULE: SYS-A .. SYS-F OVERVIEW';

  ctx.fillStyle = '#1f5e39';
  ctx.fillRect(tbX, tbY, tableW, 34);
  ctx.fillStyle = '#ffffff';
  ctx.font = '700 14px ui-monospace, SFMono-Regular, Menlo, monospace';
  ctx.fillText(tableHeading.slice(0, 48), tbX + 12, tbY + 22);

  const items = focusAsm
    ? viewer.parts.get(focusAsm).children.map((c) => viewer.parts.get(c)).filter(Boolean)
    : [...viewer.parts.values()].filter((p) => !p.parentCode);

  ctx.font = '600 12px ui-monospace, SFMono-Regular, Menlo, monospace';
  ctx.fillStyle = '#4a525d';
  ctx.fillText('REF / CODE', tbX + 12, tbY + 54);
  ctx.fillText('COMPONENT SPECIFICATION', tbX + 145, tbY + 54);
  ctx.fillText('TORQUE', tbX + tableW - 72, tbY + 54);
  ctx.beginPath();
  ctx.moveTo(tbX, tbY + 62);
  ctx.lineTo(tbX + tableW, tbY + 62);
  ctx.stroke();

  const maxRows = Math.floor((schedH - 76) / 24);
  ctx.font = '12px ui-monospace, SFMono-Regular, Menlo, monospace';
  items.slice(0, maxRows).forEach((p, idx) => {
    const ry = tbY + 82 + idx * 24;
    if (idx % 2 === 1) {
      ctx.fillStyle = '#f4f7f5';
      ctx.fillRect(tbX + 1, ry - 15, tableW - 2, 24);
    }
    const code = p.extras.bom_code;
    const shortCode = code.length > 18 ? code.slice(0, 17) + '…' : code;
    const title = (p.extras.title || '').slice(0, 32);
    const tq = p.extras.torque_nm
      ? `${p.extras.torque_nm} N·m`
      : (serviceData?.parts?.[code]?.torques?.[0] ? `${serviceData.parts[code].torques[0].nm} N·m` : '—');
    ctx.fillStyle = '#1d232a';
    ctx.fillText(shortCode, tbX + 10, ry);
    ctx.fillStyle = '#363d46';
    ctx.fillText(title, tbX + 145, ry);
    ctx.fillStyle = '#1f5e39';
    ctx.fillText(tq, tbX + tableW - 72, ry);
  });

  // ISO Engineering Title Block (bottom-right)
  const ibY = tbY + schedH + 12;
  ctx.fillStyle = '#ffffff';
  ctx.fillRect(tbX, ibY, tableW, titleH);
  ctx.strokeStyle = '#1d232a';
  ctx.lineWidth = 2;
  ctx.strokeRect(tbX, ibY, tableW, titleH);

  ctx.fillStyle = '#1f5e39';
  ctx.font = '800 20px system-ui, -apple-system, sans-serif';
  ctx.fillText('KV650 — KAWASAKI VERSYS 650 (KLE650)', tbX + 14, ibY + 32);

  ctx.fillStyle = '#4a525d';
  ctx.font = '600 12.5px ui-monospace, SFMono-Regular, Menlo, monospace';
  const secTxt = viewer.cad.sectionAxis === 'off'
    ? 'NONE (FULL)'
    : `${viewer.cad.sectionAxis.toUpperCase()} = ${Math.round(viewer.cad.sectionOffset * 1000)} mm`;
  const lines = [
    `SUBJECT   : ${(focusPart?.extras?.title || '649cc Parallel-Twin Complete Assembly').slice(0, 42)}`,
    `BOM SCOPE : ${viewer.parts.size} items · PROJECTION: ${zm.isOrtho ? 'ORTHOGRAPHIC' : 'PERSPECTIVE'} (${zm.zoom.toFixed(1)}×)`,
    `SECTION   : ${secTxt} · EXPLODE: ${Math.round((viewer.explodeT || 0) * 100)}% (${viewer.teardownStageLabel()})`,
    `UNITS     : MILLIMETRES (16-BIT MESHOPT CAD) · DATE: ${new Date().toISOString().slice(0, 10)}`,
  ];
  lines.forEach((ln, k) => ctx.fillText(ln, tbX + 14, ibY + 60 + k * 22));

  out.toBlob((blob) => {
    if (!blob) return;
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `kv650-blueprint-${focusAsm || 'assembly'}.png`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 2000);
  }, 'image/png');
}
