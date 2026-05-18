/* product_detail.js */

// ── Gallery image switcher ────────────────────────────────────
function switchImage(index, btn) {
    const mainImg = document.getElementById('mainProductImage');
    if (!mainImg) return;

    // Update active thumb
    document.querySelectorAll('.thumb-btn').forEach(b => b.classList.remove('thumb-btn--active'));
    btn.classList.add('thumb-btn--active');

    // Animate swap
    mainImg.classList.add('switching');
    setTimeout(() => {
        mainImg.src = btn.dataset.src;
        mainImg.onload = () => mainImg.classList.remove('switching');
        // Fallback: remove class even if onload doesn't fire
        setTimeout(() => mainImg.classList.remove('switching'), 400);
    }, 150);
}

// ── Add to cart feedback ──────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    const addBtn = document.querySelector('.cta-add-cart');
    if (addBtn) {
        addBtn.addEventListener('click', () => {
            if (addBtn.classList.contains('added')) return;
            const orig = addBtn.textContent;
            addBtn.textContent = 'Added ✓';
            addBtn.classList.add('added');
            setTimeout(() => {
                addBtn.textContent = orig;
                addBtn.classList.remove('added');
            }, 2500);
        });
    }

    // Similar products: add-to-cart
    document.querySelectorAll('.similar-card .btn-add-cart').forEach(btn => {
        btn.addEventListener('click', () => {
            if (btn.classList.contains('btn-add-cart--added')) return;
            const orig = btn.textContent;
            btn.textContent = 'Added ✓';
            btn.classList.add('btn-add-cart--added');
            setTimeout(() => {
                btn.textContent = orig;
                btn.classList.remove('btn-add-cart--added');
            }, 2200);
        });
    });

    // Similar products: buy now → navigate
    document.querySelectorAll('.similar-card .btn-buy-now').forEach(btn => {
        btn.addEventListener('click', () => {
            const url = btn.dataset.url;
            if (url) window.location.href = url;
        });
    });
});
