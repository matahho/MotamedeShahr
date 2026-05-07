
// Get CSRF token from cookies
function getCSRFToken() {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, 'csrftoken'.length + 1) === ('csrftoken=')) {
                cookieValue = decodeURIComponent(cookie.substring('csrftoken'.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

// Show loading overlay
function showLoading() {
    const overlay = document.getElementById('loadingOverlay');
    if (overlay) {
        overlay.style.display = 'flex';
    }
}

// Hide loading overlay
function hideLoading() {
    const overlay = document.getElementById('loadingOverlay');
    if (overlay) {
        overlay.style.display = 'none';
    }
}

// Handle category selection
async function selectCategory(categoryId, categoryName) {
    showLoading();

    try {
        const response = await fetch('/select-category/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
                'X-CSRFToken': getCSRFToken()
            },
            body: `category_id=${categoryId}`
        });

        const data = await response.json();

        if (data.status === 'ok') {
            window.location.href = data.redirect_url;
        } else {
            alert('Error: ' + (data.error || 'Could not load questionnaire'));
            hideLoading();
        }
    } catch (error) {
        console.error('Error selecting category:', error);
        alert('Network error. Please try again.');
        hideLoading();
    }
}

// Initialize category cards
function initCategoryCards() {
    const categoryCards = document.querySelectorAll('.category-card');

    categoryCards.forEach(card => {
        card.addEventListener('click', (e) => {
            const categoryId = card.dataset.categoryId;
            const categoryName = card.dataset.categoryName;

            if (categoryId) {
                selectCategory(categoryId, categoryName);
            }
        });
    });
}

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    initCategoryCards();
});