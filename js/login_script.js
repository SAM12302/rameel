// Login script with secure authentication using cookies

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

document.addEventListener('DOMContentLoaded', function() {
    const loginForm = document.getElementById('loginForm');
    const errorMessage = document.getElementById('errorMessage');
    const themeToggle = document.getElementById('themeToggle');
    const loginButton = loginForm.querySelector('button[type="submit"]');
    
    // Ensure theme is applied (in case it wasn't applied earlier)
    const savedTheme = localStorage.getItem('seal_theme') || 'dark';
    if (savedTheme === 'light') {
        document.body.classList.add('light-theme');
    } else {
        document.body.classList.remove('light-theme');
    }
    
    // Check if already logged in - verify with API since cookie is HttpOnly
    verifySession();
    
    // Theme toggle functionality - use shared theme key
    themeToggle.addEventListener('click', function() {
        const isLight = document.body.classList.contains('light-theme');
        const theme = isLight ? 'dark' : 'light';
        
        if (theme === 'light') {
            document.documentElement.classList.add('light-theme');
            document.body.classList.add('light-theme');
        } else {
            document.documentElement.classList.remove('light-theme');
            document.body.classList.remove('light-theme');
        }
        
        localStorage.setItem('seal_theme', theme);
    });
    
    // Get API URL - use same origin or detect based on port
    function getApiUrl() {
        if (window.location.hostname === 'localhost' && window.location.port === '7000') {
            return 'http://localhost:5000/api';
        }
        return `${window.location.origin}/api`;
    }
    
    async function verifySession() {
        // Cookie is HttpOnly, so we can't read it with JS
        // Just check if session is valid via API
        try {
            const apiUrl = getApiUrl();
            const response = await fetch(`${apiUrl}/verify-session`, {
                method: 'GET',
                credentials: 'include' // Cookie will be sent automatically
            });
            
            if (response.ok) {
                const data = await response.json();
                if (data.valid) {
                    // Clear redirect flag before redirecting
                    sessionStorage.removeItem('redirecting');
                    window.location.replace('app.html');
                }
            }
        } catch (error) {
            // Silently fail - user needs to login
            console.error('Session verification error:', error);
        }
    }
    
    loginForm.addEventListener('submit', async function(e) {
        e.preventDefault();
        e.stopPropagation();
        
        const username = document.getElementById('username').value.trim();
        const password = document.getElementById('password').value;
        
        // Clear previous errors
        errorMessage.style.display = 'none';
        
        // Validation
        if (!username || !password) {
            errorMessage.textContent = 'Please enter both username and password';
            errorMessage.style.display = 'block';
            return false;
        }
        
        // Disable button
        loginButton.disabled = true;
        loginButton.textContent = 'Logging in...';
        
        try {
            const apiUrl = getApiUrl();
            const response = await fetch(`${apiUrl}/login`, {
                method: 'POST',
                credentials: 'include', // Include cookies in request
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    username: username,
                    password: password
                })
            });
            
            // Check if response is ok first
            if (response.ok) {
                let data;
                try {
                    data = await response.json();
                } catch (jsonError) {
                    console.error('Failed to parse JSON:', jsonError);
                    errorMessage.textContent = 'Invalid response from server. Please try again.';
                    errorMessage.style.display = 'block';
                    loginButton.disabled = false;
                    loginButton.textContent = 'Login';
                    return false;
                }
                
                // Session token is automatically set in cookie by backend
                // Store username in localStorage for display purposes only
                if (data.username) {
                    localStorage.setItem('username', data.username);
                }
                
                // Clear redirect flag before redirecting
                sessionStorage.removeItem('redirecting');
                
                // Redirect to main app - use replace to prevent back button issues
                window.location.replace('app.html');
                return false;
            } else {
                // Handle error response
                let errorData;
                try {
                    errorData = await response.json();
                } catch (jsonError) {
                    errorData = { detail: `Server error: ${response.status}` };
                }
                errorMessage.textContent = errorData.detail || errorData.error || 'Login failed. Please check your credentials.';
                errorMessage.style.display = 'block';
                loginButton.disabled = false;
                loginButton.textContent = 'Login';
                return false;
            }
        } catch (error) {
            console.error('Login error:', error);
            errorMessage.textContent = 'Network error. Please check your connection and try again.';
            errorMessage.style.display = 'block';
            loginButton.disabled = false;
            loginButton.textContent = 'Login';
            return false;
        }
    });
});

