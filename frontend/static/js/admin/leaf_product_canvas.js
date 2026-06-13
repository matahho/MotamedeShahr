/* leaf_product_canvas.js — attach Products to (leaf node, option) pairs.
 *
 * Mirrors the tree-builder UX but the tree is read-only here; the canvas
 * only edits LeafProductMatch rows. Vanilla JS + SVG edges, no libraries.
 */
'use strict';

// QUESTIONS = [{id, text, question_type, options:[{id,text}]}]
// NODES     = [{id, question_id, parent_id, required_option_ids:[], priority, is_leaf}]
// PRODUCTS  = [{id, uuid, title, price, is_available}]
// MATCHES   = [{id, node_id, option_id, product_id, priority}]

const NODE_W    = 280;
const NODE_BASE = 52;
const OPT_H     = 60;
const H_GAP     = 80;
const V_GAP     = 110;
const PAD       = 30;

let dragPayload = null;
let searchQuery = '';

// ── Helpers ────────────────────────────────────────────────────
function getQ(id) { return QUESTIONS.find(q => q.id === id); }
function getNode(id) { return NODES.find(n => n.id === id); }
function getNodeQuestion(node) { return node ? getQ(node.question_id) : null; }
function getProduct(id) { return PRODUCTS.find(p => p.id === id); }

function esc(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;')
        .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}
function getCsrf() {
    const m = document.cookie.split(';').map(c => c.trim()).find(c => c.startsWith('csrftoken='));
    return m ? decodeURIComponent(m.split('=')[1]) : '';
}

function getChildrenOf(nodeId) { return NODES.filter(n => n.parent_id === nodeId); }
function matchesFor(nodeId, optionId) {
    return MATCHES
        .filter(m => m.node_id === nodeId && m.option_id === optionId)
        .sort((a, b) => b.priority - a.priority || a.id - b.id);
}

function nodeHeight(node) {
    const q = getNodeQuestion(node);
    if (!q) return NODE_BASE + OPT_H;
    if (!node.is_leaf) return NODE_BASE + Math.max(q.options.length, 1) * 22 + 8;
    // Leaf: each option gets a header + drop strip (~ OPT_H px)
    return NODE_BASE + Math.max(q.options.length, 1) * OPT_H + 14;
}

// ── Layout algorithm ───────────────────────────────────────────
function subtreeWidth(nodeId, visited = new Set()) {
    if (visited.has(nodeId)) return NODE_W;
    visited.add(nodeId);
    const children = getChildrenOf(nodeId);
    if (!children.length) return NODE_W;
    const sum = children.reduce((s, c) => s + subtreeWidth(c.id, new Set(visited)) + H_GAP, -H_GAP);
    return Math.max(NODE_W, sum);
}
function assignPositions(nodeId, x, y, visited = new Set()) {
    if (visited.has(nodeId)) return;
    visited.add(nodeId);
    const node = getNode(nodeId);
    if (!node) return;
    node._x = x;
    node._y = y;
    const children = getChildrenOf(nodeId);
    if (!children.length) return;
    const widths = children.map(c => subtreeWidth(c.id));
    const totalW = widths.reduce((s, w) => s + w + H_GAP, -H_GAP);
    let cx = x + NODE_W / 2 - totalW / 2;
    children.forEach((child, i) => {
        assignPositions(child.id, cx, y + nodeHeight(node) + V_GAP, new Set(visited));
        cx += widths[i] + H_GAP;
    });
}

// ── API ────────────────────────────────────────────────────────
async function api(action, payload) {
    const r = await fetch(window.location.pathname, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCsrf() },
        body: JSON.stringify({ action, ...payload }),
    });
    return r.json();
}

// ── State mutations ────────────────────────────────────────────
function mutAddMatch(match) { MATCHES.push(match); }
function mutDeleteMatch(id) { MATCHES = MATCHES.filter(m => m.id !== id); }
function mutUpdateMatchPriority(id, priority) {
    const m = MATCHES.find(x => x.id === id);
    if (m) m.priority = priority;
}

