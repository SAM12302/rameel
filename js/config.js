// API Configuration
// Automatically detect API URL based on current origin
const API_BASE_URL = (() => {
    // If we're on localhost:7000, API is likely on localhost:5000
    // Otherwise, use same origin
    if (window.location.hostname === 'localhost' && window.location.port === '7000') {
        return 'http://localhost:5000';
    }
    // For production or same-origin, use relative URLs
    return window.location.origin;
})();

const API_URL = `${API_BASE_URL}/api`;

