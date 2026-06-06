// frontend/static/js/pages/categories.js

function getCSRFToken() {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.startsWith('csrftoken=')) {
                cookieValue = decodeURIComponent(cookie.substring(10));
                break;
            }
        }
    }
    return cookieValue;
}

function showLoading() {
    const overlay = document.getElementById('loadingOverlay');
    if (overlay) overlay.style.display = 'flex';
}

function hideLoading() {
    const overlay = document.getElementById('loadingOverlay');
    if (overlay) overlay.style.display = 'none';
}

// ========== SEARCH FUNCTIONALITY ==========
async function performSearch(query) {
    if (!query.trim()) return;
    showLoading();
    try {
        const response = await fetch('/select-category/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
                'X-CSRFToken': getCSRFToken()
            },
            body: `search_query=${encodeURIComponent(query)}`
        });
        const data = await response.json();
        if (data.status === 'ok') {
            window.location.href = data.redirect_url;
        } else {
            alert(data.error || 'Search failed');
            hideLoading();
        }
    } catch (err) {
        console.error(err);
        alert('Network error');
        hideLoading();
    }
}

// ========== CATEGORY SELECTION ==========
async function selectCategory(categoryUUID) {   // parameter renamed
    showLoading();
    try {
        const response = await fetch('/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
                'X-CSRFToken': getCSRFToken(),
                'X-Requested-With': 'XMLHttpRequest'
            },
            body: `category_uuid=${categoryUUID}`
        });
        const data = await response.json();
        if (data.status === 'ok') {
            window.location.href = data.redirect_url;
        } else {
            alert(data.error || 'Could not load questionnaire');
            hideLoading();
        }
    } catch (error) {
        console.error(error);
        alert('Network error');
        hideLoading();
    }
}

function initCategoryCards() {
    document.querySelectorAll('.category-card').forEach(card => {
        card.addEventListener('click', () => {
            const categoryUUID = card.dataset.categoryUuid;
            if (categoryUUID) selectCategory(categoryUUID);
        });
    });
}

// ========== INITIALIZATION ==========
document.addEventListener('DOMContentLoaded', () => {
    // Search button
    const searchBtn = document.getElementById('searchBtn');
    const searchInput = document.getElementById('searchInput');
    if (searchBtn) {
        searchBtn.addEventListener('click', () => performSearch(searchInput.value));
    }
    if (searchInput) {
        searchInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') performSearch(searchInput.value);
        });
    }

    // Category cards
    initCategoryCards();
});