/* product_detail.js */

// ── CSRF helper ───────────────────────────────────────────────
function getCsrfToken() {
    return document.cookie.split(';')
        .map(c => c.trim())
        .find(c => c.startsWith('csrftoken='))
        ?.split('=')[1] ?? '';
}

// ── Review edit / delete ──────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('.review-edit-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const form = document.getElementById(btn.dataset.target);
            if (!form) return;
            const opening = !form.classList.contains('is-open');
            form.classList.toggle('is-open', opening);
            btn.textContent = opening ? 'Cancel' : 'Edit';
        });
    });

    document.querySelectorAll('.review-cancel-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const form = document.getElementById(btn.dataset.target);
            if (!form) return;
            form.classList.remove('is-open');
            const editBtn = form.closest('.review-card').querySelector('.review-edit-btn');
            if (editBtn) editBtn.textContent = 'Edit';
        });
    });

    // PATCH — save edited review
    document.querySelectorAll('.review-edit-form').forEach(form => {
        form.addEventListener('submit', async (e) => {
            e.preventDefault();
            const url = form.dataset.reviewUrl;
            const ratingInput = form.querySelector('input[name="rating"]:checked');
            if (!ratingInput) return;

            const res = await fetch(url, {
                method: 'PATCH',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCsrfToken(),
                },
                body: JSON.stringify({
                    rating: parseInt(ratingInput.value, 10),
                    description: form.querySelector('textarea[name="description"]').value,
                }),
            });

            if (res.ok) {
                window.location.href = window.location.pathname + '#reviews';
                window.location.reload();
            }
        });
    });

    // DELETE — remove review
    document.querySelectorAll('.review-delete-btn').forEach(btn => {
        btn.addEventListener('click', async () => {
            if (!confirm('Delete your review?')) return;
            const url = btn.dataset.reviewUrl;

            const res = await fetch(url, {
                method: 'DELETE',
                headers: { 'X-CSRFToken': getCsrfToken() },
            });

            if (res.ok) {
                window.location.href = window.location.pathname + '#reviews';
                window.location.reload();
            }
        });
    });
});

// ── Price History Chart ───────────────────────────────────────
(function () {
    document.addEventListener('DOMContentLoaded', () => {
        const canvas = document.getElementById('priceChart');
        const emptyMsg = document.getElementById('priceHistoryEmpty');
        if (!canvas || typeof PRICE_DATA === 'undefined') return;

        const deals = (typeof DEAL_DATA !== 'undefined') ? DEAL_DATA : [];

        if (!PRICE_DATA.length && !deals.length) {
            canvas.style.display = 'none';
            if (emptyMsg) emptyMsg.style.display = 'block';
            return;
        }

        const allDates = [...new Set([
            ...PRICE_DATA.map(d => d.date),
            ...deals.map(d => d.date),
        ])].sort();

        const chart = new Chart(canvas, {
            type: 'line',
            data: {
                labels: allDates,
                datasets: [
                    {
                        label: 'Price ($)',
                        data: allDates.map(date => {
                            const e = PRICE_DATA.find(d => d.date === date);
                            return e ? e.price : null;
                        }),
                        spanGaps: true,
                        borderColor: '#1a3bc1',
                        backgroundColor: 'rgba(26,59,193,0.08)',
                        borderWidth: 2.5,
                        pointBackgroundColor: '#1a3bc1',
                        pointRadius: 4,
                        pointHoverRadius: 6,
                        tension: 0.35,
                        fill: true,
                    },
                    ...(FIRE_PRICE_BUY !== null ? [{
                        label: 'Buy below',
                        data: allDates.map(() => FIRE_PRICE_BUY),
                        borderColor: '#16a34a',
                        borderWidth: 1.5,
                        borderDash: [6, 4],
                        pointRadius: 0,
                        pointHoverRadius: 0,
                        fill: false,
                        tension: 0,
                    }] : []),
                    ...(FIRE_PRICE_AVOID !== null ? [{
                        label: 'Avoid above',
                        data: allDates.map(() => FIRE_PRICE_AVOID),
                        borderColor: '#dc2626',
                        borderWidth: 1.5,
                        borderDash: [6, 4],
                        pointRadius: 0,
                        pointHoverRadius: 0,
                        fill: false,
                        tension: 0,
                    }] : []),
                    {
                        label: 'Special Deal',
                        data: allDates.map(date => {
                            const e = deals.find(d => d.date === date);
                            return e ? e.price : null;
                        }),
                        showLine: true,
                        borderColor: '#16a34a',
                        borderWidth: 2,
                        borderDash: [5, 4],
                        tension: 0.35,
                        spanGaps: true,
                        pointRadius: 8,
                        pointHoverRadius: 11,
                        pointBackgroundColor: '#86efac',
                        pointBorderColor: '#16a34a',
                        pointBorderWidth: 2,
                        fill: false,
                    },
                ],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                onHover: (e, elements) => {
                    const isDeal = elements.length && chart.data.datasets[elements[0].datasetIndex]?.label === 'Special Deal';
                    canvas.style.cursor = isDeal ? 'pointer' : 'default';
                },
                plugins: {
                    legend: {
                        display: true,
                        labels: {
                            filter: item => item.text === 'Buy below' || item.text === 'Avoid above',
                            font: { size: 11 },
                            color: '#6b7280',
                            boxWidth: 20,
                            boxHeight: 2,
                            padding: 12,
                        },
                    },
                    tooltip: {
                        callbacks: {
                            title: (items) => {
                                const item = items[0];
                                const dsLabel = chart.data.datasets[item.datasetIndex]?.label;
                                if (dsLabel === 'Special Deal') {
                                    const date = allDates[item.dataIndex];
                                    const deal = deals.find(d => d.date === date);
                                    return deal ? deal.name : date;
                                }
                                return item.label;
                            },
                            label: (ctx) => {
                                const dsLabel = chart.data.datasets[ctx.datasetIndex]?.label;
                                const prefix = dsLabel === 'Special Deal' ? 'Deal price'
                                    : dsLabel === 'Buy below' ? 'Buy below'
                                    : dsLabel === 'Avoid above' ? 'Avoid above'
                                    : 'Price';
                                return `${prefix}: $${ctx.parsed.y.toFixed(2)}`;
                            },
                        },
                    },
                },
                scales: {
                    x: {
                        grid: { display: false },
                        ticks: { font: { size: 11 }, color: '#9ca3af' },
                    },
                    y: {
                        grid: { color: '#f3f4f6' },
                        ticks: {
                            font: { size: 11 },
                            color: '#9ca3af',
                            callback: v => `$${v}`,
                        },
                    },
                },
            },
        });

        canvas.addEventListener('click', (e) => {
            const pts = chart.getElementsAtEventForMode(e, 'nearest', { intersect: true }, true);
            if (!pts.length) return;
            const { datasetIndex, index } = pts[0];
            if (chart.data.datasets[datasetIndex]?.label === 'Special Deal') {
                const date = allDates[index];
                const deal = deals.find(d => d.date === date);
                if (deal?.url) window.open(deal.url, '_blank', 'noopener');
            }
        });
    });
})();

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

