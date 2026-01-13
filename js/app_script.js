// Main app navigation script with session authentication using cookies

// Load saved theme IMMEDIATELY (before DOMContentLoaded to prevent flash)
(function() {
    const savedTheme = localStorage.getItem('seal_theme') || 'dark';
    if (savedTheme === 'light') {
        document.documentElement.classList.add('light-theme');
        document.body.classList.add('light-theme');
    } else {
        document.documentElement.classList.remove('light-theme');
        document.body.classList.remove('light-theme');
    }
})();

// Cookie utility functions
function getCookie(name) {
    const value = `; ${document.cookie}`;
    const parts = value.split(`; ${name}=`);
    if (parts.length === 2) {
        return parts.pop().split(';').shift();
    }
    return null;
}

function hasSessionToken() {
    return getCookie('session_token') !== null;
}

function getSessionToken() {
    return getCookie('session_token');
}

function clearSession() {
    document.cookie = 'session_token=;expires=Thu, 01 Jan 1970 00:00:00 UTC;path=/;SameSite=Lax';
    localStorage.removeItem('username');
}

// Get API URL - use same origin or detect based on port
function getApiUrl() {
    if (window.location.hostname === 'localhost' && window.location.port === '7000') {
        return 'http://localhost:5000/api';
    }
    return `${window.location.origin}/api`;
}

