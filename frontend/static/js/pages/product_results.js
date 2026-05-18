/* product_results.js */

document.addEventListener('DOMContentLoaded', () => {
    // Add to cart: visual feedback only for now
    document.querySelectorAll('.btn-add-cart').forEach(btn => {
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

    // Buy now → navigate to product detail
    document.querySelectorAll('.btn-buy-now').forEach(btn => {
        btn.addEventListener('click', () => {
            const url = btn.dataset.url;
            if (url) window.location.href = url;
        });
    });
});
