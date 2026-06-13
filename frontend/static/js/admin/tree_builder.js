/* tree_builder.js — node-based tree (Question is reusable library) */
'use strict';

// QUESTIONS = [{id, text, question_type, options:[{id,text}], used_count}]
// NODES     = [{id, question_id, parent_id, required_option_ids:[], priority}]

const NODE_W    = 260;
const NODE_BASE = 52;
const OPT_H     = 28;
const H_GAP     = 80;
const V_GAP     = 110;
const PAD       = 30;

let dragPayload = null;             // {type:'library-question'|'option'|'branch-handle'|'move-node', ...}
let multiSelections = {};           // { nodeId: Set<optionId> }

// ── Helpers ────────────────────────────────────────────────────
function getQ(id) { return QUESTIONS.find(q => q.id === id); }
function getNode(id) { return NODES.find(n => n.id === id); }
function getNodeQuestion(node) { return node ? getQ(node.question_id) : null; }

function esc(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;')
        .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}
function getCsrf() {
    const m = document.cookie.split(';').map(c => c.trim()).find(c => c.startsWith('csrftoken='));
    return m ? decodeURIComponent(m.split('=')[1]) : '';
}

// ── Tree analysis (operates on NODES, not questions) ───────────
function getRootNode() { return NODES.find(n => n.parent_id == null); }
function getChildrenOf(nodeId) { return NODES.filter(n => n.parent_id === nodeId); }
function getSingleBranchChild(node, optId) {
    // For a single-choice node: find the child whose required_options is exactly [optId]
    return getChildrenOf(node.id).find(c =>
        c.required_option_ids.length === 1 && c.required_option_ids[0] === optId
    );
}
function questionInAncestry(parentNodeId, questionId) {
    let cur = getNode(parentNodeId);
    while (cur) {
        if (cur.question_id === questionId) return true;
        if (cur.parent_id == null) break;
        const next = getNode(cur.parent_id);
        if (!next || next === cur) break;
        cur = next;
    }
    return false;
}
function nodeHeight(node) {
    const q = getNodeQuestion(node);
    if (!q) return NODE_BASE + OPT_H;
    const children = getChildrenOf(node.id);
    const rows = q.question_type === 'single_choice'
        ? q.options.length
        : q.options.length + children.length + 1;
    return NODE_BASE + Math.max(rows, 1) * OPT_H + 8;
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
function mutAddNode(node) { NODES.push(node); }
function mutDeleteNode(nodeId) {
    // Remove this node and all descendants
    const toRemove = new Set([nodeId]);
    let changed = true;
    while (changed) {
        changed = false;
        NODES.forEach(n => {
            if (toRemove.has(n.parent_id) && !toRemove.has(n.id)) {
                toRemove.add(n.id); changed = true;
            }
        });
    }
    NODES = NODES.filter(n => !toRemove.has(n.id));
    deleteUserPositions(toRemove);
    deleteUserSizes(toRemove);
}
function mutUpdateNodePriority(nodeId, priority) {
    const n = getNode(nodeId);
    if (n) n.priority = priority;
}
function mutAddQuestion(q) { QUESTIONS.push(q); }
function mutAddOption(qId, opt) {
    const q = getQ(qId);
    if (q) q.options.push(opt);
}

// ── Persistent positions ───────────────────────────────────────
const STORAGE_KEY = `tb_positions_${QUESTIONNAIRE_ID}`;
function loadUserPositions() {
    try {
        const raw = JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}');
        const MAX = 2500;
        let dirty = false;
        Object.keys(raw).forEach(k => {
            if (!raw[k]) return;
            if (raw[k].x > MAX || raw[k].y > MAX || raw[k].x < 0 || raw[k].y < 0) {
                raw[k].x = Math.max(0, Math.min(MAX, raw[k].x));
                raw[k].y = Math.max(0, Math.min(MAX, raw[k].y));
                dirty = true;
            }
        });
        if (dirty) localStorage.setItem(STORAGE_KEY, JSON.stringify(raw));
        return raw;
    } catch { return {}; }
}
function saveUserPosition(nodeId, x, y) {
    const all = loadUserPositions();
    all[nodeId] = { x, y };
    localStorage.setItem(STORAGE_KEY, JSON.stringify(all));
}
function deleteUserPositions(ids) {
    const all = loadUserPositions();
    let dirty = false;
    ids.forEach(id => { if (all[id] !== undefined) { delete all[id]; dirty = true; } });
    if (dirty) localStorage.setItem(STORAGE_KEY, JSON.stringify(all));
}
function clearUserPositions() { localStorage.removeItem(STORAGE_KEY); }

