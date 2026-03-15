/**
 * FaceWatch Surveillance System - Main JavaScript
 */

// ============================================
// GLOBAL VARIABLES
// ============================================
const API_BASE_URL = '/api';
let surveillanceInterval = null;
let alertCheckInterval = null;

// ============================================
// DOCUMENT READY
// ============================================
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

function initializeApp() {
    // Initialize tooltips
    initTooltips();
    
    // Initialize file upload zones
    initFileUpload();
    
    // Initialize sidebar toggle for mobile
    initSidebarToggle();
    
    // Initialize alert notifications
    initAlertNotifications();
    
    // Initialize face search functionality
    initFaceSearch();
    
    // Auto-dismiss flash messages
    initFlashMessages();
}

// ============================================
// TOOLTIP INITIALIZATION
// ============================================
function initTooltips() {
    const tooltipTriggerList = document.querySelectorAll('[data-bs-toggle="tooltip"]');
    tooltipTriggerList.forEach(el => new bootstrap.Tooltip(el));
}

// ============================================
// FILE UPLOAD FUNCTIONALITY
// ============================================
function initFileUpload() {
    const uploadZones = document.querySelectorAll('.file-upload-zone');
    
    uploadZones.forEach(zone => {
        const input = zone.querySelector('input[type="file"]');
        
        // Click to upload
        zone.addEventListener('click', () => input?.click());
        
        // Drag and drop
        zone.addEventListener('dragover', (e) => {
            e.preventDefault();
            zone.classList.add('dragover');
        });
        
        zone.addEventListener('dragleave', () => {
            zone.classList.remove('dragover');
        });
        
        zone.addEventListener('drop', (e) => {
            e.preventDefault();
            zone.classList.remove('dragover');
            
            if (input && e.dataTransfer.files.length) {
                input.files = e.dataTransfer.files;
                handleFileSelect(input, zone);
            }
        });
        
        // File input change
        input?.addEventListener('change', () => handleFileSelect(input, zone));
    });
}

function handleFileSelect(input, zone) {
    const file = input.files[0];
    if (!file) return;
    
    const preview = zone.querySelector('.preview-container');
    const placeholder = zone.querySelector('.upload-placeholder');
    
    if (file.type.startsWith('image/')) {
        const reader = new FileReader();
        reader.onload = (e) => {
            if (preview) {
                preview.innerHTML = `<img src="${e.target.result}" class="img-fluid rounded" style="max-height: 200px;">`;
                preview.style.display = 'block';
            }
            if (placeholder) placeholder.style.display = 'none';
        };
        reader.readAsDataURL(file);
    }
    
    // Update file name display
    const fileNameDisplay = zone.querySelector('.file-name');
    if (fileNameDisplay) {
        fileNameDisplay.textContent = file.name;
    }
}

// ============================================
// SIDEBAR TOGGLE
// ============================================
function initSidebarToggle() {
    const sidebarToggle = document.getElementById('sidebarToggle');
    const sidebar = document.querySelector('.sidebar');
    
    sidebarToggle?.addEventListener('click', () => {
        sidebar?.classList.toggle('show');
    });
    
    // Close sidebar when clicking outside on mobile
    document.addEventListener('click', (e) => {
        if (window.innerWidth <= 992) {
            if (sidebar?.classList.contains('show') && 
                !sidebar.contains(e.target) && 
                !sidebarToggle?.contains(e.target)) {
                sidebar.classList.remove('show');
            }
        }
    });
}

// ============================================
// ALERT NOTIFICATIONS
// ============================================
function initAlertNotifications() {
    // Check for new alerts periodically
    alertCheckInterval = setInterval(checkNewAlerts, 30000); // Every 30 seconds
}

async function checkNewAlerts() {
    try {
        const response = await fetch(`${API_BASE_URL}/alerts?unread=true`);
        if (response.ok) {
            const data = await response.json();
            updateAlertBadge(data.count || 0);
        }
    } catch (error) {
        console.log('Alert check failed:', error);
    }
}

function updateAlertBadge(count) {
    const badge = document.querySelector('.alert-badge');
    if (badge) {
        badge.textContent = count;
        badge.style.display = count > 0 ? 'inline-block' : 'none';
    }
}

// ============================================
// FLASH MESSAGES
// ============================================
function initFlashMessages() {
    const flashMessages = document.querySelectorAll('.alert-dismissible');
    flashMessages.forEach(msg => {
        setTimeout(() => {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(msg);
            bsAlert?.close();
        }, 5000);
    });
}

