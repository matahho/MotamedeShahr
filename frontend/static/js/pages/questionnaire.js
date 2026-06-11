/* questionnaire.js — tree-driven single-question flow */

function getCSRFToken() {
    const match = document.cookie.split(';')
        .map(c => c.trim())
        .find(c => c.startsWith('csrftoken='));
    return match ? decodeURIComponent(match.split('=')[1]) : '';
}

function showLoading() {
    const el = document.getElementById('loadingOverlay');
    if (el) el.style.display = 'flex';
}

function getSelectedOptionIds() {
    return Array.from(document.querySelectorAll('.option-input:checked'))
        .map(i => parseInt(i.value, 10));
}

function hasAnswer() {
    return getSelectedOptionIds().length > 0;
}

function markUnanswered() {
    document.querySelectorAll('.option-card').forEach(card => {
        card.classList.add('option-card--error');
        setTimeout(() => card.classList.remove('option-card--error'), 800);
    });
}

async function submitAnswer() {
    const optionIds = getSelectedOptionIds();
    if (!optionIds.length) {
        markUnanswered();
        return;
    }

    showLoading();

    try {
        const response = await fetch(QUESTIONNAIRE_DATA.submitUrl, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCSRFToken(),
            },
            body: JSON.stringify({
                question_id: QUESTIONNAIRE_DATA.questionId,
                option_ids: optionIds,
            }),
        });

        const data = await response.json();
        if (data.status === 'ok') {
            window.location.href = data.redirect_url;
        } else {
            alert(data.error || 'Something went wrong. Please try again.');
            document.getElementById('loadingOverlay').style.display = 'none';
        }
    } catch (err) {
        console.error(err);
        alert('Network error. Please check your connection and try again.');
        document.getElementById('loadingOverlay').style.display = 'none';
    }
}

// Keep selected state visually in sync
function initOptionHighlight() {
    document.querySelectorAll('.option-card').forEach(card => {
        const input = card.querySelector('.option-input');
        if (!input) return;
        input.addEventListener('change', () => {
            if (input.type === 'radio') {
                document.querySelectorAll('.option-card').forEach(c => c.classList.remove('option-card--selected'));
            }
            card.classList.toggle('option-card--selected', input.checked);
        });
    });
}

// Auto-advance for single-choice questions
function initAutoAdvance() {
    if (QUESTIONNAIRE_DATA.questionType !== 'single_choice') return;
    document.querySelectorAll('.option-input').forEach(input => {
        input.addEventListener('change', () => {
            setTimeout(submitAnswer, 350);
        });
    });
}

document.addEventListener('DOMContentLoaded', () => {
    initOptionHighlight();
    initAutoAdvance();

    const nextBtn = document.getElementById('nextBtn');
    if (nextBtn) {
        nextBtn.addEventListener('click', submitAnswer);
    }
});
