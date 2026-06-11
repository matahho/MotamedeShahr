/* tree_builder.js — algorithmic tree with SVG edges */
'use strict';

// QUESTIONS + QUESTIONNAIRE_ID injected from template
const NODE_W    = 260;
const NODE_BASE = 52;   // header height
const OPT_H     = 28;   // per option / branch row
const H_GAP     = 80;
const V_GAP     = 110;
const PAD       = 30;   // canvas padding

let dragPayload = null;          // {type:'question'|'option'|'branch-handle', ...}
let multiSelections = {};        // { questionId: Set<optionId> }

// ── Helpers ────────────────────────────────────────────────────
function getQ(id) { return QUESTIONS.find(q => q.id === id); }
function esc(s) {
    return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}
function getCsrf() {
    const m = document.cookie.split(';').map(c=>c.trim()).find(c=>c.startsWith('csrftoken='));
    return m ? decodeURIComponent(m.split('=')[1]) : '';
}

// ── Tree analysis (branches are the only edge type now) ────────
function getSingleBranch(q, optId) {
    // Returns the branch whose required_options is exactly [optId]
    return q.branches.find(b => b.required_option_ids.length === 1 && b.required_option_ids[0] === optId);
}
function pointedTo() {
    const s = new Set();
    QUESTIONS.forEach(q => {
        q.branches.forEach(b => { if (b.next_question_id) s.add(b.next_question_id); });
    });
    return s;
}
function findRoots() {
    const pt = pointedTo();
    return QUESTIONS.filter(q => !pt.has(q.id));
}
function getChildren(q) {
    const ids = new Set();
    q.branches.forEach(b => { if (b.next_question_id) ids.add(b.next_question_id); });
    return [...ids].map(id => getQ(id)).filter(Boolean);
}
function getInTreeIds() {
    const visited = new Set();
    function dfs(id) {
        if (visited.has(id)) return;
        visited.add(id);
        const q = getQ(id);
        if (!q) return;
        q.branches.forEach(b => { if (b.next_question_id) dfs(b.next_question_id); });
    }
    findRoots().forEach(r => dfs(r.id));
    return visited;
}
function nodeHeight(q) {
    const rows = q.question_type === 'single_choice'
        ? q.options.length
        : q.options.length + q.branches.length + 1; // +1 for handle row
    return NODE_BASE + Math.max(rows, 1) * OPT_H + 8;
}

// ── Layout algorithm ───────────────────────────────────────────
function subtreeWidth(qId, visited = new Set()) {
    if (visited.has(qId)) return NODE_W;
    visited.add(qId);
    const q = getQ(qId);
    if (!q) return NODE_W;
    const children = getChildren(q);
    if (!children.length) return NODE_W;
    const sum = children.reduce((s, c) => s + subtreeWidth(c.id, new Set(visited)) + H_GAP, -H_GAP);
    return Math.max(NODE_W, sum);
}

