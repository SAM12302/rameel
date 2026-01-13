// Signup script with password validation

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

document.addEventListener('DOMContentLoaded', function() {
    const signupForm = document.getElementById('signupForm');
    const errorMessage = document.getElementById('errorMessage');
    const passwordInput = document.getElementById('password');
    const confirmPasswordInput = document.getElementById('confirmPassword');
    const passwordStrength = document.getElementById('passwordStrength');
    const passwordMatchError = document.getElementById('passwordMatchError');
    const signupButton = document.getElementById('signupButton');
    const buttonText = document.getElementById('buttonText');
    const buttonLoader = document.getElementById('buttonLoader');
    const themeToggle = document.getElementById('themeToggle');
    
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
    
    // Check if already logged in (using cookies)
    if (hasSessionToken()) {
        window.location.href = 'app.html';
        return;
    }
    
    // Load saved theme FIRST - use shared theme key (before any other initialization)
    const savedTheme = localStorage.getItem('seal_theme') || 'dark';
    if (savedTheme === 'light') {
        document.body.classList.add('light-theme');
    } else {
        document.body.classList.remove('light-theme');
    }
    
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
    
    // Password strength indicator
    passwordInput.addEventListener('input', function() {
        const password = passwordInput.value;
        checkPasswordStrength(password);
    });
    
    // Password match validation
    confirmPasswordInput.addEventListener('input', function() {
        const password = passwordInput.value;
        const confirmPassword = confirmPasswordInput.value;
        
        if (confirmPassword && password !== confirmPassword) {
            passwordMatchError.style.display = 'block';
        } else {
            passwordMatchError.style.display = 'none';
        }
    });
    
    function checkPasswordStrength(password) {
        const checks = {
            length: password.length >= 8,
            uppercase: /[A-Z]/.test(password),
            lowercase: /[a-z]/.test(password),
            number: /\d/.test(password),
            special: /[!@#$%^&*(),.?":{}|<>]/.test(password)
        };
        
        const passed = Object.values(checks).filter(Boolean).length;
        const strength = ['weak', 'fair', 'good', 'strong', 'very-strong'][passed - 1] || 'weak';
        
        passwordStrength.className = `password-strength ${strength}`;
        passwordStrength.textContent = `Password strength: ${strength.charAt(0).toUpperCase() + strength.slice(1)}`;
    }
    
    signupForm.addEventListener('submit', async function(e) {
        e.preventDefault();
        
        const username = document.getElementById('username').value.trim();
        const email = document.getElementById('email').value.trim();
        const password = passwordInput.value;
        const confirmPassword = confirmPasswordInput.value;
        
        // Clear previous errors
        errorMessage.style.display = 'none';
        passwordMatchError.style.display = 'none';
        
        // Validation
        if (!username || !email || !password || !confirmPassword) {
            errorMessage.textContent = 'Please fill in all fields';
            errorMessage.style.display = 'block';
            return;
        }
        
        if (password !== confirmPassword) {
            passwordMatchError.style.display = 'block';
            return;
        }
        
        // Disable button and show loading
        signupButton.disabled = true;
        buttonText.style.display = 'none';
        buttonLoader.style.display = 'inline-block';
        
        try {
            const response = await fetch('http://localhost:5000/api/signup', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    username: username,
                    email: email,
                    password: password
                })
            });
            
            const data = await response.json();
            
            if (response.ok) {
                // Success - redirect to login
                errorMessage.style.display = 'none';
                alert('Registration successful! Please login with your credentials.');
                window.location.href = 'login.html';
            } else {
                errorMessage.textContent = data.error || 'Registration failed. Please try again.';
                errorMessage.style.display = 'block';
            }
        } catch (error) {
            errorMessage.textContent = 'Network error. Please check your connection and try again.';
            errorMessage.style.display = 'block';
        } finally {
            // Re-enable button
            signupButton.disabled = false;
            buttonText.style.display = 'inline';
            buttonLoader.style.display = 'none';
        }
    });
});

