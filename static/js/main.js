/**
 * Main JavaScript for AI Travel Planner
 * Handles form interactions, animations, and utilities
 */

// Add smooth scroll behavior for anchors
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function (e) {
        e.preventDefault();
        const target = document.querySelector(this.getAttribute('href'));
        if (target) {
            target.scrollIntoView({ behavior: 'smooth' });
        }
    });
});

// Add animation to cards on scroll
const observerOptions = {
    threshold: 0.1,
    rootMargin: '0px 0px -50px 0px'
};

const observer = new IntersectionObserver(function(entries) {
    entries.forEach(entry => {
        if (entry.isIntersecting) {
            entry.target.style.animation = 'slideInUp 0.4s ease-out';
            observer.unobserve(entry.target);
        }
    });
}, observerOptions);

// Observe all cards
document.querySelectorAll('.form-card, .results-card, .trip-item').forEach(el => {
    observer.observe(el);
});

// Prevent form submission if user_input is empty
const form = document.getElementById('trip-form');
if (form) {
    form.addEventListener('invalid', (e) => {
        const userInput = document.getElementById('user_input');
        if (!userInput.value.trim()) {
            userInput.focus();
        }
    }, true);
}

// Add keyboard shortcuts
document.addEventListener('keydown', (e) => {
    // Ctrl/Cmd + Enter to submit form
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
        const form = document.getElementById('trip-form');
        if (form) {
            form.dispatchEvent(new Event('submit'));
        }
    }
});

// Clear form validation state after successful submission
function clearFormValidation() {
    const form = document.getElementById('trip-form');
    if (form && form.noValidate === false) {
        form.classList.remove('was-validated');
    }
}

// Utility function to format dates
function formatDate(dateString) {
    if (!dateString) return 'Not specified';
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', { 
        year: 'numeric', 
        month: 'long', 
        day: 'numeric' 
    });
}

// Show toast notification
function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.textContent = message;
    toast.style.cssText = `
        position: fixed;
        bottom: 2rem;
        right: 2rem;
        padding: 1rem 1.5rem;
        background: ${type === 'error' ? '#ef4444' : '#10b981'};
        color: white;
        border-radius: 0.5rem;
        box-shadow: 0 10px 15px rgba(0, 0, 0, 0.2);
        z-index: 1000;
        animation: slideInUp 0.3s ease-out;
    `;
    document.body.appendChild(toast);
    setTimeout(() => {
        toast.style.animation = 'slideOutDown 0.3s ease-out';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

// Track form changes for unsaved changes warning
let formDirty = false;
const form = document.getElementById('trip-form');
if (form) {
    form.addEventListener('change', () => {
        formDirty = true;
    });

    form.addEventListener('submit', () => {
        formDirty = false;
    });

    window.addEventListener('beforeunload', (e) => {
        if (formDirty) {
            e.preventDefault();
            e.returnValue = '';
        }
    });
}

// Add console welcome message
console.log('%c🌍 AI Travel Planner', 'font-size: 20px; font-weight: bold; color: #2563eb;');
console.log('%cVersion 2.0 - Flask Edition', 'color: #6b7280;');
console.log('%cHave fun planning your next adventure! 🚀', 'color: #f59e0b; font-style: italic;');