document.addEventListener('DOMContentLoaded', async function() {
    // Prevent redirect loops - check if we're already redirecting
    if (sessionStorage.getItem('redirecting')) {
        console.log('Already redirecting, stopping to prevent loop');
        return;
    }
    
    // Verify session is valid - cookie is HttpOnly so we can't read it with JS
    // Just rely on the cookie being sent automatically with credentials: 'include'
    try {
        const apiUrl = getApiUrl();
        const response = await fetch(`${apiUrl}/verify-session`, {
            method: 'GET',
            credentials: 'include' // Cookie will be sent automatically
        });
        
        if (!response.ok) {
            console.log('Session verification failed - response not OK:', response.status);
            // Only redirect if it's a 401 (unauthorized), not other errors
            if (response.status === 401) {
                clearSession();
                sessionStorage.setItem('redirecting', 'true');
                window.location.replace('login.html');
            }
            return;
        }
        
        const data = await response.json();
        
        if (!data.valid) {
            console.log('Session verification failed - data.valid is false');
            clearSession();
            sessionStorage.setItem('redirecting', 'true');
            window.location.replace('login.html');
            return;
        }
        
        // Session is valid, clear any redirect flag
        sessionStorage.removeItem('redirecting');
        console.log('Session verified successfully');
        
        // Prevent back button access after logout
        // Add pageshow event listener to detect back/forward navigation
        window.addEventListener('pageshow', function(event) {
            // If page was loaded from cache (back button), verify session again
            if (event.persisted) {
                console.log('Page loaded from cache, re-verifying session...');
                verifySessionOnLoad();
            }
        });
        
        // Function to verify session on page load (for back button prevention)
        async function verifySessionOnLoad() {
            try {
                const apiUrl = getApiUrl();
                const response = await fetch(`${apiUrl}/verify-session`, {
                    method: 'GET',
                    credentials: 'include',
                    cache: 'no-store' // Prevent caching
                });
                
                if (!response.ok || !(await response.json()).valid) {
                    // Session invalid, redirect to login
                    clearSession();
                    sessionStorage.clear();
                    localStorage.removeItem('username');
                    window.location.replace('login.html');
                }
            } catch (error) {
                console.error('Session re-verification error:', error);
                clearSession();
                sessionStorage.clear();
                localStorage.removeItem('username');
                window.location.replace('login.html');
            }
        }
    } catch (error) {
        console.error('Session verification error:', error);
        // Only redirect on network errors if we haven't redirected yet
        // Don't redirect on CORS errors or other fetch failures
        if (error.message && (error.message.includes('Failed to fetch') || error.message.includes('NetworkError'))) {
            console.log('Network error - might be API server not running');
            // Don't redirect on network errors - just log and continue
            // User can still use the app if they're already logged in
        } else {
            // For other errors, check if session exists
            clearSession();
            sessionStorage.setItem('redirecting', 'true');
            window.location.replace('login.html');
        }
        return;
    }
    
    const navItems = document.querySelectorAll('.nav-item');
    const pageFrame = document.getElementById('pageFrame');
    const usernameDisplay = document.getElementById('usernameDisplay');
    const logoutButton = document.getElementById('logoutButton');
    const sidebar = document.getElementById('sidebar');
    const sidebarToggle = document.getElementById('sidebarToggle');
    
    // Sidebar toggle functionality
    const isCollapsed = localStorage.getItem('sidebar_collapsed') === 'true';
    if (isCollapsed) {
        sidebar.classList.add('collapsed');
    }
    
    sidebarToggle.addEventListener('click', function() {
        sidebar.classList.toggle('collapsed');
        const collapsed = sidebar.classList.contains('collapsed');
        localStorage.setItem('sidebar_collapsed', collapsed ? 'true' : 'false');
        
        // Update button position and icon
        if (collapsed) {
            sidebarToggle.style.left = '10px';
            const icon = document.getElementById('toggleIcon');
            icon.innerHTML = '<path d="M8 5L13 10L8 15" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>';
        } else {
            sidebarToggle.style.left = '270px';
            const icon = document.getElementById('toggleIcon');
            icon.innerHTML = '<path d="M12 5L7 10L12 15" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>';
        }
    });
    
    // Set initial button position and icon based on collapsed state
    if (isCollapsed) {
        sidebarToggle.style.left = '10px';
        const icon = document.getElementById('toggleIcon');
        icon.innerHTML = '<path d="M8 5L13 10L8 15" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>';
    } else {
        sidebarToggle.style.left = '270px';
    }
    
    // Load saved theme and apply to sidebar FIRST
    const savedTheme = localStorage.getItem('seal_theme') || 'dark';
    if (savedTheme === 'light') {
        document.body.classList.add('light-theme');
    } else {
        document.body.classList.remove('light-theme');
    }
    
    // Listen for theme changes from iframe
    window.addEventListener('message', function(event) {
        if (event.data && event.data.type === 'themeChange') {
            const theme = event.data.theme;
            if (theme === 'light') {
                document.body.classList.add('light-theme');
            } else {
                document.body.classList.remove('light-theme');
            }
            localStorage.setItem('seal_theme', theme);
        }
    });
    
    // Sync theme to iframe when it loads (including navigation)
    pageFrame.addEventListener('load', function() {
        // Send current theme to iframe whenever it loads
        const currentTheme = localStorage.getItem('seal_theme') || 'dark';
        setTimeout(() => {
            try {
                pageFrame.contentWindow.postMessage({
                    type: 'themeChange',
                    theme: currentTheme
                }, '*');
            } catch (e) {
                // Cross-origin - will use postMessage instead
            }
        }, 150);
    });
    
    // Also send theme immediately on initial load
    setTimeout(() => {
        const currentTheme = localStorage.getItem('seal_theme') || 'dark';
        try {
            pageFrame.contentWindow.postMessage({
                type: 'themeChange',
                theme: currentTheme
            }, '*');
        } catch (e) {
            // Cross-origin - will use postMessage instead
        }
    }, 100);
    
    // Display username
    try {
        const apiUrl = getApiUrl();
        const userResponse = await fetch(`${apiUrl}/user-info`, {
            method: 'GET',
            credentials: 'include' // Cookie will be sent automatically
        });
        
        if (userResponse.ok) {
            const userData = await userResponse.json();
            usernameDisplay.textContent = `Logged in as: ${userData.username}`;
        } else {
            usernameDisplay.textContent = `Logged in as: ${localStorage.getItem('username') || 'User'}`;
        }
    } catch (error) {
        usernameDisplay.textContent = `Logged in as: ${localStorage.getItem('username') || 'User'}`;
    }
    
    // Navigation
    navItems.forEach(item => {
        item.addEventListener('click', function(e) {
            e.preventDefault();
            
            // Update active state
            navItems.forEach(nav => nav.classList.remove('active'));
            this.classList.add('active');
            
            // Load appropriate page
            const page = this.dataset.page;
            if (page === 'clinical') {
                pageFrame.src = 'clinical.html';
            } else if (page === 'vlm') {
                pageFrame.src = 'vlm.html';
            }
            
            // Send current theme to iframe after navigation
            setTimeout(() => {
                const currentTheme = localStorage.getItem('seal_theme') || 'dark';
                try {
                    pageFrame.contentWindow.postMessage({
                        type: 'themeChange',
                        theme: currentTheme
                    }, '*');
                } catch (e) {
                    // Cross-origin - will use postMessage instead
                }
            }, 200);
        });
    });
    
    // Logout
    logoutButton.addEventListener('click', async function() {
        try {
            const apiUrl = getApiUrl();
            await fetch(`${apiUrl}/logout`, {
                method: 'POST',
                credentials: 'include' // Cookie will be sent automatically
            });
        } catch (error) {
            console.error('Logout error:', error);
        } finally {
            // Clear all session data
            clearSession();
            sessionStorage.clear(); // Clear all session storage
            localStorage.removeItem('username'); // Remove username
            // Keep theme preference - don't clear it on logout
            
            // Use replace to prevent back button access
            sessionStorage.setItem('redirecting', 'true');
            window.location.replace('login.html');
        }
    });
    
    // Set initial page - always start with clinical
    const currentPage = 'clinical';
    const activeNav = document.querySelector(`[data-page="${currentPage}"]`);
    if (activeNav) {
        navItems.forEach(nav => nav.classList.remove('active'));
        activeNav.classList.add('active');
        pageFrame.src = 'clinical.html';
    }
    
    // Save current page on navigation
    navItems.forEach(item => {
        item.addEventListener('click', function() {
            localStorage.setItem('seal_current_page', this.dataset.page);
        });
    });
});