function assignPositions(qId, x, y, visited = new Set()) {
    if (visited.has(qId)) return;
    visited.add(qId);
    const q = getQ(qId);
    if (!q) return;
    q._x = x;
    q._y = y;
    const children = getChildren(q);
    if (!children.length) return;
    const widths = children.map(c => subtreeWidth(c.id));
    const totalW = widths.reduce((s, w) => s + w + H_GAP, -H_GAP);
    let cx = x + NODE_W / 2 - totalW / 2;
    children.forEach((child, i) => {
        assignPositions(child.id, cx, y + nodeHeight(q) + V_GAP, new Set(visited));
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
function mutCreateBranch(qId, branch) {
    const q = getQ(qId);
    if (q) q.branches.push(branch);
}
function mutDeleteBranch(qId, branchId) {
    const q = getQ(qId);
    if (q) q.branches = q.branches.filter(b => b.id !== branchId);
}
function mutUpdateBranchPriority(qId, branchId, priority) {
    const q = getQ(qId);
    if (!q) return;
    const b = q.branches.find(x => x.id === branchId);
    if (b) b.priority = priority;
}

// ── Persistent node positions (localStorage, per questionnaire) ─
const STORAGE_KEY = `tb_positions_${QUESTIONNAIRE_ID}`;

function loadUserPositions() {
    try {
        const raw = JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}');
        // Clamp any out-of-bounds saved positions so nodes never get lost off-screen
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
function saveUserPosition(qId, x, y) {
    const all = loadUserPositions();
    all[qId] = { x, y };
    localStorage.setItem(STORAGE_KEY, JSON.stringify(all));
}
function clearUserPositions() {
    localStorage.removeItem(STORAGE_KEY);
}

const SIZES_KEY = `tb_sizes_${QUESTIONNAIRE_ID}`;
function loadUserSizes() {
    try { return JSON.parse(localStorage.getItem(SIZES_KEY) || '{}'); }
    catch { return {}; }
}
function saveUserSize(qId, w, h) {
    const all = loadUserSizes();
    all[qId] = { w, h };
    localStorage.setItem(SIZES_KEY, JSON.stringify(all));
}
function clearUserSizes() {
    localStorage.removeItem(SIZES_KEY);
}

// ── Canvas size calculation ────────────────────────────────────
function calcCanvasSize() {
    let maxX = 0, maxY = 0;
    QUESTIONS.forEach(q => {
        if (q._x !== undefined) {
            maxX = Math.max(maxX, q._x + NODE_W);
            maxY = Math.max(maxY, q._y + nodeHeight(q));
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

// Get a point on an element, expressed in canvas-local coordinates
function elPoint(el, canvasRect, side) {
    const r = el.getBoundingClientRect();
    if (side === 'right')  return { x: r.right - canvasRect.left, y: r.top + r.height/2 - canvasRect.top };
    if (side === 'left')   return { x: r.left  - canvasRect.left, y: r.top + r.height/2 - canvasRect.top };
    if (side === 'top')    return { x: r.left + r.width/2 - canvasRect.left, y: r.top - canvasRect.top };
    if (side === 'bottom') return { x: r.left + r.width/2 - canvasRect.left, y: r.bottom - canvasRect.top };
}

function drawEdge(svg, x1, y1, x2, y2, label, fromRight, targetQId) {
    // Exit horizontally from the option row, enter vertically into top of child.
    const dx = x2 - x1;
    const dy = y2 - y1;
    const horizExit = fromRight ? Math.max(40, Math.abs(dx) * 0.4) : -Math.max(40, Math.abs(dx) * 0.4);
    const cp1x = x1 + horizExit;
    const cp1y = y1;
    const cp2x = x2;
    const cp2y = y2 - Math.max(40, Math.abs(dy) * 0.4);

    const path = makeSvgEl('path', {
        class: 'tb-edge',
        d: `M ${x1} ${y1} C ${cp1x} ${cp1y} ${cp2x} ${cp2y} ${x2} ${y2}`,
    });
    svg.appendChild(path);

    // Arrowhead — tip at endpoint, pointing down (into top of child)
    const arrow = makeSvgEl('polygon', {
        class: 'tb-edge-arrow',
        points: `${x2},${y2} ${x2 - 5},${y2 - 8} ${x2 + 5},${y2 - 8}`,
    });
    svg.appendChild(arrow);

    if (label) {
        // Place label near the parent end of the curve so it doesn't overlap nodes
        const lx = x1 + horizExit * 0.6;
        const ly = y1 + dy * 0.15;
        const truncated = label.length > 20 ? label.slice(0, 18) + '…' : label;
        const charW = 6.5;
        const w = truncated.length * charW + 12;
        const group = makeSvgEl('g', {
            class: 'tb-edge-label-group',
            'data-target-q': targetQId || '',
        });
        const bg = makeSvgEl('rect', {
            x: lx - w/2, y: ly - 9,
            width: w, height: 18, rx: 9,
            fill: '#ffffff', stroke: '#cbd5e1', 'stroke-width': 1,
        });
        const txt = makeSvgEl('text', {
            class: 'tb-edge-label',
            x: lx, y: ly + 4, 'text-anchor': 'middle',
        });
        txt.textContent = truncated;
        group.appendChild(bg);
        group.appendChild(txt);
        svg.appendChild(group);
    }
}

function renderEdges(svg, canvas) {
    if (!canvas) return;
    const cRect = canvas.getBoundingClientRect();

    QUESTIONS.forEach(parent => {
        if (parent._x === undefined) return;
        const parentNode = canvas.querySelector(`.tb-node[data-question-id="${parent.id}"]`);
        if (!parentNode) return;

        const drawOne = (rowEl, childId, label) => {
            const child = getQ(childId);
            if (!child || child._x === undefined) return;
            const childNode = canvas.querySelector(`.tb-node[data-question-id="${child.id}"]`);
            if (!childNode || !rowEl) return;
            // Pick side based on parent vs child horizontal positions
            const fromRight = (parent._x + NODE_W / 2) <= (child._x + NODE_W / 2);
            const start = elPoint(rowEl, cRect, fromRight ? 'right' : 'left');
            const end = elPoint(childNode, cRect, 'top');
            drawEdge(svg, start.x, start.y, end.x, end.y, label, fromRight, child.id);
        };

        if (parent.question_type === 'single_choice') {
            parent.options.forEach(opt => {
                const branch = getSingleBranch(parent, opt.id);
                if (!branch || !branch.next_question_id) return;
                const row = parentNode.querySelector(`[data-option-row="${opt.id}"]`);
                drawOne(row, branch.next_question_id, opt.text);
            });
        } else {
            parent.branches.forEach(branch => {
                if (!branch.next_question_id) return;
                const row = parentNode.querySelector(`[data-branch-row="${branch.id}"]`);
                const combo = branch.required_option_ids
                    .map(id => { const o = parent.options.find(x => x.id === id); return o ? o.text : '?'; })
                    .join(' + ');
                drawOne(row, branch.next_question_id, combo);
            });
        }
    });
}

// ── Node DOM building ──────────────────────────────────────────
function buildNode(q) {
    const isMulti = q.question_type === 'multiple_choice';
    const div = document.createElement('div');
    div.className = `tb-node tb-node--${isMulti ? 'multi' : 'single'}`;
    div.style.left = q._x + 'px';
    div.style.top  = q._y + 'px';
    div.dataset.questionId = q.id;
    // Apply saved custom size if any
    const sizes = loadUserSizes();
    if (sizes[q.id]) {
        if (sizes[q.id].w) div.style.width  = sizes[q.id].w + 'px';
        if (sizes[q.id].h) div.style.height = sizes[q.id].h + 'px';
    }

    // Header
    div.innerHTML = `
        <div class="tb-node__header">
            <span class="tb-badge tb-badge--${isMulti ? 'multi' : 'single'}">${isMulti ? 'M' : 'S'}</span>
            <span class="tb-node__text">${esc(q.text)}</span>
        </div>`;

    if (!isMulti) {
        // Single-choice: option rows. Each option has a branch (or not).
        const optWrap = document.createElement('div');
        optWrap.className = 'tb-node__options';
        q.options.forEach(opt => {
            const branch = getSingleBranch(q, opt.id);
            const target = (branch && branch.next_question_id) ? getQ(branch.next_question_id) : null;
            const targetLabel = target
                ? `<span class="tb-opt-target" title="Linked to: ${esc(target.text)}">→ ${esc(target.text.slice(0, 22))}${target.text.length > 22 ? '…' : ''}</span>`
                : '';
            const row = document.createElement('div');
            row.className = 'tb-opt-row' + (branch ? ' tb-opt-row--connected' : '');
            row.dataset.optionRow = opt.id;
            row.innerHTML = `
                <span class="tb-opt-dot-s"></span>
                <span class="tb-opt-label" title="${esc(opt.text)}">${esc(opt.text)}</span>
                ${targetLabel}
                ${branch
                    ? `<button class="tb-opt-handle tb-disconnect-btn" data-branch-id="${branch.id}" data-q-id="${q.id}" title="Disconnect">×</button>`
                    : `<span class="tb-opt-handle" draggable="true" data-opt-id="${opt.id}" data-q-id="${q.id}" title="Drag to connect">⟶</span>`
                }`;
            optWrap.appendChild(row);
        });
        div.appendChild(optWrap);
    } else {
        // Multi-choice: selectable option chips
        const sel = multiSelections[q.id] || new Set();
        const chipWrap = document.createElement('div');
        chipWrap.className = 'tb-node__multi-options';
        q.options.forEach(opt => {
            const chip = document.createElement('span');
            chip.className = 'tb-mopt-chip' + (sel.has(opt.id) ? ' tb-mopt-chip--selected' : '');
            chip.dataset.optId = opt.id;
            chip.dataset.qId = q.id;
            chip.innerHTML = `<span class="tb-mopt-checkbox">${sel.has(opt.id) ? '✓' : ''}</span>${esc(opt.text)}`;
            chipWrap.appendChild(chip);
        });
        div.appendChild(chipWrap);

        // Drag handle (visible when options selected)
        const handle = document.createElement('div');
        handle.className = 'tb-branch-handle' + (sel.size ? '' : ' tb-branch-handle--hidden');
        handle.draggable = true;
        handle.dataset.qId = q.id;
        handle.dataset.type = 'branch-handle';
        handle.innerHTML = `⟶ Link ${sel.size} option${sel.size !== 1 ? 's' : ''} to…`;
        div.appendChild(handle);

        // Existing combo branches (multi-option). Single-option branches are
        // already rendered as option rows above (well, in single-choice nodes).
        // In multi-choice, show ALL branches here.
        if (q.branches.length) {
            const branchWrap = document.createElement('div');
            branchWrap.className = 'tb-node__branches';
            q.branches.forEach(branch => {
                const combo = branch.required_option_ids
                    .map(id => { const o = q.options.find(x => x.id === id); return o ? o.text : '?'; })
                    .join(' + ');
                const target = branch.next_question_id ? getQ(branch.next_question_id) : null;
                const targetLabel = target
                    ? esc(target.text.slice(0, 20)) + (target.text.length > 20 ? '…' : '')
                    : '<em>(leaf)</em>';
                const row = document.createElement('div');
                row.className = 'tb-branch-row';
                row.dataset.branchRow = branch.id;
                row.innerHTML = `
                    <span class="tb-branch-combo" title="${esc(combo)}">[${esc(combo)}]</span>
                    <span class="tb-branch-arrow">→</span>
                    <span class="tb-opt-target" title="${target ? esc(target.text) : ''}">${targetLabel}</span>
                    <label class="tb-priority-wrap" title="Branch priority — higher wins when multiple branches match the user's selection">
                        <span class="tb-priority-label">priority</span>
                        <input type="number" class="tb-priority-input" data-branch-id="${branch.id}" data-q-id="${q.id}" value="${branch.priority}">
                    </label>
                    <button class="tb-branch-del" data-branch-id="${branch.id}" data-q-id="${q.id}" title="Delete branch">×</button>`;
                branchWrap.appendChild(row);
            });
            div.appendChild(branchWrap);
        }
    }

    // Resize handle (bottom-right corner)
    const resize = document.createElement('div');
    resize.className = 'tb-node-resize';
    resize.title = 'Drag to resize';
    div.appendChild(resize);

    return div;
}

// ── Edge redraw (live during float-drag) ───────────────────────
function redrawEdges(svg, canvas) {
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    renderEdges(svg, canvas);
}

// ── Make a node floatable with mouse (pointer events) ──────────
function makeNodeFloating(nodeEl, qId, canvas, svg) {
    const header = nodeEl.querySelector('.tb-node__header');
    if (!header) return;
    header.style.cursor = 'grab';

    let dragging = false;
    let startMouseX, startMouseY, origX, origY;

    header.addEventListener('pointerdown', e => {
        if (e.button !== 0) return;
        // Don't start a move-drag if user clicked something interactive
        if (e.target.closest('button, .tb-opt-handle, .tb-mopt-chip, .tb-branch-handle, [draggable="true"]')) return;
        dragging = true;
        startMouseX = e.clientX;
        startMouseY = e.clientY;
        origX = parseFloat(nodeEl.style.left) || 0;
        origY = parseFloat(nodeEl.style.top) || 0;
        nodeEl.style.zIndex = 100;
        header.style.cursor = 'grabbing';
        header.setPointerCapture(e.pointerId);
        e.preventDefault();
    });

    header.addEventListener('pointermove', e => {
        if (!dragging) return;
        const dx = e.clientX - startMouseX;
        const dy = e.clientY - startMouseY;
        const newX = Math.max(0, origX + dx);
        const newY = Math.max(0, origY + dy);
        nodeEl.style.left = newX + 'px';
        nodeEl.style.top = newY + 'px';
        const q = getQ(qId);
        if (q) { q._x = newX; q._y = newY; }
        // Grow canvas if dragged past the edge
        const needW = newX + NODE_W + PAD;
        const needH = newY + nodeHeight(q) + PAD;
        if (needW > parseFloat(canvas.style.width))  canvas.style.width  = needW + 'px';
        if (needH > parseFloat(canvas.style.height)) canvas.style.height = needH + 'px';
        svg.setAttribute('width', parseFloat(canvas.style.width));
        svg.setAttribute('height', parseFloat(canvas.style.height));
        redrawEdges(svg, canvas);
    });

    function endDrag(e) {
        if (!dragging) return;
        dragging = false;
        header.style.cursor = 'grab';
        nodeEl.style.zIndex = 2;
        try { header.releasePointerCapture(e.pointerId); } catch {}
        const q = getQ(qId);
        if (q) saveUserPosition(qId, q._x, q._y);
    }
    header.addEventListener('pointerup', endDrag);
    header.addEventListener('pointercancel', endDrag);
}

// ── Resize handle (corner of every node) ───────────────────────
function makeNodeResizable(nodeEl, qId, canvas, svg) {
    const handle = nodeEl.querySelector('.tb-node-resize');
    if (!handle) return;

    handle.addEventListener('pointerdown', e => {
        if (e.button !== 0) return;
        e.preventDefault();
        e.stopPropagation();
        const startX = e.clientX;
        const startY = e.clientY;
        const startW = nodeEl.offsetWidth;
        const startH = nodeEl.offsetHeight;
        handle.setPointerCapture(e.pointerId);
        nodeEl.classList.add('tb-node--resizing');

        const onMove = ev => {
            const dx = ev.clientX - startX;
            const dy = ev.clientY - startY;
            const newW = Math.max(180, Math.min(800, startW + dx));
            const newH = Math.max(80,  Math.min(800, startH + dy));
            nodeEl.style.width  = newW + 'px';
            nodeEl.style.height = newH + 'px';
            // Live redraw edges so they still match the resized node
            redrawEdges(svg, canvas);
        };
        const onUp = ev => {
            try { handle.releasePointerCapture(ev.pointerId); } catch {}
            nodeEl.classList.remove('tb-node--resizing');
            saveUserSize(qId, nodeEl.offsetWidth, nodeEl.offsetHeight);
            handle.removeEventListener('pointermove', onMove);
            handle.removeEventListener('pointerup', onUp);
            handle.removeEventListener('pointercancel', onUp);
        };
        handle.addEventListener('pointermove', onMove);
        handle.addEventListener('pointerup', onUp);
        handle.addEventListener('pointercancel', onUp);
    });
}

// ── Edge-label drag (moves the target node) ────────────────────
// Delegated once on the SVG. Survives across re-renders of edge content
// because the SVG element itself is reused.
function makeEdgeLabelsDraggable(svg, canvas) {
    if (svg._labelDragWired) return;
    svg._labelDragWired = true;

    svg.addEventListener('pointerdown', e => {
        if (e.button !== 0) return;
        const group = e.target.closest('.tb-edge-label-group');
        if (!group) return;
        const childId = parseInt(group.dataset.targetQ, 10);
        if (!childId) return;
        const child = getQ(childId);
        const nodeEl = canvas.querySelector(`.tb-node[data-question-id="${childId}"]`);
        if (!child || !nodeEl) return;

        e.preventDefault();
        e.stopPropagation();
        group.classList.add('tb-edge-label-group--dragging');
        nodeEl.style.zIndex = 100;

        const startMouseX = e.clientX;
        const startMouseY = e.clientY;
        const origX = parseFloat(nodeEl.style.left) || 0;
        const origY = parseFloat(nodeEl.style.top) || 0;

        const onMove = ev => {
            const dx = ev.clientX - startMouseX;
            const dy = ev.clientY - startMouseY;
            const newX = Math.max(0, origX + dx);
            const newY = Math.max(0, origY + dy);
            nodeEl.style.left = newX + 'px';
            nodeEl.style.top = newY + 'px';
            child._x = newX;
            child._y = newY;
            const needW = newX + NODE_W + PAD;
            const needH = newY + nodeHeight(child) + PAD;
            if (needW > parseFloat(canvas.style.width))  canvas.style.width  = needW + 'px';
            if (needH > parseFloat(canvas.style.height)) canvas.style.height = needH + 'px';
            svg.setAttribute('width', parseFloat(canvas.style.width));
            svg.setAttribute('height', parseFloat(canvas.style.height));
            redrawEdges(svg, canvas);
        };
        const onUp = () => {
            document.removeEventListener('pointermove', onMove);
            document.removeEventListener('pointerup', onUp);
            nodeEl.style.zIndex = 2;
            // The group element may have been replaced by redrawEdges — find it again to clear class
            canvas.querySelectorAll('.tb-edge-label-group--dragging')
                  .forEach(g => g.classList.remove('tb-edge-label-group--dragging'));
            saveUserPosition(childId, child._x, child._y);
        };
        document.addEventListener('pointermove', onMove);
        document.addEventListener('pointerup', onUp);
    });
}

// ── Render pipeline ────────────────────────────────────────────
function renderTreePanel() {
    const panel = document.getElementById('rightPanel');
    panel.innerHTML = '';

    if (!QUESTIONS.length) {
        panel.innerHTML = `<div class="tb-empty-canvas">
            <div class="tb-empty-canvas__icon">🌱</div>
            <div class="tb-empty-canvas__text">Add questions on the left to get started</div>
        </div>`;
        return;
    }

    // Reset positions to clear stale layout from previous renders
    QUESTIONS.forEach(q => { q._x = undefined; q._y = undefined; });

    // Auto-layout (default positioning)
    const roots = findRoots();
    let curX = PAD;
    const posVisited = new Set();
    roots.forEach(r => {
        assignPositions(r.id, curX, PAD, posVisited);
        curX += subtreeWidth(r.id) + H_GAP * 2;
    });

    // Override with user-saved positions (free-floating mode)
    const saved = loadUserPositions();
    QUESTIONS.forEach(q => {
        if (saved[q.id]) {
            q._x = saved[q.id].x;
            q._y = saved[q.id].y;
        }
    });
    // Stagger orphan questions in a grid at the top so they don't overlap
    let orphanIdx = 0;
    QUESTIONS.forEach(q => {
        if (q._x === undefined) {
            q._x = PAD + (orphanIdx % 4) * (NODE_W + H_GAP);
            q._y = PAD + Math.floor(orphanIdx / 4) * (NODE_BASE + 250);
            orphanIdx++;
        }
    });

    const { w, h } = calcCanvasSize();

    // Canvas container — always slightly larger than the visible panel
    // so users have room to drop new questions in empty space
    const canvas = document.createElement('div');
    canvas.className = 'tb-canvas';
    const canvasW = Math.max(w, panel.clientWidth);
    const canvasH = Math.max(h, panel.clientHeight);
    canvas.style.width  = canvasW + 'px';
    canvas.style.height = canvasH + 'px';

    // SVG for edges
    const svg = makeSvgEl('svg', {
        class: 'tb-svg',
        width: canvasW,
        height: canvasH,
    });
    // Arrow marker
    const defs = makeSvgEl('defs', {});
    svg.appendChild(defs);
    canvas.appendChild(svg);

    // Render every positioned question first (even orphans)
    QUESTIONS.forEach(q => {
        if (q._x !== undefined) canvas.appendChild(buildNode(q));
    });

    panel.appendChild(canvas);

    // Edges depend on real DOM positions — draw AFTER nodes are in the DOM
    redrawEdges(svg, canvas);

    // Make every node movable + resizable
    canvas.querySelectorAll('.tb-node').forEach(nodeEl => {
        const qId = parseInt(nodeEl.dataset.questionId, 10);
        makeNodeFloating(nodeEl, qId, canvas, svg);
        makeNodeResizable(nodeEl, qId, canvas, svg);
    });

    // Edge labels are draggable handles — moving them moves the target child node
    makeEdgeLabelsDraggable(svg, canvas);

    // Canvas-level drop: drop a question card on empty space to place it there
    canvas.addEventListener('dragover', e => {
        if (dragPayload?.type !== 'question') return;
        // Skip if hovering over an existing node (those have their own handler)
        if (e.target.closest('.tb-node')) return;
        e.preventDefault();
        e.dataTransfer.dropEffect = 'move';
    });
    canvas.addEventListener('drop', e => {
        if (dragPayload?.type !== 'question') return;
        if (e.target.closest('.tb-node')) return;
        e.preventDefault();
        const payload = dragPayload;
        dragPayload = null;
        const q = getQ(payload.questionId);
        if (!q) return;
        const rect = canvas.getBoundingClientRect();
        const x = Math.max(0, e.clientX - rect.left - NODE_W / 2);
        const y = Math.max(0, e.clientY - rect.top - 20);
        q._x = x;
        q._y = y;
        saveUserPosition(q.id, x, y);
        renderAll();
    });

    attachNodeListeners(canvas);
}

// ── Node event listeners ───────────────────────────────────────
function attachNodeListeners(canvas) {
    // Option chip toggle (multi-choice)
    canvas.querySelectorAll('.tb-mopt-chip').forEach(chip => {
        chip.addEventListener('click', () => {
            const qId = parseInt(chip.dataset.qId, 10);
            const optId = parseInt(chip.dataset.optId, 10);
            if (!multiSelections[qId]) multiSelections[qId] = new Set();
            const sel = multiSelections[qId];
            sel.has(optId) ? sel.delete(optId) : sel.add(optId);
            renderAll(); // re-render to update handle visibility
        });
    });

    // Drag handle for multi-choice branch creation
    canvas.querySelectorAll('.tb-branch-handle[draggable]').forEach(handle => {
        handle.addEventListener('dragstart', e => {
            const qId = parseInt(handle.dataset.qId, 10);
            const sel = multiSelections[qId] || new Set();
            dragPayload = { type: 'branch-handle', questionId: qId, optionIds: [...sel] };
            canvas.classList.add('tb-canvas--dragging');
            e.dataTransfer.effectAllowed = 'link';
            e.dataTransfer.setData('text/plain', 'branch');
        });
        handle.addEventListener('dragend', () => canvas.classList.remove('tb-canvas--dragging'));
    });

    // Single-choice option drag handle
    canvas.querySelectorAll('.tb-opt-handle[draggable]').forEach(handle => {
        handle.addEventListener('dragstart', e => {
            dragPayload = {
                type: 'option',
                optionId: parseInt(handle.dataset.optId, 10),
                questionId: parseInt(handle.dataset.qId, 10),
            };
            canvas.classList.add('tb-canvas--dragging');
            e.dataTransfer.effectAllowed = 'link';
            e.dataTransfer.setData('text/plain', 'option');
        });
        handle.addEventListener('dragend', () => canvas.classList.remove('tb-canvas--dragging'));
    });

    // Disconnect single-choice option (deletes its single-option branch)
    canvas.querySelectorAll('.tb-disconnect-btn').forEach(btn => {
        btn.addEventListener('click', async () => {
            const branchId = parseInt(btn.dataset.branchId, 10);
            const qId = parseInt(btn.dataset.qId, 10);
            const res = await api('delete_branch', { branch_id: branchId });
            if (res.ok) { mutDeleteBranch(qId, branchId); renderAll(); }
        });
    });

    // Delete branch (multi-choice combo)
    canvas.querySelectorAll('.tb-branch-del').forEach(btn => {
        btn.addEventListener('click', async () => {
            const branchId = parseInt(btn.dataset.branchId, 10);
            const qId = parseInt(btn.dataset.qId, 10);
            const res = await api('delete_branch', { branch_id: branchId });
            if (res.ok) { mutDeleteBranch(qId, branchId); renderAll(); }
        });
    });

    // Priority input — debounced save on change
    canvas.querySelectorAll('.tb-priority-input').forEach(input => {
        input.addEventListener('change', async () => {
            const branchId = parseInt(input.dataset.branchId, 10);
            const qId = parseInt(input.dataset.qId, 10);
            const priority = parseInt(input.value, 10) || 0;
            const res = await api('update_branch_priority', { branch_id: branchId, priority });
            if (res.ok) mutUpdateBranchPriority(qId, branchId, res.priority);
        });
        // Prevent the input from triggering node-drag/pointer events
        input.addEventListener('pointerdown', e => e.stopPropagation());
        input.addEventListener('mousedown', e => e.stopPropagation());
    });

    // Node drop targets (accept option handles, branch handles, and question cards)
    canvas.querySelectorAll('.tb-node').forEach(node => {
        node.addEventListener('dragover', e => {
            if (!dragPayload) return;
            const targetQId = parseInt(node.dataset.questionId, 10);
            const sourceQId = dragPayload.questionId;
            if (dragPayload.type === 'option' || dragPayload.type === 'branch-handle') {
                if (targetQId === sourceQId) return; // can't link option/branch to its own node
            } else if (dragPayload.type === 'question') {
                if (targetQId === dragPayload.questionId) return; // can't drop question on itself
            }
            e.preventDefault();
            e.dataTransfer.dropEffect = 'link';
            node.classList.add('tb-node--drop-target');
        });
        node.addEventListener('dragleave', e => {
            // Only remove highlight if leaving the node entirely (not entering a child)
            if (!node.contains(e.relatedTarget)) {
                node.classList.remove('tb-node--drop-target');
            }
        });
        node.addEventListener('drop', async e => {
            e.preventDefault();
            e.stopPropagation();
            node.classList.remove('tb-node--drop-target');
            if (!dragPayload) return;

            // Capture all values upfront — dragPayload may be cleared by dragend during await
            const payload = dragPayload;
            dragPayload = null;
            const targetQId = parseInt(node.dataset.questionId, 10);

            if (payload.type === 'option') {
                if (payload.questionId === targetQId) return;
                const res = await api('create_branch', {
                    question_id: payload.questionId,
                    option_ids: [payload.optionId],
                    next_question_id: targetQId,
                });
                if (res.ok) { mutCreateBranch(payload.questionId, res.branch); renderAll(); }

            } else if (payload.type === 'branch-handle') {
                if (payload.questionId === targetQId || !payload.optionIds.length) return;
                const res = await api('create_branch', {
                    question_id: payload.questionId,
                    option_ids: payload.optionIds,
                    next_question_id: targetQId,
                });
                if (res.ok) {
                    multiSelections[payload.questionId] = new Set();
                    mutCreateBranch(payload.questionId, res.branch);
                    renderAll();
                }

            } else if (payload.type === 'question') {
                if (payload.questionId === targetQId) return;
                // Auto-connect: pick the first unconnected option of the target (parent) node
                const targetQ = getQ(targetQId);
                if (!targetQ) return;
                if (targetQ.question_type === 'single_choice') {
                    const freeOpt = targetQ.options.find(o => !getSingleBranch(targetQ, o.id));
                    if (!freeOpt) {
                        alert('All options of "' + targetQ.text.slice(0, 40) + '" are already linked. Add a new option first.');
                        return;
                    }
                    const res = await api('create_branch', {
                        question_id: targetQId,
                        option_ids: [freeOpt.id],
                        next_question_id: payload.questionId,
                    });
                    if (res.ok) { mutCreateBranch(targetQId, res.branch); renderAll(); }
                } else {
                    // Multi-choice: need to know which option combo — fall back to selecting options first
                    const sel = multiSelections[targetQId] || new Set();
                    if (!sel.size) {
                        alert('Tick one or more option chips on this multi-choice question first, then drag the question.');
                        return;
                    }
                    const res = await api('create_branch', {
                        question_id: targetQId,
                        option_ids: [...sel],
                        next_question_id: payload.questionId,
                    });
                    if (res.ok) {
                        multiSelections[targetQId] = new Set();
                        mutCreateBranch(targetQId, res.branch);
                        renderAll();
                    }
                }
            }
        });
    });
}

// ── Left panel ─────────────────────────────────────────────────
function renderLeftPanel() {
    const panel = document.getElementById('leftPanel');
    const inTree = getInTreeIds();
    panel.innerHTML = QUESTIONS.map(q => {
        const isMulti = q.question_type === 'multiple_choice';
        const chips = q.options.map(o =>
            `<span class="tb-opt-chip tb-opt-chip--${isMulti?'multi':'single'}">${esc(o.text)}</span>`
        ).join('');
        const status = inTree.has(q.id)
            ? `<span class="tb-status tb-status--in" title="In tree">●</span>`
            : `<span class="tb-status tb-status--out" title="Not connected">○</span>`;
        return `
            <div class="tb-q-card tb-q-card--${isMulti?'multi':'single'}"
                 draggable="true" data-question-id="${q.id}">
                <div class="tb-q-card__header">
                    <span class="tb-badge tb-badge--${isMulti?'multi':'single'}">${isMulti?'M':'S'}</span>
                    <span class="tb-q-card__text">${esc(q.text)}</span>
                    ${status}
                </div>
                <div class="tb-q-card__options">
                    ${chips || '<span class="tb-no-options">no options yet</span>'}
                    <button class="tb-btn-add-opt" data-question-id="${q.id}">+ option</button>
                </div>
            </div>`;
    }).join('');

    panel.querySelectorAll('.tb-q-card').forEach(card => {
        card.addEventListener('dragstart', e => {
            dragPayload = { type: 'question', questionId: parseInt(card.dataset.questionId, 10) };
            card.classList.add('tb-dragging');
            document.querySelectorAll('.tb-canvas').forEach(c => c.classList.add('tb-canvas--dragging'));
            e.dataTransfer.effectAllowed = 'link';
            e.dataTransfer.setData('text/plain', 'question');
        });
        card.addEventListener('dragend', () => {
            card.classList.remove('tb-dragging');
            document.querySelectorAll('.tb-canvas').forEach(c => c.classList.remove('tb-canvas--dragging'));
        });
    });
    panel.querySelectorAll('.tb-btn-add-opt').forEach(btn => {
        btn.addEventListener('click', e => {
            e.stopPropagation();
            showAddOptionModal(parseInt(btn.dataset.questionId, 10));
        });
    });
}

function renderAll() { renderLeftPanel(); renderTreePanel(); }

// ── Modal system ───────────────────────────────────────────────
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
    openModal('Add Question',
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
            if (res.ok) { QUESTIONS.push(res.question); closeModal(); renderAll(); }
        });
    document.querySelectorAll('.tb-type-btn').forEach(b => {
        b.addEventListener('click', () => {
            document.querySelectorAll('.tb-type-btn').forEach(x => x.classList.remove('tb-type-btn--active'));
            b.classList.add('tb-type-btn--active');
        });
    });
}

function showAddOptionModal(qId) {
    const q = getQ(qId);
    if (!q) return;
    const title = `Add option — "${q.text.slice(0,40)}${q.text.length>40?'…':''}"`;
    openModal(title,
        `<div class="tb-modal-field"><label>Option text</label>
         <input id="mOptText" class="tb-input" placeholder="e.g. Yes"></div>`,
        async () => {
            const text = document.getElementById('mOptText').value.trim();
            if (!text) return document.getElementById('mOptText').focus();
            const res = await api('add_option', { question_id: qId, text });
            if (res.ok) { const q2 = getQ(qId); if (q2) q2.options.push(res.option); closeModal(); renderAll(); }
        });
}

// ── Init ───────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    renderAll();
    document.getElementById('btnAddQuestion').addEventListener('click', showAddQuestionModal);
    const resetBtn = document.getElementById('btnResetLayout');
    if (resetBtn) {
        resetBtn.addEventListener('click', () => {
            if (confirm('Reset all node positions and sizes to defaults?')) {
                clearUserPositions();
                clearUserSizes();
                renderAll();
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
    // Clear drag payload if drop lands outside
    document.addEventListener('dragend', () => { dragPayload = null; });
});