const SIZES_KEY = `tb_sizes_${QUESTIONNAIRE_ID}`;
function loadUserSizes() {
    try { return JSON.parse(localStorage.getItem(SIZES_KEY) || '{}'); } catch { return {}; }
}
function saveUserSize(nodeId, w, h) {
    const all = loadUserSizes();
    all[nodeId] = { w, h };
    localStorage.setItem(SIZES_KEY, JSON.stringify(all));
}
function deleteUserSizes(ids) {
    const all = loadUserSizes();
    let dirty = false;
    ids.forEach(id => { if (all[id] !== undefined) { delete all[id]; dirty = true; } });
    if (dirty) localStorage.setItem(SIZES_KEY, JSON.stringify(all));
}
function clearUserSizes() { localStorage.removeItem(SIZES_KEY); }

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
function elPoint(el, canvasRect, side) {
    const r = el.getBoundingClientRect();
    if (side === 'right')  return { x: r.right - canvasRect.left, y: r.top + r.height/2 - canvasRect.top };
    if (side === 'left')   return { x: r.left  - canvasRect.left, y: r.top + r.height/2 - canvasRect.top };
    if (side === 'top')    return { x: r.left + r.width/2 - canvasRect.left, y: r.top - canvasRect.top };
    if (side === 'bottom') return { x: r.left + r.width/2 - canvasRect.left, y: r.bottom - canvasRect.top };
}
function drawEdge(svg, x1, y1, x2, y2, label, fromRight, targetNodeId) {
    const dx = x2 - x1, dy = y2 - y1;
    const horizExit = fromRight ? Math.max(40, Math.abs(dx) * 0.4) : -Math.max(40, Math.abs(dx) * 0.4);
    const cp1x = x1 + horizExit, cp1y = y1;
    const cp2x = x2, cp2y = y2 - Math.max(40, Math.abs(dy) * 0.4);

    svg.appendChild(makeSvgEl('path', {
        class: 'tb-edge',
        d: `M ${x1} ${y1} C ${cp1x} ${cp1y} ${cp2x} ${cp2y} ${x2} ${y2}`,
    }));
    svg.appendChild(makeSvgEl('polygon', {
        class: 'tb-edge-arrow',
        points: `${x2},${y2} ${x2 - 5},${y2 - 8} ${x2 + 5},${y2 - 8}`,
    }));

    if (label) {
        const lx = x1 + horizExit * 0.6;
        const ly = y1 + dy * 0.15;
        const truncated = label.length > 20 ? label.slice(0, 18) + '…' : label;
        const w = truncated.length * 6.5 + 12;
        const group = makeSvgEl('g', { class: 'tb-edge-label-group', 'data-target-node': targetNodeId || '' });
        group.appendChild(makeSvgEl('rect', {
            x: lx - w/2, y: ly - 9, width: w, height: 18, rx: 9,
            fill: '#ffffff', stroke: '#cbd5e1', 'stroke-width': 1,
        }));
        const txt = makeSvgEl('text', { class: 'tb-edge-label', x: lx, y: ly + 4, 'text-anchor': 'middle' });
        txt.textContent = truncated;
        group.appendChild(txt);
        svg.appendChild(group);
    }
}
function renderEdges(svg, canvas) {
    if (!canvas) return;
    const cRect = canvas.getBoundingClientRect();
    NODES.forEach(parent => {
        if (parent._x === undefined) return;
        const parentNode = canvas.querySelector(`.tb-node[data-node-id="${parent.id}"]`);
        if (!parentNode) return;
        const parentQ = getNodeQuestion(parent);
        if (!parentQ) return;
        const children = getChildrenOf(parent.id);

        const drawOne = (rowEl, child, label) => {
            if (child._x === undefined || !rowEl) return;
            const childNode = canvas.querySelector(`.tb-node[data-node-id="${child.id}"]`);
            if (!childNode) return;
            const fromRight = (parent._x + NODE_W / 2) <= (child._x + NODE_W / 2);
            const start = elPoint(rowEl, cRect, fromRight ? 'right' : 'left');
            const end = elPoint(childNode, cRect, 'top');
            drawEdge(svg, start.x, start.y, end.x, end.y, label, fromRight, child.id);
        };

        if (parentQ.question_type === 'single_choice') {
            parentQ.options.forEach(opt => {
                const child = getSingleBranchChild(parent, opt.id);
                if (!child) return;
                const row = parentNode.querySelector(`[data-option-row="${opt.id}"]`);
                drawOne(row, child, opt.text);
            });
        } else {
            children.forEach(child => {
                const row = parentNode.querySelector(`[data-branch-row="${child.id}"]`);
                const combo = child.required_option_ids
                    .map(id => { const o = parentQ.options.find(x => x.id === id); return o ? o.text : '?'; })
                    .join(' + ');
                drawOne(row, child, combo);
            });
        }
    });
}
function redrawEdges(svg, canvas) {
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    renderEdges(svg, canvas);
}

