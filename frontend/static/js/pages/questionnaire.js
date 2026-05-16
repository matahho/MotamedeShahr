/* questionnaire.js — step-by-step questionnaire flow */

let currentIndex = 0;

const slides = Array.from(document.querySelectorAll('.question-slide'));
const stepCircles = Array.from(document.querySelectorAll('.step'));
const stepLines = Array.from(document.querySelectorAll('.step-line'));
const prevBtn = document.getElementById('prevBtn');
const nextBtn = document.getElementById('nextBtn');
const total = QUESTIONNAIRE_DATA.totalQuestions;

// ── helpers ──────────────────────────────────────────────────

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

// ── rendering ────────────────────────────────────────────────

function renderQuestion(index) {
    slides.forEach((slide, i) => {
        slide.classList.toggle('question-slide--hidden', i !== index);
    });

    stepCircles.forEach((circle, i) => {
        circle.classList.remove('step--active', 'step--completed');
        if (i < index)      circle.classList.add('step--completed');
        else if (i === index) circle.classList.add('step--active');
    });

    stepLines.forEach((line, i) => {
        line.classList.toggle('step-line--completed', i < index);
    });

    // Prev button
    prevBtn.style.visibility = index === 0 ? 'hidden' : 'visible';

    // Next / Submit button
    const isLast = index === total - 1;
    nextBtn.textContent = isLast ? 'See Results →' : 'Next →';
    nextBtn.classList.toggle('btn-next--submit', isLast);
}

// ── validation ───────────────────────────────────────────────

function currentSlideHasAnswer() {
    const slide = slides[currentIndex];
    const required = slide.dataset.required === 'true';
    if (!required) return true;
    return slide.querySelector('.option-input:checked') !== null;
}

function markUnanswered() {
    const slide = slides[currentIndex];
    slide.querySelectorAll('.option-card').forEach(card => {
        card.classList.add('option-card--error');
        setTimeout(() => card.classList.remove('option-card--error'), 800);
    });
}

// ── navigation ───────────────────────────────────────────────

function nextQuestion() {
    if (!currentSlideHasAnswer()) {
        markUnanswered();
        return;
    }

    if (currentIndex < total - 1) {
        currentIndex++;
        renderQuestion(currentIndex);
    } else {
        submitAnswers();
    }
}

function prevQuestion() {
    if (currentIndex > 0) {
        currentIndex--;
        renderQuestion(currentIndex);
    }
}

// Auto-advance for single choice
function initAutoAdvance() {
    slides.forEach((slide) => {
        if (slide.dataset.questionType !== 'single_choice') return;
        slide.querySelectorAll('.option-input').forEach(input => {
            input.addEventListener('change', () => {
                // Short delay so user sees the selection before advancing
                setTimeout(() => {
                    const idx = parseInt(slide.dataset.index, 10);
                    if (idx === currentIndex && idx < total - 1) {
                        currentIndex++;
                        renderQuestion(currentIndex);
                    } else if (idx === currentIndex && idx === total - 1) {
                        // Last question: highlight submit button
                        nextBtn.classList.add('btn-next--pulse');
                        setTimeout(() => nextBtn.classList.remove('btn-next--pulse'), 600);
                    }
                }, 350);
            });
        });
    });
}

// ── submission ───────────────────────────────────────────────

function collectAnswers() {
    return slides.map(slide => {
        const questionId = parseInt(slide.dataset.questionId, 10);
        const checked = Array.from(slide.querySelectorAll('.option-input:checked'));
        const optionIds = checked.map(i => parseInt(i.value, 10));
        return { question_id: questionId, option_ids: optionIds };
    }).filter(a => a.option_ids.length > 0);
}

async function submitAnswers() {
    showLoading();
    const answers = collectAnswers();

    try {
        const response = await fetch(QUESTIONNAIRE_DATA.submitUrl, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCSRFToken(),
            },
            body: JSON.stringify({ answers }),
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

// ── init ─────────────────────────────────────────────────────

document.addEventListener('DOMContentLoaded', () => {
    renderQuestion(0);
    initAutoAdvance();

    // Restore pre-existing answers from resumed sessions
    const existing = QUESTIONNAIRE_DATA.existingAnswers || {};
    slides.forEach(slide => {
        const qid = parseInt(slide.dataset.questionId, 10);
        const savedOptions = existing[qid] || [];
        savedOptions.forEach(optId => {
            const input = slide.querySelector(`.option-input[value="${optId}"]`);
            if (input) input.checked = true;
        });
    });
});