// ── Persistent positions/sizes ─────────────────────────────────
const POS_KEY = `pm_positions_${QUESTIONNAIRE_ID}`;
const SIZES_KEY = `pm_sizes_${QUESTIONNAIRE_ID}`;
function loadPositions() {
    try { return JSON.parse(localStorage.getItem(POS_KEY) || '{}'); } catch { return {}; }
}
function savePosition(nodeId, x, y) {
    const all = loadPositions();
    all[nodeId] = { x, y };
    localStorage.setItem(POS_KEY, JSON.stringify(all));
}
function clearPositions() { localStorage.removeItem(POS_KEY); }
function loadSizes() {
    try { return JSON.parse(localStorage.getItem(SIZES_KEY) || '{}'); } catch { return {}; }
}
function saveSize(nodeId, w, h) {
    const all = loadSizes();
    all[nodeId] = { w, h };
    localStorage.setItem(SIZES_KEY, JSON.stringify(all));
}
function clearSizes() { localStorage.removeItem(SIZES_KEY); }

// ── Canvas size ────────────────────────────────────────────────
function calcCanvasSize() {
    let maxX = 0, maxY = 0;
    NODES.forEach(n => {
        if (n._x !== undefined) {
            maxX = Math.max(maxX, n._x + NODE_W);
            maxY = Math.max(maxY, n._y + nodeHeight(n));
        }
    });
    return { w: maxX + PAD, h: maxY + PAD };
}

// ── SVG edge drawing ───────────────────────────────────────────
function makeSvgEl(tag, attrs) {
    const el = document.createElementNS('http://www.w3.org/2000/svg', tag);
    Object.entries(attrs).forEach(([k, v]) => el.setAttribute(k, v));
    return el;
}
function drawEdge(svg, x1, y1, x2, y2, label) {
    const dx = x2 - x1, dy = y2 - y1;
    const cp1x = x1, cp1y = y1 + Math.max(40, Math.abs(dy) * 0.4);
    const cp2x = x2, cp2y = y2 - Math.max(40, Math.abs(dy) * 0.4);

    svg.appendChild(makeSvgEl('path', {
        class: 'pm-edge',
        d: `M ${x1} ${y1} C ${cp1x} ${cp1y} ${cp2x} ${cp2y} ${x2} ${y2}`,
    }));
    svg.appendChild(makeSvgEl('polygon', {
        class: 'pm-edge-arrow',
        points: `${x2},${y2} ${x2 - 5},${y2 - 8} ${x2 + 5},${y2 - 8}`,
    }));

    if (label) {
        const lx = (x1 + x2) / 2;
        const ly = (y1 + y2) / 2;
        const truncated = label.length > 22 ? label.slice(0, 20) + '…' : label;
        const w = truncated.length * 6.2 + 12;
        const g = makeSvgEl('g', {});
        g.appendChild(makeSvgEl('rect', {
            x: lx - w/2, y: ly - 9, width: w, height: 18, rx: 9,
            fill: '#ffffff', stroke: '#cbd5e1', 'stroke-width': 1,
        }));
        const txt = makeSvgEl('text', { class: 'pm-edge-label', x: lx, y: ly + 4, 'text-anchor': 'middle' });
        txt.textContent = truncated;
        g.appendChild(txt);
        svg.appendChild(g);
    }
}
function renderEdges(svg, canvas) {
    if (!canvas) return;
    NODES.forEach(parent => {
        if (parent._x === undefined) return;
        const parentQ = getNodeQuestion(parent);
        const children = getChildrenOf(parent.id);
        children.forEach(child => {
            if (child._x === undefined) return;
            const x1 = parent._x + NODE_W / 2;
            const y1 = parent._y + nodeHeight(parent);
            const x2 = child._x + NODE_W / 2;
            const y2 = child._y;
            const label = parentQ
                ? child.required_option_ids
                    .map(id => { const o = parentQ.options.find(x => x.id === id); return o ? o.text : '?'; })
                    .join(' + ')
                : '';
            drawEdge(svg, x1, y1, x2, y2, label);
        });
    });
}
function redrawEdges(svg, canvas) {
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    renderEdges(svg, canvas);
}

