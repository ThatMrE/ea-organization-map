"""Generate a single-file interactive HTML network graph of EA funders & recipients."""

import json
import os
from build_canvas import FUNDERS, CAUSE_AREAS, EDGES
from funders_detail import FUNDER_PEOPLE

# Darkened so white node labels clear WCAG AA (4.5:1) on every funder fill.
COLOR_HEX = {
    "1": "#dc2626",  # red,    white ≈ 4.8:1
    "2": "#c2410c",  # orange, white ≈ 5.2:1
    "3": "#a16207",  # amber,  white ≈ 4.9:1
    "4": "#15803d",  # green,  white ≈ 5.0:1
    "5": "#0e7490",  # cyan,   white ≈ 5.4:1
    "6": "#7c3aed",  # violet, white ≈ 5.7:1
}
def color_to_hex(c):
    if not c:
        return "#475569"
    return c if c.startswith("#") else COLOR_HEX.get(c, "#475569")

vis_nodes = []
vis_edges = []
funder_colors = {}

for fid, label, color in FUNDERS:
    hex_color = color_to_hex(color)
    funder_colors[fid] = hex_color
    vis_nodes.append({
        "id": fid,
        "label": label,
        "group": "funder",
        "color": {"background": hex_color, "border": "#0f172a"},
        "shape": "box",
        "font": {"color": "#fff", "size": 14, "face": "Inter, system-ui, sans-serif"},
        "borderWidth": 2,
        "category": "funder",
    })

for area_key, area in CAUSE_AREAS.items():
    area_hex = color_to_hex(area["color"])
    for oid, olabel in area["orgs"]:
        vis_nodes.append({
            "id": oid,
            "label": olabel,
            "group": area_key,
            "color": {"background": "#f8fafc", "border": area_hex},
            "shape": "box",
            "font": {"color": "#0f172a", "size": 12, "face": "Inter, system-ui, sans-serif"},
            "borderWidth": 3,
            "category": area_key,
            "categoryLabel": area["label"],
            "categoryColor": area_hex,
        })

valid_ids = {n["id"] for n in vis_nodes}
edge_id = 0
for (src, dst, primary) in EDGES:
    if src not in valid_ids or dst not in valid_ids:
        continue
    edge_id += 1
    color = funder_colors.get(src, "#94a3b8")
    vis_edges.append({
        "id": "e" + str(edge_id),
        "from": src,
        "to": dst,
        "color": {"color": color, "opacity": 0.85 if primary else 0.4},
        "arrows": "to",
        "smooth": {"type": "continuous"},
        "width": 2 if primary else 1,
        "dashes": not primary,
        "funder": src,
        "primary": primary,
    })

funder_filter_data = [
    {"id": fid, "label": label.replace("\n", " - "), "color": color_to_hex(color)}
    for fid, label, color in FUNDERS
]

cause_filter_data = [
    {"id": k, "label": v["label"], "color": color_to_hex(v["color"])}
    for k, v in CAUSE_AREAS.items()
]

# Funder people data for the info panel
funder_people_data = {
    fid: {
        "donors": FUNDER_PEOPLE[fid].get("donors", []),
        "leads":  FUNDER_PEOPLE[fid].get("leads", []),
        "founded": FUNDER_PEOPLE[fid].get("founded"),
        "typical_volume": FUNDER_PEOPLE[fid].get("typical_volume"),
        "notes": FUNDER_PEOPLE[fid].get("notes"),
        "source_url": FUNDER_PEOPLE[fid].get("source_url"),
    }
    for fid in FUNDER_PEOPLE
}

HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>EA Organization Map — Funders &amp; Recipients</title>
<meta name="description" content="Interactive map of Effective Altruism funders, recipient organizations, and the people behind the grants. Knowledge cutoff: May 2025." />
<link rel="canonical" href="https://ea-funding-map.netlify.app/" />
<link rel="icon" href="favicon.svg" type="image/svg+xml" />
<meta property="og:type" content="website" />
<meta property="og:site_name" content="EA Organization Map" />
<meta property="og:title" content="EA Organization Map — Funders &amp; Recipients" />
<meta property="og:description" content="Interactive map of Effective Altruism funders, recipient organizations, and the people behind the grants. Knowledge cutoff: May 2025." />
<meta property="og:url" content="https://ea-funding-map.netlify.app/" />
<meta property="og:image" content="https://ea-funding-map.netlify.app/preview.png" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="twitter:title" content="EA Organization Map — Funders &amp; Recipients" />
<meta name="twitter:description" content="Interactive map of Effective Altruism funders, recipient organizations, and the people behind the grants. Knowledge cutoff: May 2025." />
<meta name="twitter:image" content="https://ea-funding-map.netlify.app/preview.png" />
<script src="https://unpkg.com/vis-network@9.1.9/standalone/umd/vis-network.min.js"></script>
<link rel="stylesheet" href="https://unpkg.com/vis-network@9.1.9/styles/vis-network.min.css" />
<style>
  :root { color-scheme: light; --bg: #f8fafc; --panel: #ffffff; --border: #e2e8f0; --text: #0f172a; --muted: #475569; --accent: #7c3aed; --accent-hover: #6d28d9; }
  * { box-sizing: border-box; }
  html, body { margin: 0; padding: 0; height: 100%; background: var(--bg); color: var(--text); font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif; }
  .skip-link { position: absolute; left: 8px; top: -40px; background: var(--text); color: #fff; padding: 8px 12px; border-radius: 6px; z-index: 5; }
  .skip-link:focus { top: 8px; }
  #app { display: grid; grid-template-columns: 320px 1fr; height: 100vh; height: 100dvh; }
  aside { background: var(--panel); border-right: 1px solid var(--border); overflow-y: auto; padding: 20px; }
  main { position: relative; min-width: 0; min-height: 0; }
  #network { width: 100%; height: 100%; background: var(--bg); }
  #network.stabilizing { visibility: hidden; }
  .network-error { margin: 24px; color: var(--text); font-size: 14px; line-height: 1.5; }
  h1 { font-size: 18px; margin: 0 0 4px; }
  .subtitle { font-size: 13px; color: var(--muted); margin-bottom: 12px; line-height: 1.4; }
  .stats { display: flex; flex-wrap: wrap; gap: 6px; margin: 0 0 14px; }
  .stats span { display: inline-flex; align-items: baseline; gap: 4px; background: #f1f5f9; border: 1px solid var(--border); border-radius: 999px; padding: 4px 10px; font-size: 12px; color: var(--muted); line-height: 1.3; }
  .stats strong { color: var(--text); font-size: 13px; font-variant-numeric: tabular-nums; }
  .filters-toggle { display: none; }
  h2 { font-size: 12px; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); margin: 18px 0 8px; }
  .legend { display: flex; flex-direction: column; gap: 2px; }
  .legend-item { display: flex; align-items: center; gap: 8px; font-size: 13px; cursor: pointer; padding: 6px 6px; border-radius: 4px; width: 100%; text-align: left; background: transparent; border: 0; color: inherit; font-family: inherit; }
  .legend-item:hover { background: #f1f5f9; }
  .legend-item[aria-pressed="false"] { opacity: 0.45; }
  .swatch { width: 14px; height: 14px; border-radius: 3px; flex: 0 0 14px; border: 1px solid rgba(15,23,42,0.25); }
  button.reset { width: 100%; padding: 8px; margin-top: 14px; background: var(--accent); color: white; border: none; border-radius: 6px; cursor: pointer; font-size: 13px; font-weight: 600; }
  button.reset:hover { background: var(--accent-hover); }
  .controls { display: flex; gap: 6px; margin-top: 8px; }
  .controls button, .filters-toggle, .info-close { padding: 8px; font-size: 13px; background: #f1f5f9; border: 1px solid var(--border); border-radius: 4px; cursor: pointer; color: var(--text); font-family: inherit; }
  .controls button { flex: 1; }
  .controls button:hover, .filters-toggle:hover, .info-close:hover { background: #e2e8f0; }
  .info-panel { position: absolute; top: 16px; right: 16px; background: var(--panel); padding: 16px 18px; border-radius: 10px; border: 1px solid var(--border); box-shadow: 0 6px 18px rgba(15,23,42,0.10); max-width: 380px; font-size: 13px; line-height: 1.5; display: none; max-height: calc(100vh - 32px); max-height: calc(100dvh - 32px); overflow-y: auto; }
  .info-panel.visible { display: block; }
  .info-close { position: absolute; top: 8px; right: 8px; padding: 4px 8px; line-height: 1; }
  .info-panel h3 { margin: 0 28px 6px 0; font-size: 15px; }
  .info-panel .meta { color: var(--muted); font-size: 12px; margin-bottom: 10px; text-transform: uppercase; letter-spacing: 0.04em; }
  .info-panel .section { margin-top: 10px; }
  .info-panel .section h4 { font-size: 12px; text-transform: uppercase; letter-spacing: 0.05em; color: var(--muted); margin: 0 0 4px; }
  .info-panel ul { margin: 4px 0 0; padding-left: 18px; }
  .info-panel li { margin: 2px 0; }
  .info-panel .note { font-size: 13px; color: var(--text); margin-top: 8px; padding: 6px 8px; background: #fef3c7; border-left: 3px solid #a16207; border-radius: 2px; }
  .info-panel a { color: var(--accent); }
  .badge { display: inline-block; padding: 1px 6px; border-radius: 3px; font-size: 11px; background: #e2e8f0; color: var(--text); margin-left: 4px; }
  .legend-controls { display: flex; gap: 6px; margin-bottom: 6px; }
  .legend-controls button { font-size: 12px; color: var(--accent); cursor: pointer; background: none; border: 0; padding: 2px 0; text-decoration: underline; font-family: inherit; }
  .footer-note { font-size: 12px; color: var(--muted); margin-top: 16px; padding-top: 12px; border-top: 1px solid var(--border); line-height: 1.4; }
  :focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  @media (max-width: 720px) {
    #app { grid-template-columns: 1fr; grid-template-rows: auto minmax(0, 1fr); }
    aside { max-height: none; padding: 12px 14px 10px; border-right: 0; border-bottom: 1px solid var(--border); }
    h1 { font-size: 16px; }
    .subtitle { display: none; }
    .stats { margin-bottom: 8px; }
    .filters-toggle { display: inline-flex; align-items: center; min-height: 40px; margin-bottom: 4px; }
    #filters { display: none; }
    #filters.open { display: block; }
    .legend-item { min-height: 40px; }
    .info-panel { left: 8px; right: 8px; top: auto; bottom: 8px; max-width: none; max-height: 46dvh; }
  }
  @media (prefers-reduced-motion: reduce) {
    *, *::before, *::after { animation-duration: 0.01ms !important; animation-iteration-count: 1 !important; transition-duration: 0.01ms !important; scroll-behavior: auto !important; }
  }
</style>
</head>
<body>
<a class="skip-link" href="#network">Skip to map</a>
<div id="app">
  <aside>
    <h1>EA Organization Map</h1>
    <div class="subtitle">Effective Altruism funders &amp; recipients. Click any funder for the people behind it. Knowledge cutoff: May 2025.</div>
    <p class="stats" id="stats" aria-label="Network size">
      <span><strong id="stat-funders">0</strong> funders</span>
      <span><strong id="stat-orgs">0</strong> orgs</span>
      <span><strong id="stat-links">0</strong> links</span>
    </p>
    <button type="button" class="filters-toggle" id="filters-toggle" aria-expanded="false" aria-controls="filters">Show filters</button>
    <div id="filters">
      <h2>Funders <span class="badge" id="funder-count"></span></h2>
      <div class="legend-controls"><button type="button" id="funder-all">all</button><button type="button" id="funder-none">none</button></div>
      <div class="legend" id="funder-legend"></div>

      <h2>Cause Areas <span class="badge" id="cause-count"></span></h2>
      <div class="legend-controls"><button type="button" id="cause-all">all</button><button type="button" id="cause-none">none</button></div>
      <div class="legend" id="cause-legend"></div>

      <button class="reset" id="reset" type="button">Reset View</button>
      <div class="controls">
        <button type="button" id="physics-toggle">Pause physics</button>
        <button type="button" id="fit">Fit to view</button>
      </div>

      <div class="footer-note">
        Edges colored by funder (solid = primary, faded = secondary). Click any node for details. Click a funder to see the people behind it.
      </div>
    </div>
  </aside>
  <main>
    <div id="network" aria-label="Network of Effective Altruism funders and recipient organizations"></div>
    <div class="info-panel" id="info-panel" role="region" aria-label="Organization details">
      <button type="button" class="info-close" id="info-close" aria-label="Close details">&times;</button>
      <div id="info-body"></div>
    </div>
  </main>
</div>

<script>
const NODES = __NODES__;
const EDGES = __EDGES__;
const FUNDERS = __FUNDERS__;
const CAUSES = __CAUSES__;
const PEOPLE = __PEOPLE__;

const activeFunders = new Set(FUNDERS.map(f => f.id));
const activeCauses = new Set(CAUSES.map(c => c.id));
activeCauses.add('funder');

function buildLegend(containerId, items, activeSet) {
  const container = document.getElementById(containerId);
  container.innerHTML = '';
  items.forEach(item => {
    const row = document.createElement('button');
    row.type = 'button';
    row.className = 'legend-item';
    row.dataset.id = item.id;
    row.setAttribute('aria-pressed', 'true');
    row.innerHTML = `<span class="swatch" style="background:${item.color}"></span><span>${item.label}</span>`;
    row.addEventListener('click', () => {
      if (activeSet.has(item.id)) activeSet.delete(item.id);
      else activeSet.add(item.id);
      row.setAttribute('aria-pressed', activeSet.has(item.id) ? 'true' : 'false');
      applyFilters();
    });
    container.appendChild(row);
  });
}
buildLegend('funder-legend', FUNDERS, activeFunders);
buildLegend('cause-legend', CAUSES, activeCauses);
document.getElementById('funder-count').textContent = FUNDERS.length;
document.getElementById('cause-count').textContent = CAUSES.length;

function setAll(set, items, on, containerId) {
  set.clear();
  if (on) items.forEach(i => set.add(i.id));
  document.querySelectorAll(`#${containerId} .legend-item`).forEach(el => {
    el.setAttribute('aria-pressed', on ? 'true' : 'false');
  });
  if (containerId === 'cause-legend') set.add('funder');
  applyFilters();
}
document.getElementById('funder-all').onclick = () => setAll(activeFunders, FUNDERS, true, 'funder-legend');
document.getElementById('funder-none').onclick = () => setAll(activeFunders, FUNDERS, false, 'funder-legend');
document.getElementById('cause-all').onclick = () => setAll(activeCauses, CAUSES, true, 'cause-legend');
document.getElementById('cause-none').onclick = () => setAll(activeCauses, CAUSES, false, 'cause-legend');

document.getElementById('stat-funders').textContent = FUNDERS.length;
document.getElementById('stat-orgs').textContent = NODES.filter(n => n.category !== 'funder').length;
document.getElementById('stat-links').textContent = EDGES.length;

const filtersToggle = document.getElementById('filters-toggle');
const filtersEl = document.getElementById('filters');
filtersToggle.addEventListener('click', () => {
  const open = filtersEl.classList.toggle('open');
  filtersToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
  filtersToggle.textContent = open ? 'Hide filters' : 'Show filters';
});

const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const networkEl = document.getElementById('network');
if (reduceMotion) networkEl.classList.add('stabilizing');

if (typeof vis === 'undefined') {
  networkEl.classList.remove('stabilizing');
  networkEl.innerHTML = '<p class="network-error">The map library did not load. Check your connection and reload the page.</p>';
  throw new Error('vis-network failed to load');
}

const nodesDataSet = new vis.DataSet(NODES);
const edgesDataSet = new vis.DataSet(EDGES);
const network = new vis.Network(
  networkEl,
  { nodes: nodesDataSet, edges: edgesDataSet },
  {
    physics: {
      enabled: true,
      barnesHut: { gravitationalConstant: -8000, springLength: 180, springConstant: 0.02, damping: 0.4 },
      // Reduced motion skips the live simulation and runs one hidden stabilize() below.
      stabilization: reduceMotion ? { enabled: false } : { iterations: 200, fit: true }
    },
    interaction: { hover: !reduceMotion, tooltipDelay: 200, navigationButtons: false, keyboard: true },
    nodes: { margin: 10, widthConstraint: { maximum: 200 } },
    edges: { selectionWidth: 2 },
  }
);

function whenSized(fn) {
  const tick = () => {
    const box = networkEl.getBoundingClientRect();
    if (box.width > 40 && box.height > 40) fn();
    else requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}

function fitView() {
  network.fit({ animation: reduceMotion ? false : { duration: 400, easingFunction: 'easeInOutQuad' } });
}

// On a phone, fitting every node makes labels unreadably small. Open zoomed
// into the graph so the first screen is usable; Fit still shows everything.
function readableMobileScale() {
  if (window.innerWidth >= 720) return;
  if ((network.getScale() || 0) < 0.9) network.moveTo({ scale: 0.9, animation: false });
}

network.on('stabilizationIterationsDone', () => {
  if (reduceMotion) {
    network.setOptions({ physics: { enabled: false } });
    networkEl.classList.remove('stabilizing');
    network.fit({ animation: false });
  }
  readableMobileScale();
});
if (reduceMotion) whenSized(() => network.stabilize(200));
else whenSized(() => readableMobileScale());

function applyFilters() {
  const visibleNodeIds = new Set();
  NODES.forEach(n => {
    if (n.category === 'funder') { if (activeFunders.has(n.id)) visibleNodeIds.add(n.id); }
    else { if (activeCauses.has(n.category)) visibleNodeIds.add(n.id); }
  });
  nodesDataSet.update(NODES.map(n => ({ id: n.id, hidden: !visibleNodeIds.has(n.id) })));
  edgesDataSet.update(EDGES.map(e => ({ id: e.id, hidden: !(visibleNodeIds.has(e.from) && visibleNodeIds.has(e.to) && activeFunders.has(e.funder)) })));
}

const infoPanel = document.getElementById('info-panel');
const infoBody = document.getElementById('info-body');
document.getElementById('info-close').onclick = () => infoPanel.classList.remove('visible');

function escapeHtml(s) {
  return String(s || '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

function renderFunderInfo(node) {
  const id = node.id;
  const p = PEOPLE[id] || {};
  const recipients = EDGES.filter(e => e.from === id);
  const meta = [];
  if (p.founded) meta.push('Founded ' + p.founded);
  if (p.typical_volume) meta.push(p.typical_volume);
  meta.push('Funds ' + recipients.length + ' orgs');

  let html = `<h3>${escapeHtml(node.label.replace(/\\n/g, ' '))}</h3>`;
  html += `<div class="meta">${meta.map(escapeHtml).join(' &middot; ')}</div>`;

  if (p.donors && p.donors.length) {
    html += '<div class="section"><h4>Where the money comes from</h4><ul>';
    p.donors.forEach(d => {
      const src = d.source ? ` <span style="color:var(--muted);font-size:11px">— ${escapeHtml(d.source)}</span>` : '';
      html += `<li><strong>${escapeHtml(d.name)}</strong> <span style="color:var(--muted);font-size:11px">(${escapeHtml(d.role)})</span>${src}</li>`;
    });
    html += '</ul></div>';
  }

  if (p.leads && p.leads.length) {
    html += '<div class="section"><h4>Who decides what to fund</h4><ul>';
    p.leads.forEach(ld => {
      html += `<li><strong>${escapeHtml(ld.name)}</strong> <span style="color:var(--muted);font-size:11px">— ${escapeHtml(ld.role)}</span></li>`;
    });
    html += '</ul></div>';
  }

  if (recipients.length) {
    html += '<div class="section"><h4>Recipients (' + recipients.length + ')</h4><ul>';
    recipients.slice(0, 12).forEach(e => {
      const r = NODES.find(n => n.id === e.to);
      if (!r) return;
      const tag = e.primary ? '' : ' <span class="badge">secondary</span>';
      html += `<li>${escapeHtml(r.label.replace(/\\n/g, ' '))}${tag}</li>`;
    });
    if (recipients.length > 12) html += `<li style="color:var(--muted)">+ ${recipients.length - 12} more</li>`;
    html += '</ul></div>';
  }

  if (p.notes) html += `<div class="note">${escapeHtml(p.notes)}</div>`;
  if (p.source_url) html += `<div class="section" style="font-size:11px"><a href="${p.source_url}" target="_blank" rel="noopener">Source &rarr;</a></div>`;

  return html;
}

function renderRecipientInfo(node) {
  const id = node.id;
  const funders = EDGES.filter(e => e.to === id);
  let html = `<h3>${escapeHtml(node.label.replace(/\\n/g, ' '))}</h3>`;
  html += `<div class="meta">${escapeHtml(node.categoryLabel || 'Recipient')} &middot; Funded by ${funders.length} source(s)</div>`;
  html += '<div class="section"><h4>Funded by</h4><ul>';
  funders.forEach(e => {
    const f = NODES.find(n => n.id === e.from);
    if (!f) return;
    const tag = e.primary ? '' : ' <span class="badge">secondary</span>';
    html += `<li><strong>${escapeHtml(f.label.replace(/\\n/g, ' '))}</strong>${tag}</li>`;
  });
  html += '</ul></div>';
  return html;
}

network.on('click', params => {
  if (params.nodes.length === 0) { infoPanel.classList.remove('visible'); return; }
  const id = params.nodes[0];
  const node = NODES.find(n => n.id === id);
  if (!node) return;
  infoBody.innerHTML = node.category === 'funder' ? renderFunderInfo(node) : renderRecipientInfo(node);
  infoPanel.classList.add('visible');
});

let physicsOn = !reduceMotion;
if (reduceMotion) {
  document.getElementById('physics-toggle').textContent = 'Resume physics';
}
document.getElementById('physics-toggle').onclick = (e) => {
  physicsOn = !physicsOn;
  network.setOptions({ physics: { enabled: physicsOn } });
  e.target.textContent = physicsOn ? 'Pause physics' : 'Resume physics';
};
document.getElementById('fit').onclick = () => fitView();
document.getElementById('reset').onclick = () => {
  setAll(activeFunders, FUNDERS, true, 'funder-legend');
  setAll(activeCauses, CAUSES, true, 'cause-legend');
  fitView();
  infoPanel.classList.remove('visible');
};
</script>
</body>
</html>
"""

html_out = (
    HTML.replace("__NODES__", json.dumps(vis_nodes))
        .replace("__EDGES__", json.dumps(vis_edges))
        .replace("__FUNDERS__", json.dumps(funder_filter_data))
        .replace("__CAUSES__", json.dumps(cause_filter_data))
        .replace("__PEOPLE__", json.dumps(funder_people_data))
)

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")
with open(OUT, "w", encoding="utf-8") as f:
    f.write(html_out)

print("Wrote", OUT)
print("  nodes:", len(vis_nodes))
print("  edges:", len(vis_edges))
print("  funders w/ people:", len(funder_people_data))
