/* product_detail.js */

// ── Slideshow ─────────────────────────────────────────────────
(function () {
    let currentIndex = 0;
    let slides = [];
    let autoTimer = null;

    function initSlideshow() {
        const dataEl = document.getElementById('slideshowData');
        if (!dataEl) return;

        slides = Array.from(dataEl.querySelectorAll('[data-src]')).map(s => ({
            src: s.dataset.src,
            alt: s.dataset.alt || ''
        }));
        if (slides.length <= 1) return;

        document.getElementById('slideshowPrev')
            ?.addEventListener('click', () => move(-1));
        document.getElementById('slideshowNext')
            ?.addEventListener('click', () => move(1));

        document.querySelectorAll('.slideshow-dot').forEach(dot => {
            dot.addEventListener('click', () => goTo(+dot.dataset.index));
        });

        startAuto();
    }

    function move(dir) {
        goTo((currentIndex + dir + slides.length) % slides.length);
    }

    function goTo(index) {
        currentIndex = index;
        const mainImg = document.getElementById('mainProductImage');
        if (!mainImg) return;

        mainImg.classList.add('switching');
        setTimeout(() => {
            mainImg.src = slides[index].src;
            mainImg.alt = slides[index].alt;
            mainImg.onload = () => mainImg.classList.remove('switching');
            setTimeout(() => mainImg.classList.remove('switching'), 400);
        }, 150);

        document.querySelectorAll('.slideshow-dot').forEach((dot, i) => {
            dot.classList.toggle('slideshow-dot--active', i === index);
        });

        resetAuto();
    }

    function startAuto() {
        autoTimer = setInterval(() => move(1), 4000);
    }

    function resetAuto() {
        clearInterval(autoTimer);
        startAuto();
    }

    document.addEventListener('DOMContentLoaded', initSlideshow);
})();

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

    document.querySelectorAll('.similar-card .btn-buy-now').forEach(btn => {
        btn.addEventListener('click', () => {
            const url = btn.dataset.url;
            if (url) window.location.href = url;
        });
    });
});