// ── Resize handle ──────────────────────────────────────────────
function makeNodeResizable(nodeEl, nodeId, canvas, svg) {
    const handle = nodeEl.querySelector('.tb-node-resize');
    if (!handle) return;
    handle.addEventListener('pointerdown', e => {
        if (e.button !== 0) return;
        e.preventDefault(); e.stopPropagation();
        const startX = e.clientX, startY = e.clientY;
        const startW = nodeEl.offsetWidth, startH = nodeEl.offsetHeight;
        handle.setPointerCapture(e.pointerId);
        nodeEl.classList.add('tb-node--resizing');
        const onMove = ev => {
            const newW = Math.max(180, Math.min(800, startW + ev.clientX - startX));
            const newH = Math.max(80, Math.min(800, startH + ev.clientY - startY));
            nodeEl.style.width = newW + 'px';
            nodeEl.style.height = newH + 'px';
            redrawEdges(svg, canvas);
        };
        const onUp = ev => {
            try { handle.releasePointerCapture(ev.pointerId); } catch {}
            nodeEl.classList.remove('tb-node--resizing');
            saveUserSize(nodeId, nodeEl.offsetWidth, nodeEl.offsetHeight);
            handle.removeEventListener('pointermove', onMove);
            handle.removeEventListener('pointerup', onUp);
            handle.removeEventListener('pointercancel', onUp);
        };
        handle.addEventListener('pointermove', onMove);
        handle.addEventListener('pointerup', onUp);
        handle.addEventListener('pointercancel', onUp);
    });
}

// ── Edge-label drag (moves target child node) ──────────────────
function makeEdgeLabelsDraggable(svg, canvas) {
    if (svg._labelDragWired) return;
    svg._labelDragWired = true;
    svg.addEventListener('pointerdown', e => {
        if (e.button !== 0) return;
        const group = e.target.closest('.tb-edge-label-group');
        if (!group) return;
        const childId = parseInt(group.dataset.targetNode, 10);
        const child = getNode(childId);
        const nodeEl = canvas.querySelector(`.tb-node[data-node-id="${childId}"]`);
        if (!child || !nodeEl) return;
        e.preventDefault(); e.stopPropagation();
        group.classList.add('tb-edge-label-group--dragging');
        nodeEl.style.zIndex = 100;
        const startMouseX = e.clientX, startMouseY = e.clientY;
        const origX = parseFloat(nodeEl.style.left) || 0;
        const origY = parseFloat(nodeEl.style.top) || 0;
        const onMove = ev => {
            const newX = Math.max(0, origX + ev.clientX - startMouseX);
            const newY = Math.max(0, origY + ev.clientY - startMouseY);
            nodeEl.style.left = newX + 'px';
            nodeEl.style.top = newY + 'px';
            child._x = newX; child._y = newY;
            redrawEdges(svg, canvas);
        };
        const onUp = () => {
            document.removeEventListener('pointermove', onMove);
            document.removeEventListener('pointerup', onUp);
            nodeEl.style.zIndex = 2;
            canvas.querySelectorAll('.tb-edge-label-group--dragging').forEach(g => g.classList.remove('tb-edge-label-group--dragging'));
            saveUserPosition(childId, child._x, child._y);
        };
        document.addEventListener('pointermove', onMove);
        document.addEventListener('pointerup', onUp);
    });
}