// ── Review reactions (like / dislike) ────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('.review-reactions').forEach(container => {
        const url = container.dataset.reactUrl;
        if (!url) return;

        container.querySelectorAll('.reaction-btn[data-reaction]').forEach(btn => {
            btn.addEventListener('click', async () => {
                const reaction = btn.dataset.reaction;
                const res = await fetch(url, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': getCsrfToken(),
                    },
                    body: JSON.stringify({ reaction }),
                });
                if (!res.ok) return;

                const data = await res.json();
                const likeBtn = container.querySelector('.reaction-btn--like');
                const dislikeBtn = container.querySelector('.reaction-btn--dislike');

                likeBtn.querySelector('.reaction-count').textContent = data.likes;
                dislikeBtn.querySelector('.reaction-count').textContent = data.dislikes;

                const userReaction = data.user_reaction;

                [likeBtn, dislikeBtn].forEach(b => {
                    b.classList.remove('reaction-btn--active');
                    const svg = b.querySelector('svg');
                    if (svg) svg.setAttribute('fill', 'none');
                });

                if (userReaction === 'like') {
                    likeBtn.classList.add('reaction-btn--active');
                    const svg = likeBtn.querySelector('svg');
                    if (svg) svg.setAttribute('fill', 'currentColor');
                } else if (userReaction === 'dislike') {
                    dislikeBtn.classList.add('reaction-btn--active');
                    const svg = dislikeBtn.querySelector('svg');
                    if (svg) svg.setAttribute('fill', 'currentColor');
                }
            });
        });
    });
});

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

// ── Reviews modal (trigger sits inside the Customers Say card) ─────────────
document.addEventListener('DOMContentLoaded', () => {
    const reviewsSection = document.getElementById('reviews');
    const reviewsToggle = document.querySelector('.insight-reviews-toggle');
    if (!reviewsSection || !reviewsToggle) return;

    const closeBtn = reviewsSection.querySelector('.detail-reviews__close');

    function setExpanded(expanded) {
        reviewsSection.classList.toggle('is-collapsed', !expanded);
        reviewsToggle.setAttribute('aria-expanded', expanded ? 'true' : 'false');
        document.body.classList.toggle('reviews-modal-open', expanded);
    }

    reviewsToggle.addEventListener('click', () => {
        setExpanded(reviewsSection.classList.contains('is-collapsed'));
    });

    if (closeBtn) closeBtn.addEventListener('click', () => setExpanded(false));

    // Backdrop click (clicks outside .detail-reviews__content) closes the modal.
    reviewsSection.addEventListener('click', (e) => {
        if (e.target === reviewsSection) setExpanded(false);
    });

    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && !reviewsSection.classList.contains('is-collapsed')) {
            setExpanded(false);
        }
    });

    if (window.location.hash === '#reviews') setExpanded(true);
});