// ── Drag-to-rearrange node header ──────────────────────────────
function makeNodeFloating(nodeEl, nodeId, canvas, svg) {
    const header = nodeEl.querySelector('.pm-node__header');
    if (!header) return;
    header.style.cursor = 'grab';
    let dragging = false, startMouseX, startMouseY, origX, origY;
    header.addEventListener('pointerdown', e => {
        if (e.button !== 0) return;
        if (e.target.closest('input, button')) return;
        dragging = true;
        startMouseX = e.clientX; startMouseY = e.clientY;
        origX = parseFloat(nodeEl.style.left) || 0;
        origY = parseFloat(nodeEl.style.top) || 0;
        nodeEl.style.zIndex = 100;
        header.style.cursor = 'grabbing';
        header.setPointerCapture(e.pointerId);
        e.preventDefault();
    });
    header.addEventListener('pointermove', e => {
        if (!dragging) return;
        const newX = Math.max(0, origX + e.clientX - startMouseX);
        const newY = Math.max(0, origY + e.clientY - startMouseY);
        nodeEl.style.left = newX + 'px';
        nodeEl.style.top = newY + 'px';
        const n = getNode(nodeId);
        if (n) { n._x = newX; n._y = newY; }
        const needW = newX + NODE_W + PAD;
        const needH = newY + nodeHeight(n || {}) + PAD;
        if (needW > parseFloat(canvas.style.width))  canvas.style.width  = needW + 'px';
        if (needH > parseFloat(canvas.style.height)) canvas.style.height = needH + 'px';
        svg.setAttribute('width', parseFloat(canvas.style.width));
        svg.setAttribute('height', parseFloat(canvas.style.height));
        redrawEdges(svg, canvas);
    });
    const endDrag = e => {
        if (!dragging) return;
        dragging = false;
        header.style.cursor = 'grab';
        nodeEl.style.zIndex = 2;
        try { header.releasePointerCapture(e.pointerId); } catch {}
        const n = getNode(nodeId);
        if (n) savePosition(nodeId, n._x, n._y);
    };
    header.addEventListener('pointerup', endDrag);
    header.addEventListener('pointercancel', endDrag);
}

function makeNodeResizable(nodeEl, nodeId, canvas, svg) {
    const handle = nodeEl.querySelector('.pm-node-resize');
    if (!handle) return;
    handle.addEventListener('pointerdown', e => {
        if (e.button !== 0) return;
        e.preventDefault(); e.stopPropagation();
        const startX = e.clientX, startY = e.clientY;
        const startW = nodeEl.offsetWidth, startH = nodeEl.offsetHeight;
        handle.setPointerCapture(e.pointerId);
        nodeEl.classList.add('pm-node--resizing');
        const onMove = ev => {
            const newW = Math.max(220, Math.min(800, startW + ev.clientX - startX));
            const newH = Math.max(80, Math.min(800, startH + ev.clientY - startY));
            nodeEl.style.width = newW + 'px';
            nodeEl.style.height = newH + 'px';
            redrawEdges(svg, canvas);
        };
        const onUp = ev => {
            try { handle.releasePointerCapture(ev.pointerId); } catch {}
            nodeEl.classList.remove('pm-node--resizing');
            saveSize(nodeId, nodeEl.offsetWidth, nodeEl.offsetHeight);
            handle.removeEventListener('pointermove', onMove);
            handle.removeEventListener('pointerup', onUp);
            handle.removeEventListener('pointercancel', onUp);
        };
        handle.addEventListener('pointermove', onMove);
        handle.addEventListener('pointerup', onUp);
        handle.addEventListener('pointercancel', onUp);
    });
}