// ── Floating drag ──────────────────────────────────────────────
function makeNodeFloating(nodeEl, nodeId, canvas, svg) {
    const header = nodeEl.querySelector('.tb-node__header');
    if (!header) return;
    header.style.cursor = 'grab';
    let dragging = false, startMouseX, startMouseY, origX, origY;
    header.addEventListener('pointerdown', e => {
        if (e.button !== 0) return;
        if (e.target.closest('button, .tb-opt-handle, .tb-mopt-chip, .tb-branch-handle, [draggable="true"]')) return;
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
        nodeEl.style.left = newX + 'px'; nodeEl.style.top = newY + 'px';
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
        if (n) saveUserPosition(nodeId, n._x, n._y);
    };
    header.addEventListener('pointerup', endDrag);
    header.addEventListener('pointercancel', endDrag);
}

// ── Node DOM ───────────────────────────────────────────────────
function buildNodeDOM(node) {
    const q = getNodeQuestion(node);
    const isMulti = q?.question_type === 'multiple_choice';
    const div = document.createElement('div');
    div.className = `tb-node tb-node--${isMulti ? 'multi' : 'single'}`;
    div.style.left = node._x + 'px';
    div.style.top  = node._y + 'px';
    div.dataset.nodeId = node.id;
    const sizes = loadUserSizes();
    if (sizes[node.id]) {
        if (sizes[node.id].w) div.style.width  = sizes[node.id].w + 'px';
        if (sizes[node.id].h) div.style.height = sizes[node.id].h + 'px';
    }

    if (!q) {
        div.innerHTML = `<div class="tb-node__header"><span class="tb-node__text">⚠ Missing question</span></div>`;
        return div;
    }

    div.innerHTML = `
        <div class="tb-node__header">
            <span class="tb-badge tb-badge--${isMulti ? 'multi' : 'single'}">${isMulti ? 'M' : 'S'}</span>
            <span class="tb-node__text">${esc(q.text)}</span>
            <button class="tb-node__del" data-node-id="${node.id}" title="Delete node + subtree">×</button>
        </div>`;

    if (!isMulti) {
        const optWrap = document.createElement('div');
        optWrap.className = 'tb-node__options';
        q.options.forEach(opt => {
            const child = getSingleBranchChild(node, opt.id);
            const target = child ? getNodeQuestion(child) : null;
            const targetLabel = target
                ? `<span class="tb-opt-target" title="Linked to: ${esc(target.text)}">→ ${esc(target.text.slice(0, 22))}${target.text.length > 22 ? '…' : ''}</span>`
                : '';
            const row = document.createElement('div');
            row.className = 'tb-opt-row' + (child ? ' tb-opt-row--connected' : '');
            row.dataset.optionRow = opt.id;
            row.innerHTML = `
                <span class="tb-opt-dot-s"></span>
                <span class="tb-opt-label" title="${esc(opt.text)}">${esc(opt.text)}</span>
                ${targetLabel}
                ${child
                    ? `<button class="tb-opt-handle tb-disconnect-btn" data-node-id="${child.id}" title="Delete this child branch">×</button>`
                    : `<span class="tb-opt-handle tb-opt-handle--connect" draggable="true" data-opt-id="${opt.id}" data-node-id="${node.id}" title="Drag to connect this option to a question">⟶</span>`
                }`;
            optWrap.appendChild(row);
        });
        div.appendChild(optWrap);
    } else {
        // Multi-choice: chips + branch rows (one per child node)
        const sel = multiSelections[node.id] || new Set();
        const chipWrap = document.createElement('div');
        chipWrap.className = 'tb-node__multi-options';
        q.options.forEach(opt => {
            const chip = document.createElement('span');
            chip.className = 'tb-mopt-chip' + (sel.has(opt.id) ? ' tb-mopt-chip--selected' : '');
            chip.dataset.optId = opt.id;
            chip.dataset.nodeId = node.id;
            chip.innerHTML = `<span class="tb-mopt-checkbox">${sel.has(opt.id) ? '✓' : ''}</span>${esc(opt.text)}`;
            chipWrap.appendChild(chip);
        });
        div.appendChild(chipWrap);

        // Branch handle (visible if chips ticked) — drag this onto a target node
        const handle = document.createElement('div');
        handle.className = 'tb-branch-handle' + (sel.size ? '' : ' tb-branch-handle--hidden');
        handle.dataset.nodeId = node.id;
        if (sel.size) handle.draggable = true;
        handle.innerHTML = `⟶ Drag to a question to link ${sel.size} option${sel.size !== 1 ? 's' : ''}`;
        div.appendChild(handle);

        // Existing child branches for multi-choice
        const children = getChildrenOf(node.id);
        if (children.length) {
            const branchWrap = document.createElement('div');
            branchWrap.className = 'tb-node__branches';
            children.forEach(child => {
                const combo = child.required_option_ids
                    .map(id => { const o = q.options.find(x => x.id === id); return o ? o.text : '?'; })
                    .join(' + ');
                const childQ = getNodeQuestion(child);
                const targetLabel = childQ ? esc(childQ.text.slice(0, 20)) + (childQ.text.length > 20 ? '…' : '') : '<em>(?)</em>';
                const row = document.createElement('div');
                row.className = 'tb-branch-row';
                row.dataset.branchRow = child.id;
                row.innerHTML = `
                    <span class="tb-branch-combo" title="${esc(combo)}">[${esc(combo)}]</span>
                    <span class="tb-branch-arrow">→</span>
                    <span class="tb-opt-target" title="${childQ ? esc(childQ.text) : ''}">${targetLabel}</span>
                    <label class="tb-priority-wrap" title="Branch priority — higher wins when multiple branches match">
                        <span class="tb-priority-label">priority</span>
                        <input type="number" class="tb-priority-input" data-node-id="${child.id}" value="${child.priority}">
                    </label>
                    <button class="tb-branch-del" data-node-id="${child.id}" title="Delete child branch">×</button>`;
                branchWrap.appendChild(row);
            });
            div.appendChild(branchWrap);
        }
    }

    const resize = document.createElement('div');
    resize.className = 'tb-node-resize';
    resize.title = 'Drag to resize';
    div.appendChild(resize);
    return div;
}

// ── Render right panel ─────────────────────────────────────────
function renderTreePanel() {
    const panel = document.getElementById('rightPanel');
    panel.innerHTML = '';

    NODES.forEach(n => { n._x = undefined; n._y = undefined; });

    // Lay out each parent=null node as its own sub-tree, side by side.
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

    // Apply saved positions (override auto-layout)
    const saved = loadUserPositions();
    NODES.forEach(n => {
        if (saved[n.id]) { n._x = saved[n.id].x; n._y = saved[n.id].y; }
        if (n._x === undefined) { n._x = PAD; n._y = PAD; }
    });

    const { w, h } = calcCanvasSize();
    const canvas = document.createElement('div');
    canvas.className = 'tb-canvas';
    const canvasW = Math.max(w, panel.clientWidth);
    const canvasH = Math.max(h, panel.clientHeight);
    canvas.style.width = canvasW + 'px';
    canvas.style.height = canvasH + 'px';
    const svg = makeSvgEl('svg', { class: 'tb-svg', width: canvasW, height: canvasH });
    svg.appendChild(makeSvgEl('defs', {}));
    canvas.appendChild(svg);

    NODES.forEach(n => { if (n._x !== undefined) canvas.appendChild(buildNodeDOM(n)); });

    // Empty-canvas hint when no nodes yet
    if (!NODES.length) {
        const hint = document.createElement('div');
        hint.className = 'tb-empty-canvas';
        hint.innerHTML = `
            <div class="tb-empty-canvas__icon">🌱</div>
            <div class="tb-empty-canvas__text">Drag a question from the library to start the tree</div>`;
        canvas.appendChild(hint);
    }

    panel.appendChild(canvas);
    redrawEdges(svg, canvas);

    canvas.querySelectorAll('.tb-node').forEach(nodeEl => {
        const nodeId = parseInt(nodeEl.dataset.nodeId, 10);
        makeNodeFloating(nodeEl, nodeId, canvas, svg);
        makeNodeResizable(nodeEl, nodeId, canvas, svg);
    });
    makeEdgeLabelsDraggable(svg, canvas);
    attachListeners(canvas);
}

// ── Listeners on canvas ────────────────────────────────────────
function attachListeners(canvas) {
    // Multi-choice chip toggle
    canvas.querySelectorAll('.tb-mopt-chip').forEach(chip => {
        chip.addEventListener('click', () => {
            const nodeId = parseInt(chip.dataset.nodeId, 10);
            const optId = parseInt(chip.dataset.optId, 10);
            if (!multiSelections[nodeId]) multiSelections[nodeId] = new Set();
            const sel = multiSelections[nodeId];
            sel.has(optId) ? sel.delete(optId) : sel.add(optId);
            renderAll();
        });
    });

    // Delete single-choice child branch
    canvas.querySelectorAll('.tb-disconnect-btn').forEach(btn => {
        btn.addEventListener('click', async () => {
            const childId = parseInt(btn.dataset.nodeId, 10);
            const res = await api('delete_node', { node_id: childId });
            if (res.ok) { mutDeleteNode(childId); renderAll(); }
        });
    });

    // Delete multi-choice branch row
    canvas.querySelectorAll('.tb-branch-del').forEach(btn => {
        btn.addEventListener('click', async () => {
            const childId = parseInt(btn.dataset.nodeId, 10);
            const res = await api('delete_node', { node_id: childId });
            if (res.ok) { mutDeleteNode(childId); renderAll(); }
        });
    });

    // Delete node from header
    canvas.querySelectorAll('.tb-node__del').forEach(btn => {
        btn.addEventListener('click', async () => {
            const nodeId = parseInt(btn.dataset.nodeId, 10);
            if (!confirm('Delete this node and all its children?')) return;
            const res = await api('delete_node', { node_id: nodeId });
            if (res.ok) { mutDeleteNode(nodeId); renderAll(); }
        });
    });

    // Single-choice option handle drag → connects that option to whatever node you drop on
    canvas.querySelectorAll('.tb-opt-handle--connect[draggable]').forEach(handle => {
        handle.addEventListener('dragstart', e => {
            dragPayload = {
                type: 'option-out',
                parentNodeId: parseInt(handle.dataset.nodeId, 10),
                optionId: parseInt(handle.dataset.optId, 10),
            };
            e.dataTransfer.effectAllowed = 'link';
            e.dataTransfer.setData('text/plain', 'option-out');
        });
        handle.addEventListener('mousedown', e => e.stopPropagation());
        handle.addEventListener('pointerdown', e => e.stopPropagation());
    });

    // Multi-choice branch handle drag → links the ticked option combo to a target node
    canvas.querySelectorAll('.tb-branch-handle[draggable]').forEach(handle => {
        handle.addEventListener('dragstart', e => {
            const parentNodeId = parseInt(handle.dataset.nodeId, 10);
            const sel = multiSelections[parentNodeId] || new Set();
            dragPayload = {
                type: 'multi-out',
                parentNodeId,
                optionIds: [...sel],
            };
            e.dataTransfer.effectAllowed = 'link';
            e.dataTransfer.setData('text/plain', 'multi-out');
        });
        handle.addEventListener('mousedown', e => e.stopPropagation());
        handle.addEventListener('pointerdown', e => e.stopPropagation());
    });

    // Priority input
    canvas.querySelectorAll('.tb-priority-input').forEach(input => {
        input.addEventListener('change', async () => {
            const nodeId = parseInt(input.dataset.nodeId, 10);
            const priority = parseInt(input.value, 10) || 0;
            const res = await api('update_node_priority', { node_id: nodeId, priority });
            if (res.ok) mutUpdateNodePriority(nodeId, res.priority);
        });
        input.addEventListener('pointerdown', e => e.stopPropagation());
        input.addEventListener('mousedown', e => e.stopPropagation());
    });

    // Drop targets: single-choice option rows
    canvas.querySelectorAll('[data-option-row]').forEach(row => {
        row.addEventListener('dragover', e => {
            if (dragPayload?.type !== 'library-question') return;
            e.preventDefault();
            row.classList.add('tb-opt-row--drop-over');
        });
        row.addEventListener('dragleave', () => row.classList.remove('tb-opt-row--drop-over'));
        row.addEventListener('drop', async e => {
            if (dragPayload?.type !== 'library-question') {
                // Let outgoing drags bubble to the node-level handler instead of swallowing them.
                row.classList.remove('tb-opt-row--drop-over');
                return;
            }
            e.preventDefault(); e.stopPropagation();
            row.classList.remove('tb-opt-row--drop-over');
            const payload = dragPayload;
            dragPayload = null;
            const parentNodeEl = row.closest('.tb-node');
            const parentNodeId = parseInt(parentNodeEl.dataset.nodeId, 10);
            const optionId = parseInt(row.dataset.optionRow, 10);
            const parentNode = getNode(parentNodeId);
            // Prevent duplicate single-option branches
            if (getSingleBranchChild(parentNode, optionId)) {
                alert('This option already leads to another node. Delete that connection first.');
                return;
            }
            if (questionInAncestry(parentNodeId, payload.questionId)) {
                alert('This would create a loop — that question already appears earlier on this branch.');
                return;
            }
            const res = await api('add_node', {
                parent_id: parentNodeId,
                question_id: payload.questionId,
                required_option_ids: [optionId],
            });
            if (res.ok) { mutAddNode(res.node); renderAll(); }
        });
    });

    const isOutgoingDrag = t => t === 'option-out' || t === 'multi-out';
    const acceptsDrag = t => t === 'library-question' || isOutgoingDrag(t);

    // Shared drop handler — wires the dragPayload to the target.
    // If the target is "loose" (no parent, no children) we WIRE it in place;
    // otherwise we CLONE (create a new node referencing the target's question).
    async function dropFromOutgoing(payload, targetNodeId) {
        const targetNode = getNode(targetNodeId);
        if (!targetNode) return;
        const requiredOptions = payload.type === 'option-out' ? [payload.optionId] : payload.optionIds;
        if (!requiredOptions || !requiredOptions.length) return;

        if (questionInAncestry(payload.parentNodeId, targetNode.question_id)) {
            alert('This would create a loop — that question already appears earlier on this branch.');
            return;
        }

        const hasChildren = NODES.some(n => n.parent_id === targetNode.id);
        const isLoose = targetNode.parent_id == null && !hasChildren;

        if (isLoose) {
            const res = await api('wire_node', {
                node_id: targetNode.id,
                parent_id: payload.parentNodeId,
                required_option_ids: requiredOptions,
            });
            if (res.ok) {
                targetNode.parent_id = res.node.parent_id;
                targetNode.required_option_ids = res.node.required_option_ids;
                if (payload.type === 'multi-out') multiSelections[payload.parentNodeId] = new Set();
                renderAll();
            }
            return;
        }

        // Otherwise clone — create a new node referencing the same question
        const res = await api('add_node', {
            parent_id: payload.parentNodeId,
            question_id: targetNode.question_id,
            required_option_ids: requiredOptions,
        });
        if (res.ok) {
            if (payload.type === 'multi-out') multiSelections[payload.parentNodeId] = new Set();
            mutAddNode(res.node); renderAll();
        }
    }

    // Drop on single-choice NODE body
    canvas.querySelectorAll('.tb-node--single').forEach(node => {
        node.addEventListener('dragover', e => {
            const t = dragPayload?.type;
            if (!acceptsDrag(t)) return;
            if (t === 'library-question' && e.target.closest('[data-option-row]')) return;
            if (isOutgoingDrag(t) && dragPayload.parentNodeId === parseInt(node.dataset.nodeId, 10)) return;
            e.preventDefault();
            node.classList.add('tb-node--drop-target');
        });
        node.addEventListener('dragleave', e => {
            if (!node.contains(e.relatedTarget)) node.classList.remove('tb-node--drop-target');
        });
        node.addEventListener('drop', async e => {
            e.preventDefault(); e.stopPropagation();
            node.classList.remove('tb-node--drop-target');
            if (!dragPayload) return;
            const payload = dragPayload;
            dragPayload = null;
            const targetNodeId = parseInt(node.dataset.nodeId, 10);

            if (payload.type === 'library-question') {
                const parentNode = getNode(targetNodeId);
                const parentQ = getNodeQuestion(parentNode);
                if (!parentQ) return;
                const freeOption = parentQ.options.find(o => !getSingleBranchChild(parentNode, o.id));
                if (!freeOption) {
                    alert('All options of "' + parentQ.text.slice(0, 40) + '" are already linked. Drop the question on a specific option row, or add a new option.');
                    return;
                }
                if (questionInAncestry(targetNodeId, payload.questionId)) {
                    alert('This would create a loop — that question already appears earlier on this branch.');
                    return;
                }
                const res = await api('add_node', {
                    parent_id: targetNodeId,
                    question_id: payload.questionId,
                    required_option_ids: [freeOption.id],
                });
                if (res.ok) { mutAddNode(res.node); renderAll(); }
            } else if (isOutgoingDrag(payload.type)) {
                await dropFromOutgoing(payload, targetNodeId);
            }
        });
    });

    // Drop on multi-choice node
    canvas.querySelectorAll('.tb-node--multi').forEach(node => {
        node.addEventListener('dragover', e => {
            const t = dragPayload?.type;
            if (!acceptsDrag(t)) return;
            // Only library-question drops on existing branch rows are nonsensical; outgoing drags should bubble.
            if (t === 'library-question' && e.target.closest('[data-branch-row]')) return;
            if (isOutgoingDrag(t) && dragPayload.parentNodeId === parseInt(node.dataset.nodeId, 10)) return;
            e.preventDefault();
            node.classList.add('tb-node--drop-target');
        });
        node.addEventListener('dragleave', e => {
            if (!node.contains(e.relatedTarget)) node.classList.remove('tb-node--drop-target');
        });
        node.addEventListener('drop', async e => {
            e.preventDefault(); e.stopPropagation();
            node.classList.remove('tb-node--drop-target');
            if (!dragPayload) return;
            const payload = dragPayload;
            dragPayload = null;
            const targetNodeId = parseInt(node.dataset.nodeId, 10);

            if (payload.type === 'library-question') {
                const sel = multiSelections[targetNodeId] || new Set();
                if (!sel.size) {
                    alert('Tick one or more options on this multi-choice node first.');
                    return;
                }
                if (questionInAncestry(targetNodeId, payload.questionId)) {
                    alert('This would create a loop — that question already appears earlier on this branch.');
                    return;
                }
                const res = await api('add_node', {
                    parent_id: targetNodeId,
                    question_id: payload.questionId,
                    required_option_ids: [...sel],
                });
                if (res.ok) {
                    multiSelections[targetNodeId] = new Set();
                    mutAddNode(res.node); renderAll();
                }
            } else if (isOutgoingDrag(payload.type)) {
                await dropFromOutgoing(payload, targetNodeId);
            }
        });
    });

    // Drop on empty canvas → creates a parent=null node.
    // The first one becomes the walk's root; subsequent ones are floating
    // until wired in via a parent's option/branch slot.
    canvas.addEventListener('dragover', e => {
        if (dragPayload?.type !== 'library-question') return;
        if (e.target.closest('.tb-node')) return;
        e.preventDefault();
    });
    canvas.addEventListener('drop', async e => {
        if (dragPayload?.type !== 'library-question') return;
        if (e.target.closest('.tb-node')) return;
        e.preventDefault();
        const payload = dragPayload;
        dragPayload = null;
        // Capture drop position so the new node lands where the user dropped it
        const rect = canvas.getBoundingClientRect();
        const x = Math.max(0, e.clientX - rect.left - NODE_W / 2);
        const y = Math.max(0, e.clientY - rect.top - 20);
        const res = await api('add_node', {
            parent_id: null,
            question_id: payload.questionId,
            required_option_ids: [],
        });
        if (res.ok) {
            mutAddNode(res.node);
            saveUserPosition(res.node.id, x, y);
            renderAll();
        }
    });
}

// ── Left panel ─────────────────────────────────────────────────
function renderLeftPanel() {
    const panel = document.getElementById('leftPanel');
    panel.innerHTML = QUESTIONS.map(q => {
        const isMulti = q.question_type === 'multiple_choice';
        const chips = q.options.map(o =>
            `<span class="tb-opt-chip tb-opt-chip--${isMulti ? 'multi' : 'single'}">${esc(o.text)}</span>`
        ).join('');
        const usedBadge = q.used_count
            ? `<span class="tb-lib-used" title="Used in ${q.used_count} node${q.used_count > 1 ? 's' : ''}">×${q.used_count}</span>`
            : '<span class="tb-lib-unused">unused</span>';
        return `
            <div class="tb-q-card tb-q-card--${isMulti ? 'multi' : 'single'}"
                 draggable="true" data-question-id="${q.id}">
                <div class="tb-q-card__header">
                    <span class="tb-badge tb-badge--${isMulti ? 'multi' : 'single'}">${isMulti ? 'M' : 'S'}</span>
                    <span class="tb-q-card__text">${esc(q.text)}</span>
                    ${usedBadge}
                </div>
                <div class="tb-q-card__options">
                    ${chips || '<span class="tb-no-options">no options yet</span>'}
                    <button class="tb-btn-add-opt" data-question-id="${q.id}">+ option</button>
                </div>
            </div>`;
    }).join('');

    panel.querySelectorAll('.tb-q-card').forEach(card => {
        card.addEventListener('dragstart', e => {
            dragPayload = { type: 'library-question', questionId: parseInt(card.dataset.questionId, 10) };
            card.classList.add('tb-dragging');
            e.dataTransfer.effectAllowed = 'copy';
            e.dataTransfer.setData('text/plain', 'library-question');
        });
        card.addEventListener('dragend', () => card.classList.remove('tb-dragging'));
    });
    panel.querySelectorAll('.tb-btn-add-opt').forEach(btn => {
        btn.addEventListener('click', e => {
            e.stopPropagation();
            showAddOptionModal(parseInt(btn.dataset.questionId, 10));
        });
    });
}

function renderAll() { renderLeftPanel(); renderTreePanel(); refreshUsedCounts(); }
function refreshUsedCounts() {
    const counts = {};
    NODES.forEach(n => { counts[n.question_id] = (counts[n.question_id] || 0) + 1; });
    QUESTIONS.forEach(q => { q.used_count = counts[q.id] || 0; });
}

// ── Modal ──────────────────────────────────────────────────────
let _confirm = null;
function openModal(title, body, onConfirm) {
    document.getElementById('modalTitle').textContent = title;
    document.getElementById('modalBody').innerHTML = body;
    document.getElementById('modalOverlay').style.display = 'flex';
    _confirm = onConfirm;
    requestAnimationFrame(() => { const i = document.querySelector('#modalBody input'); if (i) i.focus(); });
}
function closeModal() { document.getElementById('modalOverlay').style.display = 'none'; _confirm = null; }
function showAddQuestionModal() {
    openModal('Add Question to Library',
        `<div class="tb-modal-field"><label>Question text</label>
         <input id="mQText" class="tb-input" placeholder="e.g. What is your budget range?"></div>
         <div class="tb-modal-field"><label>Type</label>
         <div class="tb-type-toggle">
           <button class="tb-type-btn tb-type-btn--active" data-type="single_choice">Single choice</button>
           <button class="tb-type-btn" data-type="multiple_choice">Multiple choice</button>
         </div></div>`,
        async () => {
            const text = document.getElementById('mQText').value.trim();
            if (!text) return document.getElementById('mQText').focus();
            const active = document.querySelector('.tb-type-toggle .tb-type-btn--active');
            const res = await api('add_question', { text, question_type: active?.dataset.type || 'single_choice' });
            if (res.ok) { mutAddQuestion(res.question); closeModal(); renderAll(); }
        });
    document.querySelectorAll('.tb-type-btn').forEach(b => {
        b.addEventListener('click', () => {
            document.querySelectorAll('.tb-type-btn').forEach(x => x.classList.remove('tb-type-btn--active'));
            b.classList.add('tb-type-btn--active');
        });
    });
}
function showAddOptionModal(qId) {
    const q = getQ(qId); if (!q) return;
    openModal(`Add option — "${q.text.slice(0, 40)}${q.text.length > 40 ? '…' : ''}"`,
        `<div class="tb-modal-field"><label>Option text</label>
         <input id="mOptText" class="tb-input" placeholder="e.g. Yes"></div>`,
        async () => {
            const text = document.getElementById('mOptText').value.trim();
            if (!text) return document.getElementById('mOptText').focus();
            const res = await api('add_option', { question_id: qId, text });
            if (res.ok) { mutAddOption(qId, res.option); closeModal(); renderAll(); }
        });
}

// ── Init ───────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    refreshUsedCounts();
    renderAll();
    document.getElementById('btnAddQuestion').addEventListener('click', showAddQuestionModal);
    const resetBtn = document.getElementById('btnResetLayout');
    if (resetBtn) {
        resetBtn.addEventListener('click', () => {
            if (confirm('Reset all node positions and sizes to defaults?')) {
                clearUserPositions(); clearUserSizes(); renderAll();
            }
        });
    }
    document.getElementById('modalCancel').addEventListener('click', closeModal);
    document.getElementById('modalConfirm').addEventListener('click', () => { if (_confirm) _confirm(); });
    document.getElementById('modalOverlay').addEventListener('click', e => {
        if (e.target.id === 'modalOverlay') closeModal();
    });
    document.addEventListener('keydown', e => {
        if (e.key === 'Escape') closeModal();
        if (e.key === 'Enter' && document.getElementById('modalOverlay').style.display !== 'none') {
            e.preventDefault(); if (_confirm) _confirm();
        }
    });
    document.addEventListener('dragend', () => { dragPayload = null; });
});