// ============================================
// FACE SEARCH FUNCTIONALITY
// ============================================
function initFaceSearch() {
    const faceSearchForm = document.getElementById('faceSearchForm');
    
    faceSearchForm?.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const formData = new FormData(faceSearchForm);
        const submitBtn = faceSearchForm.querySelector('button[type="submit"]');
        const resultsContainer = document.getElementById('searchResults');
        
        // Show loading state
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Searching...';
        
        if (resultsContainer) {
            resultsContainer.innerHTML = `
                <div class="text-center py-5">
                    <div class="loading-spinner mb-3"></div>
                    <p class="text-muted">Analyzing face and searching database...</p>
                </div>
            `;
        }
        
        try {
            const response = await fetch(`${API_BASE_URL}/face-search`, {
                method: 'POST',
                body: formData
            });
            
            const data = await response.json();
            
            if (response.ok && data.matches) {
                displaySearchResults(data.matches, resultsContainer);
            } else {
                resultsContainer.innerHTML = `
                    <div class="alert alert-info">
                        <i class="bi bi-info-circle me-2"></i>
                        ${data.message || 'No matches found in the database.'}
                    </div>
                `;
            }
        } catch (error) {
            resultsContainer.innerHTML = `
                <div class="alert alert-danger">
                    <i class="bi bi-exclamation-triangle me-2"></i>
                    An error occurred during the search. Please try again.
                </div>
            `;
        } finally {
            submitBtn.disabled = false;
            submitBtn.innerHTML = '<i class="bi bi-search me-2"></i>Search';
        }
    });
}

function displaySearchResults(matches, container) {
    if (!container) return;
    
    if (matches.length === 0) {
        container.innerHTML = `
            <div class="alert alert-info">
                <i class="bi bi-info-circle me-2"></i>
                No matching faces found in the database.
            </div>
        `;
        return;
    }
    
    let html = '<div class="row g-4">';
    
    matches.forEach(match => {
        const confidenceClass = match.confidence >= 80 ? 'success' : 
                               match.confidence >= 60 ? 'warning' : 'danger';
        
        html += `
            <div class="col-md-4">
                <div class="card person-card h-100">
                    <div class="position-relative">
                        ${match.photo_url ? 
                            `<img src="${match.photo_url}" class="person-image" alt="${match.name}">` :
                            `<div class="person-image-placeholder"><i class="bi bi-person"></i></div>`
                        }
                        <span class="badge bg-${confidenceClass}">${match.confidence}% Match</span>
                    </div>
                    <div class="card-body">
                        <h5 class="card-title">${match.name}</h5>
                        <p class="card-text text-muted text-truncate-2">${match.description || 'No description available'}</p>
                        <a href="/reports/person/${match.id}" class="btn btn-outline-primary btn-sm">View Details</a>
                    </div>
                </div>
            </div>
        `;
    });
    
    html += '</div>';
    container.innerHTML = html;
}

// ============================================
// SURVEILLANCE FUNCTIONS
// ============================================
function startSurveillance(cameraId) {
    const feedContainer = document.getElementById(`camera-feed-${cameraId}`);
    if (!feedContainer) return;
    
    // Start fetching frames
    updateCameraFeed(cameraId);
    surveillanceInterval = setInterval(() => updateCameraFeed(cameraId), 100);
}

function stopSurveillance() {
    if (surveillanceInterval) {
        clearInterval(surveillanceInterval);
        surveillanceInterval = null;
    }
}

async function updateCameraFeed(cameraId) {
    const feedImg = document.querySelector(`#camera-feed-${cameraId} img`);
    if (!feedImg) return;
    
    try {
        const response = await fetch(`${API_BASE_URL}/surveillance/frame/${cameraId}`);
        if (response.ok) {
            const blob = await response.blob();
            feedImg.src = URL.createObjectURL(blob);
        }
    } catch (error) {
        console.log('Failed to update camera feed');
    }
}

// ============================================
// CAMERA MANAGEMENT
// ============================================
async function toggleCamera(cameraId, action) {
    try {
        const response = await fetch(`${API_BASE_URL}/camera/${cameraId}/${action}`, {
            method: 'POST'
        });
        
        if (response.ok) {
            location.reload();
        } else {
            showToast('Failed to update camera status', 'error');
        }
    } catch (error) {
        showToast('An error occurred', 'error');
    }
}

async function deleteCamera(cameraId) {
    if (!confirm('Are you sure you want to delete this camera?')) return;
    
    try {
        const response = await fetch(`${API_BASE_URL}/camera/${cameraId}`, {
            method: 'DELETE'
        });
        
        if (response.ok) {
            location.reload();
        } else {
            showToast('Failed to delete camera', 'error');
        }
    } catch (error) {
        showToast('An error occurred', 'error');
    }
}