// ── Node DOM ───────────────────────────────────────────────────
function buildNodeDOM(node) {
    const q = getNodeQuestion(node);
    const div = document.createElement('div');
    const isLeaf = node.is_leaf;
    const hasAnyMatches = MATCHES.some(m => m.node_id === node.id);
    let cls = 'pm-node ';
    cls += isLeaf ? (hasAnyMatches ? 'pm-node--leaf' : 'pm-node--leaf-empty') : 'pm-node--internal';
    div.className = cls;
    div.style.left = node._x + 'px';
    div.style.top  = node._y + 'px';
    div.dataset.nodeId = node.id;
    const sizes = loadSizes();
    if (sizes[node.id]) {
        if (sizes[node.id].w) div.style.width  = sizes[node.id].w + 'px';
        if (sizes[node.id].h) div.style.height = sizes[node.id].h + 'px';
    }

    const badge = isLeaf ? 'LEAF' : '·';
    const badgeClass = isLeaf ? 'pm-badge--leaf' : 'pm-badge--internal';
    const headerText = q ? esc(q.text) : '⚠ Missing question';
    div.innerHTML = `
        <div class="pm-node__header">
            <span class="pm-badge ${badgeClass}">${badge}</span>
            <span class="pm-node__text">${headerText}</span>
        </div>`;

    if (!q) {
        const resize = document.createElement('div');
        resize.className = 'pm-node-resize';
        resize.title = 'Drag to resize';
        div.appendChild(resize);
        return div;
    }

    const optWrap = document.createElement('div');
    optWrap.className = 'pm-node__options';
    q.options.forEach(opt => {
        const block = document.createElement('div');
        block.className = 'pm-opt-block';
        block.dataset.optId = opt.id;

        const header = document.createElement('div');
        header.className = 'pm-opt-header';
        header.innerHTML = `<span class="pm-opt-dot"></span><span class="pm-opt-label">${esc(opt.text)}</span>`;
        block.appendChild(header);

        if (isLeaf) {
            const strip = document.createElement('div');
            const chips = matchesFor(node.id, opt.id);
            strip.className = 'pm-drop-strip' + (chips.length ? '' : ' pm-drop-strip--empty');
            strip.dataset.nodeId = node.id;
            strip.dataset.optId = opt.id;
            chips.forEach(m => {
                const p = getProduct(m.product_id);
                if (!p) return;
                const chip = document.createElement('span');
                chip.className = 'pm-chip';
                chip.dataset.matchId = m.id;
                chip.innerHTML = `
                    <span class="pm-chip__title" title="${esc(p.title)}">${esc(p.title)}</span>
                    <input class="pm-chip__priority" type="number" value="${m.priority}" title="Priority — higher wins" data-match-id="${m.id}">
                    <button class="pm-chip__del" data-match-id="${m.id}" title="Detach">×</button>`;
                strip.appendChild(chip);
            });
            block.appendChild(strip);
        }
        optWrap.appendChild(block);
    });
    div.appendChild(optWrap);

    const resize = document.createElement('div');
    resize.className = 'pm-node-resize';
    resize.title = 'Drag to resize';
    div.appendChild(resize);
    return div;
}

// ── Render right panel ─────────────────────────────────────────
function renderTreePanel() {
    const panel = document.getElementById('rightPanel');
    panel.innerHTML = '';

    NODES.forEach(n => { n._x = undefined; n._y = undefined; });

    const tops = NODES.filter(n => n.parent_id == null).sort((a, b) => a.id - b.id);
    let curX = PAD;
    const posVisited = new Set();
    tops.forEach(top => {
        assignPositions(top.id, curX, PAD, posVisited);
        curX += subtreeWidth(top.id) + H_GAP * 2;
    });

    // Children get centered under their parent, which can place a wide subtree at
    // negative x (unreachable, since the canvas only scrolls rightward).
    // Shift the whole tree so the leftmost node sits at PAD.
    let minX = Infinity;
    NODES.forEach(n => { if (n._x !== undefined && n._x < minX) minX = n._x; });
    if (minX !== Infinity && minX < PAD) {
        const dx = PAD - minX;
        NODES.forEach(n => { if (n._x !== undefined) n._x += dx; });
    }

    const saved = loadPositions();
    NODES.forEach(n => {
        if (saved[n.id]) { n._x = saved[n.id].x; n._y = saved[n.id].y; }
        if (n._x === undefined) { n._x = PAD; n._y = PAD; }
    });

    const { w, h } = calcCanvasSize();
    const canvas = document.createElement('div');
    canvas.className = 'pm-canvas';
    const canvasW = Math.max(w, panel.clientWidth);
    const canvasH = Math.max(h, panel.clientHeight);
    canvas.style.width = canvasW + 'px';
    canvas.style.height = canvasH + 'px';
    const svg = makeSvgEl('svg', { class: 'pm-svg', width: canvasW, height: canvasH });
    canvas.appendChild(svg);

    NODES.forEach(n => { if (n._x !== undefined) canvas.appendChild(buildNodeDOM(n)); });

    if (!NODES.length) {
        const hint = document.createElement('div');
        hint.className = 'pm-empty-canvas';
        hint.innerHTML = `
            <div class="pm-empty-canvas__icon">🛒</div>
            <div class="pm-empty-canvas__text">This questionnaire has no tree yet — build it in the Tree Builder first.</div>`;
        canvas.appendChild(hint);
    }

    panel.appendChild(canvas);
    redrawEdges(svg, canvas);

    canvas.querySelectorAll('.pm-node').forEach(nodeEl => {
        const nodeId = parseInt(nodeEl.dataset.nodeId, 10);
        makeNodeFloating(nodeEl, nodeId, canvas, svg);
        makeNodeResizable(nodeEl, nodeId, canvas, svg);
    });

    attachCanvasListeners(canvas);
}

