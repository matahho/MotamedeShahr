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
            // Save to search history (client-side for now)
            addToHistory(query);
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

// Add search term to history (simple client-side storage)
function addToHistory(term) {
    let history = JSON.parse(localStorage.getItem('searchHistory') || '[]');
    if (!history.includes(term)) {
        history.unshift(term);
        if (history.length > 5) history.pop();
        localStorage.setItem('searchHistory', JSON.stringify(history));
        renderHistory();
    }
}

function renderHistory() {
    const historyContainer = document.getElementById('searchHistoryList');
    if (!historyContainer) return;
    const history = JSON.parse(localStorage.getItem('searchHistory') || '[]');
    if (history.length === 0) {
        historyContainer.innerHTML = '<div class="history-item" data-search="">No recent searches</div>';
        return;
    }
    historyContainer.innerHTML = history.map(term =>
        `<div class="history-item" data-search="${term}">${term}</div>`
    ).join('');
    attachHistoryClickEvents();
}

function attachHistoryClickEvents() {
    document.querySelectorAll('.history-item').forEach(item => {
        item.addEventListener('click', (e) => {
            const searchTerm = item.dataset.search;
            if (searchTerm) {
                document.getElementById('searchInput').value = searchTerm;
                performSearch(searchTerm);
            }
        });
    });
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

    // Load search history from localStorage
    renderHistory();

    // Category cards
    initCategoryCards();
});