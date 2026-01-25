
/**
 * Creator Hub - Client-side JavaScript
 */

// Track active tasks
let isProcessing = false;

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    // Setup all drop zones
    document.querySelectorAll('.drop-zone').forEach(zone => {
        const input = zone.querySelector('input[type="file"]') ||
                     document.getElementById(zone.dataset.fileInput);
        if (input) {
            setupDropZone(zone, input);
        }
    });

    // Auto-dismiss flash messages after 5 seconds
    document.querySelectorAll('.flash-message, .fade-in').forEach(msg => {
        if (msg.closest('.flash-messages') || msg.classList.contains('auto-dismiss')) {
            setTimeout(() => {
                msg.style.opacity = '0';
                msg.style.transition = 'opacity 0.3s';
                setTimeout(() => msg.remove(), 300);
            }, 5000);
        }
    });
});

// File drop zone setup
function setupDropZone(dropZone, fileInput) {
    if (!dropZone || !fileInput) return;

    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.classList.add('drag-over', 'border-primary');
    });

    dropZone.addEventListener('dragleave', () => {
        dropZone.classList.remove('drag-over', 'border-primary');
    });

    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.classList.remove('drag-over', 'border-primary');
        fileInput.files = e.dataTransfer.files;
        fileInput.dispatchEvent(new Event('change'));
    });

    dropZone.addEventListener('click', () => fileInput.click());
}

// Toast notifications
function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const toast = document.createElement('div');
    const colors = {
        success: 'bg-green-600',
        error: 'bg-red-600',
        warning: 'bg-yellow-600',
        info: 'bg-blue-600'
    };

    toast.className = `${colors[type] || colors.info} text-white px-6 py-3 rounded-lg shadow-lg fade-in`;
    toast.textContent = message;
    container.appendChild(toast);

    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transition = 'opacity 0.3s';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

// Confirm dialogs
function confirmAction(message) {
    return confirm(message);
}

// Format numbers
function formatNumber(num) {
    if (num >= 1000000000) {
        return (num / 1000000000).toFixed(1) + 'B';
    }
    if (num >= 1000000) {
        return (num / 1000000).toFixed(1) + 'M';
    }
    if (num >= 1000) {
        return (num / 1000).toFixed(1) + 'K';
    }
    return num.toString();
}

// Format currency
function formatCurrency(amount, currency = 'USD') {
    const symbols = { USD: '$', EUR: '€', GBP: '£' };
    const symbol = symbols[currency] || '$';
    return `${symbol}${amount.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

// Format file size
function formatFileSize(bytes) {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
}

// Character counter for text areas
function initCharCounter(textareaId, counterId, limit) {
    const textarea = document.getElementById(textareaId);
    const counter = document.getElementById(counterId);

    if (!textarea || !counter) return;

    textarea.addEventListener('input', () => {
        const length = textarea.value.length;
        counter.textContent = `${length}/${limit}`;

        if (length > limit) {
            counter.classList.add('text-red-500');
        } else {
            counter.classList.remove('text-red-500');
        }
    });
}

// Modal handling
function openModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.remove('hidden');
    }
}

function closeModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.add('hidden');
    }
}

// Select all / clear checkboxes
function selectAllFiles(containerId) {
    const container = document.getElementById(containerId);
    if (container) {
        container.querySelectorAll('input[type="checkbox"]').forEach(cb => cb.checked = true);
    }
}

function clearAllFiles(containerId) {
    const container = document.getElementById(containerId);
    if (container) {
        container.querySelectorAll('input[type="checkbox"]').forEach(cb => cb.checked = false);
    }
}

// Block/unblock navigation during processing
function setProcessingState(processing) {
    isProcessing = processing;

    document.querySelectorAll('form button[type="submit"]').forEach(btn => {
        btn.disabled = processing;
        if (processing) {
            btn.classList.add('opacity-50', 'cursor-not-allowed');
        } else {
            btn.classList.remove('opacity-50', 'cursor-not-allowed');
        }
    });
}

// HTMX event handlers
document.body.addEventListener('htmx:afterSwap', function(evt) {
    // Check for toast messages in response
    const response = evt.detail.xhr ? evt.detail.xhr.response : '';
    if (response && response.includes('data-toast')) {
        const toastMatch = response.match(/data-toast="([^"]+)"/);
        const typeMatch = response.match(/data-toast-type="([^"]+)"/);
        if (toastMatch) {
            showToast(toastMatch[1], typeMatch ? typeMatch[1] : 'info');
        }
    }
});

document.body.addEventListener('htmx:beforeRequest', function(evt) {
    const target = evt.detail.elt;
    if (target.dataset.loading) {
        target.classList.add('opacity-50', 'pointer-events-none');
    }
});

document.body.addEventListener('htmx:afterRequest', function(evt) {
    const target = evt.detail.elt;
    if (target.dataset.loading) {
        target.classList.remove('opacity-50', 'pointer-events-none');
    }
});

document.body.addEventListener('htmx:responseError', function(evt) {
    showToast('Request failed. Please try again.', 'error');
    setProcessingState(false);
});

// Warn user if they try to leave during processing
window.addEventListener('beforeunload', function(e) {
    if (isProcessing) {
        e.preventDefault();
        e.returnValue = 'Processing is in progress. Are you sure you want to leave?';
        return e.returnValue;
    }
});

// Clipboard paste
async function pasteFromClipboard(inputId) {
    try {
        const text = await navigator.clipboard.readText();
        const input = document.getElementById(inputId);
        if (input) {
            input.value = text;
            input.dispatchEvent(new Event('input'));
        }
    } catch (err) {
        showToast('Cannot access clipboard', 'error');
    }
}