// ============================================
// ALERT MANAGEMENT
// ============================================
async function markAlertRead(alertId) {
    try {
        const response = await fetch(`${API_BASE_URL}/alert/${alertId}/read`, {
            method: 'POST'
        });
        
        if (response.ok) {
            const alertElement = document.querySelector(`[data-alert-id="${alertId}"]`);
            alertElement?.classList.remove('unread');
            alertElement?.classList.add('read');
        }
    } catch (error) {
        console.log('Failed to mark alert as read');
    }
}

async function dismissAlert(alertId) {
    try {
        const response = await fetch(`${API_BASE_URL}/alert/${alertId}`, {
            method: 'DELETE'
        });
        
        if (response.ok) {
            const alertElement = document.querySelector(`[data-alert-id="${alertId}"]`);
            alertElement?.remove();
        }
    } catch (error) {
        showToast('Failed to dismiss alert', 'error');
    }
}

// ============================================
// MISSING PERSON STATUS UPDATE
// ============================================
async function updatePersonStatus(personId, status) {
    try {
        const response = await fetch(`${API_BASE_URL}/missing-person/${personId}/status`, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ status })
        });
        
        if (response.ok) {
            showToast('Status updated successfully', 'success');
            location.reload();
        } else {
            showToast('Failed to update status', 'error');
        }
    } catch (error) {
        showToast('An error occurred', 'error');
    }
}

// ============================================
// UTILITY FUNCTIONS
// ============================================
function showToast(message, type = 'info') {
    const toastContainer = document.getElementById('toastContainer') || createToastContainer();
    
    const toastId = 'toast-' + Date.now();
    const bgClass = type === 'success' ? 'bg-success' : 
                    type === 'error' ? 'bg-danger' : 
                    type === 'warning' ? 'bg-warning' : 'bg-info';
    
    const toastHTML = `
        <div id="${toastId}" class="toast ${bgClass} text-white" role="alert">
            <div class="toast-body d-flex justify-content-between align-items-center">
                ${message}
                <button type="button" class="btn-close btn-close-white" data-bs-dismiss="toast"></button>
            </div>
        </div>
    `;
    
    toastContainer.insertAdjacentHTML('beforeend', toastHTML);
    
    const toastElement = document.getElementById(toastId);
    const toast = new bootstrap.Toast(toastElement);
    toast.show();
    
    toastElement.addEventListener('hidden.bs.toast', () => toastElement.remove());
}

function createToastContainer() {
    const container = document.createElement('div');
    container.id = 'toastContainer';
    container.className = 'toast-container position-fixed bottom-0 end-0 p-3';
    container.style.zIndex = '1100';
    document.body.appendChild(container);
    return container;
}

function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}

function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// ============================================
// SEARCH FUNCTIONALITY
// ============================================
const searchInput = document.getElementById('globalSearch');
if (searchInput) {
    searchInput.addEventListener('input', debounce(async (e) => {
        const query = e.target.value.trim();
        if (query.length < 2) return;
        
        try {
            const response = await fetch(`${API_BASE_URL}/search?q=${encodeURIComponent(query)}`);
            if (response.ok) {
                const results = await response.json();
                displayQuickSearchResults(results);
            }
        } catch (error) {
            console.log('Search failed');
        }
    }, 300));
}

function displayQuickSearchResults(results) {
    const dropdown = document.getElementById('searchDropdown');
    if (!dropdown) return;
    
    if (results.length === 0) {
        dropdown.innerHTML = '<div class="p-3 text-muted">No results found</div>';
    } else {
        let html = '';
        results.forEach(result => {
            html += `
                <a href="${result.url}" class="dropdown-item d-flex align-items-center py-2">
                    <i class="bi bi-${result.type === 'person' ? 'person' : 'box'} me-2"></i>
                    <div>
                        <div class="fw-semibold">${result.name}</div>
                        <small class="text-muted">${result.type}</small>
                    </div>
                </a>
            `;
        });
        dropdown.innerHTML = html;
    }
    
    dropdown.classList.add('show');
}

// ============================================
// CONFIRMATION DIALOGS
// ============================================
function confirmAction(message, callback) {
    if (confirm(message)) {
        callback();
    }
}

// ============================================
// EXPORT FUNCTIONS
// ============================================
window.FaceWatch = {
    startSurveillance,
    stopSurveillance,
    toggleCamera,
    deleteCamera,
    markAlertRead,
    dismissAlert,
    updatePersonStatus,
    showToast,
    confirmAction
};
