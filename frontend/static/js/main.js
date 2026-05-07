// frontend/static/js/main.js

// Global utilities
document.addEventListener('DOMContentLoaded', () => {
    console.log('DailyNay - Ready to help you find what you need!');

    // Add active class to current navigation link
    const currentPath = window.location.pathname;
    const navLinks = document.querySelectorAll('.nav a');

    navLinks.forEach(link => {
        const linkPath = link.getAttribute('href');
        if (currentPath === linkPath) {
            link.classList.add('active');
        }
    });
});