// ── Canvas-level listeners (drop, chip controls) ───────────────
function attachCanvasListeners(canvas) {
    canvas.querySelectorAll('.pm-drop-strip').forEach(strip => {
        strip.addEventListener('dragover', e => {
            if (dragPayload?.type !== 'product') return;
            e.preventDefault();
            strip.classList.add('pm-drop-strip--over');
        });
        strip.addEventListener('dragleave', () => strip.classList.remove('pm-drop-strip--over'));
        strip.addEventListener('drop', async e => {
            e.preventDefault();
            strip.classList.remove('pm-drop-strip--over');
            const payload = dragPayload;
            dragPayload = null;
            if (!payload || payload.type !== 'product') return;
            const nodeId = parseInt(strip.dataset.nodeId, 10);
            const optionId = parseInt(strip.dataset.optId, 10);
            // Prevent duplicate attach
            if (MATCHES.some(m => m.node_id === nodeId && m.option_id === optionId && m.product_id === payload.productId)) {
                return;
            }
            const res = await api('attach_product', {
                node_id: nodeId,
                option_id: optionId,
                product_id: payload.productId,
            });
            if (res.ok) {
                mutAddMatch(res.match);
                renderTreePanel();
            } else if (res.error) {
                alert(res.error);
            }
        });
    });

    canvas.querySelectorAll('.pm-chip__del').forEach(btn => {
        btn.addEventListener('click', async () => {
            const matchId = parseInt(btn.dataset.matchId, 10);
            const res = await api('detach_product', { match_id: matchId });
            if (res.ok) {
                mutDeleteMatch(matchId);
                renderTreePanel();
            }
        });
    });

    canvas.querySelectorAll('.pm-chip__priority').forEach(input => {
        input.addEventListener('change', async () => {
            const matchId = parseInt(input.dataset.matchId, 10);
            const priority = parseInt(input.value, 10) || 0;
            const res = await api('update_priority', { match_id: matchId, priority });
            if (res.ok) mutUpdateMatchPriority(matchId, res.priority);
        });
        input.addEventListener('pointerdown', e => e.stopPropagation());
    });
}

// ── Left panel (products library) ──────────────────────────────
function renderLeftPanel() {
    const panel = document.getElementById('leftPanel');
    const needle = searchQuery.trim().toLowerCase();
    const filtered = needle
        ? PRODUCTS.filter(p => p.title.toLowerCase().includes(needle))
        : PRODUCTS;

    if (!filtered.length) {
        panel.innerHTML = `<div class="pm-empty-products">${PRODUCTS.length ? 'No products match your search.' : 'No products in this category yet.'}</div>`;
        return;
    }

    panel.innerHTML = filtered.map(p => `
        <div class="pm-prod-card ${p.is_available ? '' : 'pm-prod-card--unavailable'}"
             draggable="true" data-product-id="${p.id}">
            <span class="pm-prod-title" title="${esc(p.title)}">${esc(p.title)}</span>
            <span class="pm-prod-price">${esc(p.price)}</span>
        </div>`).join('');

    panel.querySelectorAll('.pm-prod-card').forEach(card => {
        card.addEventListener('dragstart', e => {
            dragPayload = { type: 'product', productId: parseInt(card.dataset.productId, 10) };
            card.classList.add('pm-dragging');
            e.dataTransfer.effectAllowed = 'copy';
            e.dataTransfer.setData('text/plain', 'product');
        });
        card.addEventListener('dragend', () => card.classList.remove('pm-dragging'));
    });
}

function renderAll() {
    renderLeftPanel();
    renderTreePanel();
}

// ── Init ───────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    renderAll();

    const search = document.getElementById('pmSearch');
    if (search) {
        search.addEventListener('input', () => {
            searchQuery = search.value;
            renderLeftPanel();
        });
    }

    const resetBtn = document.getElementById('btnResetLayout');
    if (resetBtn) {
        resetBtn.addEventListener('click', () => {
            if (confirm('Reset all node positions and sizes to defaults?')) {
                clearPositions(); clearSizes(); renderAll();
            }
        });
    }

    document.addEventListener('dragend', () => { dragPayload = null; });
});
