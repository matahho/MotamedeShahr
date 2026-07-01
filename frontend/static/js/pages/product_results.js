/* product_results.js — inline-editable answers + product actions */

function getCSRFToken() {
    const match = document.cookie.split(';')
        .map(c => c.trim())
        .find(c => c.startsWith('csrftoken='));
    return match ? decodeURIComponent(match.split('=')[1]) : '';
}

/* ── Product card actions (re-bindable after a grid swap) ─────────────── */
function initProductCardActions(root) {
    root.querySelectorAll('.btn-add-cart').forEach(btn => {
        btn.addEventListener('click', () => {
            if (btn.classList.contains('btn-add-cart--added')) return;
            const original = btn.textContent;
            btn.textContent = 'Added ✓';
            btn.classList.add('btn-add-cart--added');
            setTimeout(() => {
                btn.textContent = original;
                btn.classList.remove('btn-add-cart--added');
            }, 2200);
        });
    });

    root.querySelectorAll('.btn-buy-now').forEach(btn => {
        btn.addEventListener('click', () => {
            const url = btn.dataset.url;
            if (url) window.location.href = url;
        });
    });
}

/* ── Editable answers ────────────────────────────────────────────────── */
const PENDING_HTML = `
<div class="results-pending">
    <div class="results-pending__icon">📝</div>
    <h2>Answer the highlighted question to update your results</h2>
    <p>You changed an earlier answer. Pick an option for the highlighted question
       in the sidebar to see your updated recommendations.</p>
</div>`;

function renumberBlocks() {
    const blocks = document.querySelectorAll('#sidebarAnswers .sidebar-answer--editable');
    blocks.forEach((block, i) => {
        const num = block.querySelector('.sidebar-q-num');
        if (num) num.textContent = i + 1;
    });
}

function removeBlocks(nodeIds) {
    nodeIds.forEach(id => {
        const block = document.querySelector(
            `#sidebarAnswers .sidebar-answer--editable[data-node-id="${id}"]`
        );
        if (!block) return;
        block.classList.add('sidebar-answer--removing');
        const drop = () => block.remove();
        block.addEventListener('transitionend', drop, { once: true });
        // Fallback in case transitionend doesn't fire.
        setTimeout(drop, 500);
    });
}

function showPendingResults() {
    const wrap = document.getElementById('resultsGridWrap');
    if (wrap && !wrap.querySelector('.results-pending')) {
        wrap.innerHTML = PENDING_HTML;
    }
}

function showProducts(html) {
    const wrap = document.getElementById('resultsGridWrap');
    if (!wrap) return;
    wrap.classList.add('results-grid--updating');
    setTimeout(() => {
        wrap.innerHTML = html;
        initProductCardActions(wrap);
        wrap.classList.remove('results-grid--updating');
    }, 180);

    const searchInput = document.querySelector('.results-search-input');
    if (searchInput) searchInput.value = '';
}

async function submitEdit(block) {
    const nodeId = parseInt(block.dataset.nodeId, 10);
    const optionIds = Array.from(block.querySelectorAll('.option-input:checked'))
        .map(i => parseInt(i.value, 10));
    if (!optionIds.length) return;

    block.classList.add('sidebar-answer--loading');

    try {
        const response = await fetch(RESULTS_DATA.editUrl, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCSRFToken(),
            },
            body: JSON.stringify({ node_id: nodeId, option_ids: optionIds }),
        });
        const data = await response.json();

        if (data.status !== 'ok') {
            alert(data.error || 'Something went wrong. Please try again.');
            return;
        }
        if (data.is_noop) return;

        removeBlocks(data.removed_node_ids || []);

        if (data.complete) {
            showProducts(data.products_html);
        } else {
            if (data.next_question_html) {
                block.insertAdjacentHTML('afterend', data.next_question_html);
                const next = block.nextElementSibling;
                if (next) {
                    next.classList.add('sidebar-answer--entering');
                    // force reflow, then release to trigger the enter transition
                    void next.offsetWidth;
                    next.classList.remove('sidebar-answer--entering');
                    next.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
                }
            }
            showPendingResults();
        }
        renumberBlocks();
    } catch (err) {
        console.error(err);
        alert('Network error. Please check your connection and try again.');
    } finally {
        block.classList.remove('sidebar-answer--loading');
    }
}

function initEditableAnswers() {
    const container = document.getElementById('sidebarAnswers');
    if (!container) return;

    // Keep the selected highlight in sync, and auto-submit single-choice.
    container.addEventListener('change', e => {
        const input = e.target.closest('.option-input');
        if (!input) return;
        const block = input.closest('.sidebar-answer--editable');
        if (!block) return;

        if (input.type === 'radio') {
            block.querySelectorAll('.option-card').forEach(
                c => c.classList.remove('option-card--selected')
            );
        }
        const card = input.closest('.option-card');
        if (card) card.classList.toggle('option-card--selected', input.checked);

        if (block.dataset.questionType === 'single_choice') {
            clearTimeout(block._editTimer);
            block._editTimer = setTimeout(() => submitEdit(block), 300);
        }
    });

    // Multi-choice: submit on button click.
    container.addEventListener('click', e => {
        const btn = e.target.closest('.btn-edit-submit');
        if (!btn) return;
        const block = btn.closest('.sidebar-answer--editable');
        if (block) submitEdit(block);
    });
}

document.addEventListener('DOMContentLoaded', () => {
    const grid = document.getElementById('resultsGridWrap');
    if (grid) initProductCardActions(grid);
    initEditableAnswers();
});
