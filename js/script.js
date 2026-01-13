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

// Session verification function
async function verifySession() {
    // Get API URL - use same origin or detect based on port
    function getApiUrl() {
        if (window.location.hostname === 'localhost' && window.location.port === '7000') {
            return 'http://localhost:5000/api';
        }
        return `${window.location.origin}/api`;
    }
    
    try {
        const apiUrl = getApiUrl();
        const response = await fetch(`${apiUrl}/verify-session`, {
            method: 'GET',
            credentials: 'include',
            cache: 'no-store'
        });
        
        if (!response.ok) {
            if (response.status === 401) {
                redirectToLogin();
                return false;
            }
            return false;
        }
        
        const data = await response.json();
        if (!data.valid) {
            redirectToLogin();
            return false;
        }
        
        return true;
    } catch (error) {
        console.error('Session verification error:', error);
        redirectToLogin();
        return false;
    }
}

function redirectToLogin() {
    // If in iframe, redirect parent window
    if (window.parent !== window) {
        try {
            window.parent.location.replace('login.html');
        } catch (e) {
            // Cross-origin, redirect self
            window.location.replace('login.html');
        }
    } else {
        window.location.replace('login.html');
    }
}

// Wait for DOM to be ready
document.addEventListener('DOMContentLoaded', async function() {
    // Verify session first before allowing access
    const isAuthenticated = await verifySession();
    if (!isAuthenticated) {
        return; // Stop execution if not authenticated
    }
    
    // Also check on pageshow (back button)
    window.addEventListener('pageshow', async function(event) {
        if (event.persisted) {
            const isAuth = await verifySession();
            if (!isAuth) {
                return;
            }
        }
    });
    
    const chatMessages = document.getElementById('chatMessages');
    const userInput = document.getElementById('userInput');
    const sendButton = document.getElementById('sendButton');
    const insertButton = document.getElementById('insertButton');
    const modelSelect = document.getElementById('modelSelect');
    const compareModels = document.getElementById('compareModels');
    const excelSelect = document.getElementById('excelSelect');
    const excelDropdown = document.getElementById('excelDropdown');
    const actualCategoryDisplay = document.getElementById('actualCategoryDisplay');
    const actualCategoryValue = document.getElementById('actualCategoryValue');
    const themeToggle = document.getElementById('themeToggle');

    if (!chatMessages || !userInput || !sendButton || !insertButton || !modelSelect || !compareModels || !excelSelect || !excelDropdown || !actualCategoryDisplay || !actualCategoryValue || !themeToggle) {
        console.error('Required elements not found');
        return;
    }

    let excelData = [];
    let selectedActualCategory = null;

    // Load saved theme FIRST - use shared theme key (before any other initialization)
    const savedTheme = localStorage.getItem('seal_theme') || 'dark';
    if (savedTheme === 'light') {
        document.body.classList.add('light-theme');
    } else {
        document.body.classList.remove('light-theme');
    }
    
    // Notify parent on load immediately
    if (window.parent !== window) {
        window.parent.postMessage({
            type: 'themeChange',
            theme: savedTheme
        }, '*');
    }

    // Theme toggle functionality - use shared theme key
    themeToggle.addEventListener('click', function() {
        document.body.classList.toggle('light-theme');
        const isLight = document.body.classList.contains('light-theme');
        const theme = isLight ? 'light' : 'dark';
        localStorage.setItem('seal_theme', theme);
        
        // Notify parent window (if in iframe)
        if (window.parent !== window) {
            window.parent.postMessage({
                type: 'themeChange',
                theme: theme
            }, '*');
        }
    });

    // Listen for theme changes from parent (in case parent changes theme)
    window.addEventListener('message', function(event) {
        if (event.data && event.data.type === 'themeChange') {
            if (event.data.theme === 'light') {
        document.body.classList.add('light-theme');
            } else {
                document.body.classList.remove('light-theme');
            }
            localStorage.setItem('seal_theme', event.data.theme);
        }
    });

    // Load Excel data
    async function loadExcelData() {
        try {
            console.log('Loading Excel data...');
            const response = await fetch('http://localhost:5000/api/excel-data', {
                credentials: 'include' // Include cookies
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const data = await response.json();
            console.log('Excel data received:', data);
            
            if (data.data && Array.isArray(data.data)) {
                excelData = data.data;
                // Populate dropdown
                excelSelect.innerHTML = '<option value="">-- Select from Excel data --</option>';
                excelData.forEach((item, index) => {
                    const option = document.createElement('option');
                    option.value = item.clean_reason;
                    option.textContent = item.clean_reason;
                    option.dataset.category = item.category;
                    excelSelect.appendChild(option);
                });
                console.log(`Loaded ${excelData.length} Excel items`);
                
                // Verify dropdown has options
                if (excelSelect.options.length <= 1) {
                    console.warn('Warning: Dropdown has no options after loading');
                    addMessage('Warning: No Excel data loaded. Please check server logs.', false, true);
                }
            } else {
                console.error('No data array in response:', data);
                addMessage('Error: No Excel data available. Response: ' + JSON.stringify(data), false, true);
            }
        } catch (error) {
            console.error('Error loading Excel data:', error);
            addMessage(`Error loading Excel data: ${error.message}`, false, true);
        }
    }

    // Handle Insert button click - toggle Excel dropdown
    insertButton.addEventListener('click', function(e) {
        e.stopPropagation();
        excelDropdown.classList.toggle('show');
    });

    // Close dropdown when clicking outside
    document.addEventListener('click', function(e) {
        if (!excelDropdown.contains(e.target) && e.target !== insertButton) {
            excelDropdown.classList.remove('show');
        }
    });

    // Handle Excel selection - replace input with new selection
    excelSelect.addEventListener('change', function() {
        const selectedOption = this.options[this.selectedIndex];
        if (selectedOption.value) {
            // Clear and replace the entire input with new selection
            userInput.value = selectedOption.value;
            
            // Focus the input
            userInput.focus();
            
            // Store the actual category
            selectedActualCategory = selectedOption.dataset.category;
            
            // Show the actual category
            if (selectedActualCategory) {
                actualCategoryValue.textContent = selectedActualCategory;
                actualCategoryDisplay.style.display = 'flex';
            } else {
                actualCategoryDisplay.style.display = 'none';
            }
            
            // Close dropdown after selection
            excelDropdown.classList.remove('show');
        } else {
            // Hide category display if no selection
            actualCategoryDisplay.style.display = 'none';
            selectedActualCategory = null;
        }
    });

    // Load Excel data on page load
    loadExcelData();

    // Validate input - should be maximum 8 words and no numbers
    function validateInput(text) {
        const words = text.trim().split(/\s+/).filter(word => word.length > 0);
        const wordCount = words.length;
        
        // Check for numbers
        const hasNumbers = /\d/.test(text);
        
        // if (hasNumbers) {
        //     return { valid: false, error: 'Invalid input: Please enter text only, no numbers allowed.' };
        // }

        // if (/^\s*\d+(\.\d+)?\s*$/.test(input)) {
        //     return {
        //             valid: false,
        //             error: 'Invalid input: input cannot be only a number.'
        //         };
        // }
        
        if (wordCount > 8) {
            return { valid: false, error: `Invalid input: Please enter at most 8 words. You entered ${wordCount} words.` };
        }
        
        return { valid: true };
    }

    // Scroll to bottom helper
    function scrollToBottom() {
        setTimeout(() => {
            chatMessages.scrollTop = chatMessages.scrollHeight;
        }, 100);
    }

    // Add message to chat
    function addMessage(text, isUser, isError = false) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${isUser ? 'user-message' : 'bot-message'}`;
        
        const contentDiv = document.createElement('div');
        contentDiv.className = isError ? 'message-content error-message' : 'message-content';
        
        const textP = document.createElement('p');
        textP.textContent = text;
        contentDiv.appendChild(textP);
        
        messageDiv.appendChild(contentDiv);
        chatMessages.appendChild(messageDiv);
        
        // Scroll to bottom
        scrollToBottom();
        
        return messageDiv;
    }


    // Handle send button click
    sendButton.addEventListener('click', handleSend);

    // Handle Enter key press
    userInput.addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            handleSend();
        }
    });

    // Hide category display when user manually types
    userInput.addEventListener('input', function() {
        // Only hide if the value doesn't match any Excel data
        const currentValue = this.value.trim();
        const matchesExcel = excelData.some(item => item.clean_reason === currentValue);
        if (!matchesExcel && selectedActualCategory) {
            actualCategoryDisplay.style.display = 'none';
            selectedActualCategory = null;
        }
    });

    // Send message and get inference
    async function handleSend() {
        const visitReason = userInput.value.trim();
        
        if (!visitReason) {
            return;
        }
        
        // Validate input
        const validation = validateInput(visitReason);
        if (!validation.valid) {
            // Show error message
            addMessage(validation.error, false, true);
            return;
        }
        
        // Get selected model
        const selectedModel = modelSelect.value;
        
        // Add user message
        addMessage(visitReason, true);
        
        // Clear input
        userInput.value = '';
        
        // Disable input and button while processing
        userInput.disabled = true;
        sendButton.disabled = true;
        
        // Show typing indicator
        const typingDiv = addMessage('Analyzing...', false);
        
        // Store actual category before clearing
        const actualCategory = selectedActualCategory;
        const isFromExcel = !!actualCategory;
        const compareMode = compareModels.checked;
        
        // Clear Excel selection
        excelSelect.value = '';
        selectedActualCategory = null;
        actualCategoryDisplay.style.display = 'none';
        
        // Call backend API
        try {
            if (compareMode) {
                // Compare all models
                const comparisonResults = await compareAllModels(visitReason);
                
                // Remove typing indicator
                typingDiv.remove();
                scrollToBottom();
                
                // Add comparison view
                const botMessageDiv = addMessage('Model Comparison:', false);
                addModelComparison(botMessageDiv, comparisonResults, actualCategory);
            } else {
                // Single model inference
                const inference = await getInferenceFromBackend(visitReason, selectedModel);
                
                // Remove typing indicator
                typingDiv.remove();
                scrollToBottom();
                
                // Add bot response with inference and model indicator
                const botMessageDiv = addMessage(inference, false);
                
                // Add model badge to message
                const contentDiv = botMessageDiv.querySelector('.message-content');
                if (contentDiv) {
                    // Add model badge
                    const modelBadge = document.createElement('div');
                    modelBadge.className = 'model-badge';
                    modelBadge.textContent = selectedModel === 'base' ? 'llama1B' : 'llama1B(SEAL)';
                    modelBadge.classList.add(`model-badge-${selectedModel}`);
                    
                    // Insert badge at the beginning
                    const firstChild = contentDiv.firstChild;
                    if (firstChild) {
                        contentDiv.insertBefore(modelBadge, firstChild);
                    } else {
                        contentDiv.appendChild(modelBadge);
                    }
                    
                    // Add model-specific border color
                    contentDiv.classList.add(`model-prediction-${selectedModel}`);
                }
                
                // If we have actual category from Excel, show comparison
                if (isFromExcel && actualCategory) {
                    const predictedCategory = inference.trim().toLowerCase();
                    const actualCategoryLower = actualCategory.trim().toLowerCase();
                    const isCorrect = predictedCategory === actualCategoryLower;
                    
                    // Replace the message text with just the prediction (no "Predicted:" label)
                    const textP = contentDiv.querySelector('p');
                    if (textP) {
                        textP.textContent = predictedCategory;
                    }
                    
                    // Add comparison section with actual category
                    const comparisonDiv = document.createElement('div');
                    comparisonDiv.className = 'comparison-section';
                    comparisonDiv.style.marginTop = '15px';
                    comparisonDiv.style.padding = '12px';
                    comparisonDiv.style.borderRadius = '8px';
                    comparisonDiv.style.background = isCorrect ? 'rgba(40, 167, 69, 0.1)' : 'rgba(220, 53, 69, 0.1)';
                    comparisonDiv.style.border = `1px solid ${isCorrect ? 'rgba(40, 167, 69, 0.3)' : 'rgba(220, 53, 69, 0.3)'}`;
                    
                    const comparisonText = document.createElement('div');
                    comparisonText.style.fontSize = '14px';
                    comparisonText.style.lineHeight = '1.6';
                    comparisonText.innerHTML = `
                        <div><strong>Actual:</strong> <span style="color: #4a9eff;">${actualCategory}</span></div>
                    `;
                    
                    comparisonDiv.appendChild(comparisonText);
                    
                if (contentDiv) {
                    contentDiv.appendChild(comparisonDiv);
                    scrollToBottom();
                }
            }
            }
        } catch (error) {
            // Remove typing indicator
            typingDiv.remove();
            
            // Handle guardrail rejection (not in medical context)
            if (error.message && error.message.includes('not in medical context')) {
                addMessage('not in medical context', false, true);
            } else {
                // Show error message with better formatting
                const errorMsg = error.message || 'An unknown error occurred';
                addMessage(`Error: ${errorMsg}`, false, true);
                console.error('Error details:', error);
            }
        } finally {
            // Re-enable input and button
            userInput.disabled = false;
            sendButton.disabled = false;
            userInput.focus();
        }
    }

    // Function to compare all models
    async function compareAllModels(visitReason) {
        console.log('Comparing all models for:', visitReason);
        
        try {
            const apiUrl = getApiUrl();
            const response = await fetch(`${apiUrl}/compare-models`, {
                credentials: 'include', // Include cookies
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ 
                    visit_reason: visitReason
                })
            });
            
            if (!response.ok) {
                // Clone the response so we can read it multiple times if needed
                const responseClone = response.clone();
                let errorMessage = `HTTP error! status: ${response.status}`;
                
                try {
                    const errorData = await response.json();
                    console.log('Error response data:', errorData);
                    // Handle different error response formats
                    if (errorData.detail) {
                        errorMessage = errorData.detail;
                    } else if (errorData.error) {
                        errorMessage = errorData.error;
                    } else if (typeof errorData === 'string') {
                        errorMessage = errorData;
                    } else if (errorData.message) {
                        errorMessage = errorData.message;
                    }
                } catch (e) {
                    console.error('Error parsing error response as JSON:', e);
                    // If JSON parsing fails, try to get text from clone
                    try {
                        const errorText = await responseClone.text();
                        console.log('Error response text:', errorText);
                        if (errorText) {
                            // Try to parse as JSON if it looks like JSON
                            if (errorText.trim().startsWith('{')) {
                                try {
                                    const parsed = JSON.parse(errorText);
                                    errorMessage = parsed.detail || parsed.error || parsed.message || errorText;
                                } catch {
                                    errorMessage = errorText;
                                }
                            } else {
                                errorMessage = errorText;
                            }
                        }
                    } catch (textError) {
                        console.error('Error reading error text:', textError);
                    }
                }
                console.error('Throwing error with message:', errorMessage);
                throw new Error(errorMessage);
            }
            
            const data = await response.json();
            return data;
        } catch (error) {
            console.error('Compare models error:', error);
            if (error.message.includes('Failed to fetch') || error.message.includes('NetworkError')) {
                throw new Error('Cannot connect to backend server. Make sure the API server is running on http://localhost:5000');
            }
            throw error;
        }
    }

    // Function to add model comparison view
    function addModelComparison(messageDiv, comparisonResults, actualCategory) {
        const contentDiv = messageDiv.querySelector('.message-content');
        if (!contentDiv) return;
        
        const comparisonContainer = document.createElement('div');
        comparisonContainer.className = 'model-comparison-container';
        comparisonContainer.style.marginTop = '15px';
        
        const results = comparisonResults.results || {};
        const errors = comparisonResults.errors || {};
        
        // Add each model's result side by side
        for (const [modelId, result] of Object.entries(results)) {
            const modelCard = document.createElement('div');
            modelCard.className = 'model-comparison-card';
            
            const predictedCategory = result.prediction.trim().toLowerCase();
            let isCorrect = false;
            if (actualCategory) {
                const actualCategoryLower = actualCategory.trim().toLowerCase();
                isCorrect = predictedCategory === actualCategoryLower;
            }
            
            modelCard.style.background = isCorrect ? 'rgba(40, 167, 69, 0.1)' : 'rgba(220, 53, 69, 0.1)';
            modelCard.style.border = `1px solid ${isCorrect ? 'rgba(40, 167, 69, 0.3)' : 'rgba(220, 53, 69, 0.3)'}`;
            modelCard.style.padding = '12px';
            modelCard.style.borderRadius = '8px';
            modelCard.style.marginBottom = '0';
            
            const modelName = document.createElement('div');
            modelName.style.fontWeight = '600';
            modelName.style.marginBottom = '8px';
            modelName.style.color = '#4a9eff';
            modelName.textContent = result.name;
            
            const prediction = document.createElement('div');
            prediction.style.fontSize = '14px';
            prediction.innerHTML = `<strong>Prediction:</strong> <span style="color: #4a9eff;">${predictedCategory}</span>`;
            
            modelCard.appendChild(modelName);
            modelCard.appendChild(prediction);
            
            comparisonContainer.appendChild(modelCard);
        }
        
        // Show errors if any
        for (const [modelId, error] of Object.entries(errors)) {
            const errorCard = document.createElement('div');
            errorCard.className = 'model-comparison-card';
            errorCard.style.background = 'rgba(220, 53, 69, 0.1)';
            errorCard.style.border = '1px solid rgba(220, 53, 69, 0.3)';
            errorCard.style.padding = '12px';
            errorCard.style.borderRadius = '8px';
            errorCard.style.marginBottom = '0';
            errorCard.innerHTML = `<div style="font-weight: 600; color: #dc3545;">${modelId}</div><div style="font-size: 14px; margin-top: 6px;">Error: ${error}</div>`;
            comparisonContainer.appendChild(errorCard);
        }
        
        contentDiv.appendChild(comparisonContainer);
        
        // Add ground truth below models if available
        if (actualCategory) {
            const groundtruthCard = document.createElement('div');
            groundtruthCard.style.background = 'rgba(74, 158, 255, 0.1)';
            groundtruthCard.style.border = '1px solid rgba(74, 158, 255, 0.3)';
            groundtruthCard.style.padding = '12px';
            groundtruthCard.style.borderRadius = '8px';
            groundtruthCard.style.marginTop = '15px';
            
            const groundtruthTitle = document.createElement('div');
            groundtruthTitle.style.fontWeight = '600';
            groundtruthTitle.style.marginBottom = '8px';
            groundtruthTitle.style.color = '#4a9eff';
            groundtruthTitle.textContent = 'Actual Category:';
            groundtruthCard.appendChild(groundtruthTitle);
            
            const groundtruthValue = document.createElement('div');
            groundtruthValue.style.fontSize = '14px';
            groundtruthValue.style.color = '#4a9eff';
            groundtruthValue.textContent = actualCategory;
            groundtruthCard.appendChild(groundtruthValue);
            
            contentDiv.appendChild(groundtruthCard);
        }
        
        scrollToBottom();
    }

    // Function to connect to backend
    // Get API URL function (reuse from verifySession)
    function getApiUrl() {
        if (window.location.hostname === 'localhost' && window.location.port === '7000') {
            return 'http://localhost:5000/api';
        }
        return `${window.location.origin}/api`;
    }
    
    async function getInferenceFromBackend(visitReason, modelType) {
        console.log('Sending request to backend:', { visit_reason: visitReason, model: modelType });
        
        try {
            const apiUrl = getApiUrl();
            const response = await fetch(`${apiUrl}/inference`, {
                credentials: 'include', // Include cookies
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ 
                    visit_reason: visitReason,
                    model: modelType 
                })
            });
            
            console.log('Response status:', response.status);
            
            // Check for authentication errors
            if (response.status === 401) {
                redirectToLogin();
                throw new Error('Session expired. Please login again.');
            }
            
            if (!response.ok) {
                const errorData = await response.json().catch(() => ({ detail: 'Unknown error' }));
                // Handle guardrail rejection
                if (errorData.detail && errorData.detail.includes('not in medical context')) {
                    throw new Error('not in medical context');
                }
                throw new Error(errorData.detail || errorData.error || `HTTP error! status: ${response.status}`);
            }
            
            const data = await response.json();
            console.log('Response data:', data);
            
            return data.inference;
        } catch (error) {
            console.error('Fetch error:', error);
            if (error.message.includes('Failed to fetch') || error.message.includes('NetworkError')) {
                throw new Error('Cannot connect to backend server. Make sure the API server is running on http://localhost:5000');
            }
            throw error;
        }
    }
});

