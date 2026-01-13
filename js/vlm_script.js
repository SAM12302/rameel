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

// Get API URL - use same origin or detect based on port
function getApiUrl() {
    if (window.location.hostname === 'localhost' && window.location.port === '7000') {
        return 'http://localhost:5000/api';
    }
    return `${window.location.origin}/api`;
}

// Session verification function
async function verifySession() {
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
    const sendButton = document.getElementById('sendButton');
    const insertButton = document.getElementById('insertButton');
    const uploadButton = document.getElementById('uploadButton');
    const imageUpload = document.getElementById('imageUpload');
    const modelSelect = document.getElementById('modelSelect');
    const compareModels = document.getElementById('compareModels');
    const excelSelect = document.getElementById('excelSelect');
    const excelDropdown = document.getElementById('excelDropdown');
    const selectedImage = document.getElementById('selectedImage');
    const imagePlaceholder = document.getElementById('imagePlaceholder');
    const imageWrapper = document.getElementById('imageWrapper');
    const zoomButton = document.getElementById('zoomButton');
    const groundtruthValue = document.getElementById('groundtruthValue');
    const themeToggle = document.getElementById('themeToggle');

    if (!chatMessages || !sendButton || !insertButton || !modelSelect || !compareModels || !excelSelect || !excelDropdown || !selectedImage || !imagePlaceholder || !imageWrapper || !zoomButton || !groundtruthValue || !themeToggle) {
        console.error('Required elements not found');
        return;
    }
    
    // Upload button and input are optional (for image upload feature)
    if (!uploadButton || !imageUpload) {
        console.warn('Upload elements not found, upload feature disabled');
    }

    let excelData = [];
    let selectedImagePath = null;
    let selectedGroundtruth = null;
    let selectedGroundtruthFields = null;
    let isProcessing = false; // Track if inference is in process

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
    
    // Notify parent on load
    if (window.parent !== window) {
        setTimeout(() => {
            window.parent.postMessage({
                type: 'themeChange',
                theme: savedTheme === 'light' ? 'light' : 'dark'
            }, '*');
        }, 100);
    }

    // Load Excel data
    async function loadExcelData() {
        try {
            console.log('Loading VLM Excel data...');
            const apiUrl = getApiUrl();
            console.log('API URL:', apiUrl);
            
            const response = await fetch(`${apiUrl}/vlm-excel-data`, {
                method: 'GET',
                credentials: 'include', // Include cookies
                cache: 'no-store'
            });
            
            console.log('VLM Excel response status:', response.status);
            
            // Check for authentication errors
            if (response.status === 401) {
                console.error('Authentication failed for VLM Excel data');
                redirectToLogin();
                throw new Error('Session expired. Please login again.');
            }
            
            if (!response.ok) {
                const errorText = await response.text();
                console.error('VLM Excel data error response:', errorText);
                throw new Error(`HTTP error! status: ${response.status}, message: ${errorText}`);
            }
            
            const data = await response.json();
            console.log('VLM Excel data received:', data);
            console.log('Data type:', typeof data);
            console.log('Has data property:', 'data' in data);
            console.log('Data.data is array:', Array.isArray(data.data));
            
            if (data && data.data && Array.isArray(data.data)) {
                excelData = data.data;
                console.log(`Processing ${excelData.length} Excel items`);
                
                // Populate dropdown
                excelSelect.innerHTML = '<option value="">-- Select from Excel data --</option>';
                
                excelData.forEach((item, index) => {
                    try {
                        const option = document.createElement('option');
                        const imagePath = item.image_path || item.image_filename || '';
                        const imageFilename = item.image_filename || item.image_path || `Image ${item.index || index}`;
                        
                        option.value = imagePath;
                        option.textContent = imageFilename;
                        option.dataset.groundtruthFields = JSON.stringify(item.groundtruth_fields || {});
                        option.dataset.imagePath = imagePath;
                        
                        excelSelect.appendChild(option);
                    } catch (itemError) {
                        console.error(`Error processing item ${index}:`, itemError, item);
                    }
                });
                
                console.log(`Loaded ${excelData.length} VLM Excel items into dropdown`);
                console.log(`Dropdown now has ${excelSelect.options.length} options`);
                
                // Verify dropdown has options
                if (excelSelect.options.length <= 1) {
                    console.warn('Warning: Dropdown has no options after loading');
                    addMessage('Warning: No Excel data loaded. Please check server logs.', false, true);
                } else {
                    console.log('Excel data loaded successfully');
                }
            } else {
                console.error('Invalid data format:', data);
                console.error('Expected: { data: [...] }');
                console.error('Received:', JSON.stringify(data));
                addMessage('Error: Invalid Excel data format. Response: ' + JSON.stringify(data).substring(0, 200), false, true);
            }
        } catch (error) {
            console.error('Error loading Excel data:', error);
            console.error('Error stack:', error.stack);
            addMessage(`Error loading Excel data: ${error.message}`, false, true);
        }
    }

    // Handle Insert button click - toggle Excel dropdown
    insertButton.addEventListener('click', function(e) {
        e.stopPropagation();
        // Disable if processing
        if (isProcessing) {
            addMessage('Please wait for the current inference to complete.', false, true);
            return;
        }
        excelDropdown.classList.toggle('show');
        
        // Log for debugging
        console.log('Excel dropdown toggled. Options count:', excelSelect.options.length);
        console.log('Excel data loaded:', excelData.length);
        
        // If no data, try reloading
        if (excelData.length === 0 && excelSelect.options.length <= 1) {
            console.log('No Excel data found, attempting to reload...');
            loadExcelData();
        }
    });

    // Close dropdown when clicking outside
    document.addEventListener('click', function(e) {
        if (!excelDropdown.contains(e.target) && e.target !== insertButton) {
            excelDropdown.classList.remove('show');
        }
    });

    // Get zoom modal elements
    const zoomModal = document.getElementById('zoomModal');
    const zoomModalImage = document.getElementById('zoomModalImage');
    const zoomModalClose = document.getElementById('zoomModalClose');
    const zoomModalContent = zoomModal ? zoomModal.querySelector('.zoom-modal-content') : null;
    const zoomInBtn = document.getElementById('zoomInBtn');
    const zoomOutBtn = document.getElementById('zoomOutBtn');
    const zoomResetBtn = document.getElementById('zoomResetBtn');
    const zoomSelectBtn = document.getElementById('zoomSelectBtn');
    const zoomSelection = document.getElementById('zoomSelection');
    
    // Zoom state
    let zoomState = {
        scale: 1,
        translateX: 0,
        translateY: 0,
        isDragging: false,
        isSelecting: false,
        selectionMode: false,
        startX: 0,
        startY: 0,
        lastX: 0,
        lastY: 0,
        selectionStartX: 0,
        selectionStartY: 0
    };
    
    // Zoom functionality
    function openZoomModal() {
        if (!zoomModal || !zoomModalImage || !zoomModalContent) {
            console.warn('Zoom modal elements not found');
            return;
        }
        if (selectedImage.src && selectedImage.src !== '') {
            // Get the fixed container dimensions
            const containerRect = zoomModalContent.getBoundingClientRect();
            const containerWidth = containerRect.width || 1200;
            const containerHeight = containerRect.height || 800;
            
            // Set fixed dimensions to match container
            zoomModalImage.style.width = containerWidth + 'px';
            zoomModalImage.style.height = containerHeight + 'px';
            zoomModalImage.style.objectFit = 'contain';
            zoomModalImage.style.maxWidth = 'none';
            zoomModalImage.style.maxHeight = 'none';
            
            zoomModalImage.src = selectedImage.src;
            zoomModal.classList.add('active');
            document.body.style.overflow = 'hidden';
            
            // Reset zoom state
            resetZoomState();
            
            // Wait for image to load and ensure fixed size
            zoomModalImage.onload = function() {
                // Re-get container dimensions in case they changed
                const rect = zoomModalContent.getBoundingClientRect();
                const width = rect.width || 1200;
                const height = rect.height || 800;
                
                // Ensure fixed size is maintained
                zoomModalImage.style.width = width + 'px';
                zoomModalImage.style.height = height + 'px';
                zoomModalImage.style.objectFit = 'contain';
                resetZoomState();
            };
        }
    }
    
    function closeZoomModal() {
        if (!zoomModal) {
            return;
        }
        zoomModal.classList.remove('active');
        document.body.style.overflow = '';
        resetZoomState();
    }
    
    function resetZoomState() {
        zoomState.scale = 1;
        zoomState.translateX = 0;
        zoomState.translateY = 0;
        zoomState.isDragging = false;
        zoomState.isSelecting = false;
        zoomState.selectionMode = false;
        updateImageTransform();
        if (zoomSelection) {
            zoomSelection.classList.remove('active');
        }
        if (zoomModalImage) {
            zoomModalImage.classList.remove('selecting');
        }
        if (zoomSelectBtn) {
            zoomSelectBtn.style.background = 'rgba(26, 26, 26, 0.9)';
        }
    }
    
    function updateImageTransform() {
        if (!zoomModalImage) return;
        zoomModalImage.style.transform = `translate(${zoomState.translateX}px, ${zoomState.translateY}px) scale(${zoomState.scale})`;
    }
    
    function zoomIn() {
        zoomState.scale = Math.min(zoomState.scale * 1.2, 5);
        updateImageTransform();
    }
    
    function zoomOut() {
        zoomState.scale = Math.max(zoomState.scale / 1.2, 0.5);
        updateImageTransform();
    }
    
    function resetZoom() {
        resetZoomState();
    }
    
    function toggleSelectionMode() {
        zoomState.selectionMode = !zoomState.selectionMode;
        if (zoomModalImage) {
            if (zoomState.selectionMode) {
                zoomModalImage.classList.add('selecting');
                if (zoomSelectBtn) {
                    zoomSelectBtn.style.background = 'rgba(74, 158, 255, 0.3)';
                }
            } else {
                zoomModalImage.classList.remove('selecting');
                if (zoomSelectBtn) {
                    zoomSelectBtn.style.background = 'rgba(26, 26, 26, 0.9)';
                }
                if (zoomSelection) {
                    zoomSelection.classList.remove('active');
                }
            }
        }
    }
    
    // Pan functionality (right-click and drag to move)
    if (zoomModalImage) {
        zoomModalImage.addEventListener('mousedown', function(e) {
            // Right-click (button 2) for panning
            if (e.button === 2) {
                // Start panning with right-click
                zoomState.isDragging = true;
                zoomState.lastX = e.clientX;
                zoomState.lastY = e.clientY;
                if (zoomModal) {
                    zoomModal.classList.add('grabbing');
                }
                if (zoomModalImage) {
                    zoomModalImage.classList.add('dragging');
                }
                e.preventDefault();
                e.stopPropagation();
                return;
            }
            
            // Left-click for selection mode
            if (zoomState.selectionMode && e.button === 0) {
                // Start selection
                zoomState.isSelecting = true;
                const rect = zoomModalContent.getBoundingClientRect();
                zoomState.selectionStartX = e.clientX - rect.left;
                zoomState.selectionStartY = e.clientY - rect.top;
                if (zoomSelection) {
                    zoomSelection.style.left = zoomState.selectionStartX + 'px';
                    zoomSelection.style.top = zoomState.selectionStartY + 'px';
                    zoomSelection.style.width = '0px';
                    zoomSelection.style.height = '0px';
                    zoomSelection.classList.add('active');
                }
                e.preventDefault();
                e.stopPropagation();
            }
        });
        
        // Also handle right-click on the modal content area
        if (zoomModalContent) {
            zoomModalContent.addEventListener('mousedown', function(e) {
                if (e.button === 2) {
                    // Right-click for panning anywhere in the content area
                    zoomState.isDragging = true;
                    zoomState.lastX = e.clientX;
                    zoomState.lastY = e.clientY;
                    if (zoomModal) {
                        zoomModal.classList.add('grabbing');
                    }
                    if (zoomModalImage) {
                        zoomModalImage.classList.add('dragging');
                    }
                    e.preventDefault();
                    e.stopPropagation();
                }
            });
        }
        
        // Mouse move handler for panning and selection
        document.addEventListener('mousemove', function(e) {
            if (zoomState.isDragging) {
                const deltaX = e.clientX - zoomState.lastX;
                const deltaY = e.clientY - zoomState.lastY;
                zoomState.translateX += deltaX;
                zoomState.translateY += deltaY;
                zoomState.lastX = e.clientX;
                zoomState.lastY = e.clientY;
                updateImageTransform();
            } else if (zoomState.isSelecting && zoomSelection && zoomModalContent) {
                const rect = zoomModalContent.getBoundingClientRect();
                const currentX = e.clientX - rect.left;
                const currentY = e.clientY - rect.top;
                const width = currentX - zoomState.selectionStartX;
                const height = currentY - zoomState.selectionStartY;
                zoomSelection.style.left = Math.min(zoomState.selectionStartX, currentX) + 'px';
                zoomSelection.style.top = Math.min(zoomState.selectionStartY, currentY) + 'px';
                zoomSelection.style.width = Math.abs(width) + 'px';
                zoomSelection.style.height = Math.abs(height) + 'px';
            }
        });
        
        // Mouse up handler - works for both left and right mouse buttons
        document.addEventListener('mouseup', function(e) {
            if (zoomState.isDragging) {
                zoomState.isDragging = false;
                if (zoomModal) {
                    zoomModal.classList.remove('grabbing');
                }
                if (zoomModalImage) {
                    zoomModalImage.classList.remove('dragging');
                }
            }
            if (zoomState.isSelecting) {
                zoomState.isSelecting = false;
                // Selection is complete, you can add callback here if needed
                if (zoomSelection) {
                    console.log('Selection completed:', {
                        x: parseFloat(zoomSelection.style.left),
                        y: parseFloat(zoomSelection.style.top),
                        width: parseFloat(zoomSelection.style.width),
                        height: parseFloat(zoomSelection.style.height)
                    });
                }
            }
        });
        
        document.addEventListener('mouseup', function() {
            if (zoomState.isDragging) {
                zoomState.isDragging = false;
                if (zoomModal) {
                    zoomModal.classList.remove('grabbing');
                }
                if (zoomModalImage) {
                    zoomModalImage.classList.remove('dragging');
                }
            }
            if (zoomState.isSelecting) {
                zoomState.isSelecting = false;
                // Selection is complete, you can add callback here if needed
            }
        });
    }
    
    // Zoom controls
    if (zoomInBtn) {
        zoomInBtn.addEventListener('click', function(e) {
            e.stopPropagation();
            zoomIn();
        });
    }
    
    if (zoomOutBtn) {
        zoomOutBtn.addEventListener('click', function(e) {
            e.stopPropagation();
            zoomOut();
        });
    }
    
    if (zoomResetBtn) {
        zoomResetBtn.addEventListener('click', function(e) {
            e.stopPropagation();
            resetZoom();
        });
    }
    
    if (zoomSelectBtn) {
        zoomSelectBtn.addEventListener('click', function(e) {
            e.stopPropagation();
            toggleSelectionMode();
        });
    }
    
    // Zoom button click
    if (zoomButton) {
        zoomButton.addEventListener('click', function(e) {
            e.stopPropagation();
            openZoomModal();
        });
    }
    
    // Image click to zoom
    if (selectedImage) {
        selectedImage.addEventListener('click', function() {
            openZoomModal();
        });
    }
    
    // Close modal on button click
    if (zoomModalClose) {
        zoomModalClose.addEventListener('click', function(e) {
            e.stopPropagation();
            closeZoomModal();
        });
    }
    
    // Close modal on background click (but not on image or controls)
    if (zoomModal) {
        zoomModal.addEventListener('click', function(e) {
            if (e.target === zoomModal || e.target === zoomModalContent) {
                closeZoomModal();
            }
        });
    }
    
    // Close modal on ESC key
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape' && zoomModal && zoomModal.classList.contains('active')) {
            closeZoomModal();
        }
    });
    
    // Prevent context menu on zoom modal image (but allow right-click for panning)
    if (zoomModalImage) {
        zoomModalImage.addEventListener('contextmenu', function(e) {
            e.preventDefault();
        });
    }
    
    // Also prevent context menu on modal content
    if (zoomModalContent) {
        zoomModalContent.addEventListener('contextmenu', function(e) {
            e.preventDefault();
        });
    }
    
    // Mouse wheel zoom
    if (zoomModal) {
        zoomModal.addEventListener('wheel', function(e) {
            if (!zoomModal.classList.contains('active')) return;
            e.preventDefault();
            const delta = e.deltaY > 0 ? 0.9 : 1.1;
            zoomState.scale = Math.max(0.5, Math.min(zoomState.scale * delta, 5));
            updateImageTransform();
        }, { passive: false });
    }
    
    // Get upload wrapper for drag and drop
    const uploadWrapper = document.querySelector('.upload-button-wrapper');
    
    // Handle Upload button click - trigger file input (if available)
    if (uploadButton && imageUpload) {
        uploadButton.addEventListener('click', function() {
            // Disable if processing
            if (isProcessing) {
                addMessage('Please wait for the current inference to complete.', false, true);
                return;
            }
            imageUpload.click();
        });
        
        // Handle drag and drop on the wrapper
        if (uploadWrapper) {
            // Prevent default drag behaviors
            ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
                uploadWrapper.addEventListener(eventName, function(e) {
                    e.preventDefault();
                    e.stopPropagation();
                });
            });
            
            // Highlight drop zone when dragging over
            uploadWrapper.addEventListener('dragenter', function(e) {
                if (isProcessing) {
                    e.preventDefault();
                    e.stopPropagation();
                    return;
                }
                if (!isProcessing) {
                    uploadWrapper.style.borderColor = '#4a9eff';
                    uploadWrapper.style.background = 'rgba(74, 158, 255, 0.1)';
                }
            });
            
            uploadWrapper.addEventListener('dragover', function(e) {
                if (isProcessing) {
                    e.preventDefault();
                    e.stopPropagation();
                    return;
                }
            });
            
            uploadWrapper.addEventListener('dragleave', function(e) {
                if (isProcessing) {
                    e.preventDefault();
                    e.stopPropagation();
                    return;
                }
                if (!isProcessing) {
                    uploadWrapper.style.borderColor = '#2a2a2a';
                    uploadWrapper.style.background = 'transparent';
                }
            });
            
            // Handle dropped files
            uploadWrapper.addEventListener('drop', function(e) {
                e.preventDefault();
                e.stopPropagation();
                
                if (isProcessing) {
                    addMessage('Please wait for the current inference to complete.', false, true);
                    uploadWrapper.style.borderColor = '#2a2a2a';
                    uploadWrapper.style.background = 'transparent';
                    return;
                }
                
                uploadWrapper.style.borderColor = '#2a2a2a';
                uploadWrapper.style.background = 'transparent';
                
                const files = e.dataTransfer.files;
                if (files.length > 0) {
                    const file = files[0];
                    
                    // Validate file type - must be an image
                    const validImageTypes = ['image/jpeg', 'image/jpg', 'image/png', 'image/gif', 'image/webp', 'image/bmp'];
                    if (!validImageTypes.includes(file.type)) {
                        addMessage('Error: Please drop a valid image file (JPEG, PNG, GIF, WebP, or BMP).', false, true);
                        return;
                    }
                    
                    // Validate file size (max 10MB)
                    const maxSize = 10 * 1024 * 1024; // 10MB
                    if (file.size > maxSize) {
                        addMessage('Error: Image file is too large. Maximum size is 10MB.', false, true);
                        return;
                    }
                    
                    // Create a FileList-like object and trigger the file input change event
                    const dataTransfer = new DataTransfer();
                    dataTransfer.items.add(file);
                    imageUpload.files = dataTransfer.files;
                    
                    // Trigger the change event to use existing upload logic
                    const changeEvent = new Event('change', { bubbles: true });
                    imageUpload.dispatchEvent(changeEvent);
                }
            });
            
            // Also allow clicking the wrapper to trigger file input
            uploadWrapper.addEventListener('click', function(e) {
                // Only trigger if not clicking the button itself
                if (e.target !== uploadButton && !uploadButton.contains(e.target)) {
                    if (!isProcessing) {
                        imageUpload.click();
                    } else {
                        addMessage('Please wait for the current inference to complete.', false, true);
                    }
                }
            });
        }

        // Handle file selection and validation
        imageUpload.addEventListener('change', async function(e) {
        // Disable if processing
        if (isProcessing) {
            e.target.value = '';
            addMessage('Please wait for the current inference to complete.', false, true);
            return;
        }
        
        const file = e.target.files[0];
        if (!file) return;

        // Validate file type - must be an image
        const validImageTypes = ['image/jpeg', 'image/jpg', 'image/png', 'image/gif', 'image/webp', 'image/bmp'];
        if (!validImageTypes.includes(file.type)) {
            addMessage('Error: Please select a valid image file (JPEG, PNG, GIF, WebP, or BMP).', false, true);
            e.target.value = ''; // Clear the input
            selectedImagePath = null; // Clear selected image path
            imageWrapper.style.display = 'none';
            imagePlaceholder.style.display = 'flex';
            return;
        }

        // Validate file size (max 10MB)
        const maxSize = 10 * 1024 * 1024; // 10MB
        if (file.size > maxSize) {
            addMessage('Error: Image file is too large. Maximum size is 10MB.', false, true);
            e.target.value = '';
            selectedImagePath = null; // Clear selected image path
            imageWrapper.style.display = 'none';
            imagePlaceholder.style.display = 'flex';
            return;
        }

        // Show loading message
        const loadingMsg = addMessage('Uploading image...', false);

        try {
            // Create FormData to send file
            const formData = new FormData();
            formData.append('image', file);

            // Upload file to backend
            const apiUrl = getApiUrl();
            const response = await fetch(`${apiUrl}/vlm-upload-image`, {
                method: 'POST',
                credentials: 'include', // Include cookies
                body: formData
                // Note: Don't set Content-Type header - browser will set it automatically with boundary
            });
            
            // Check for authentication errors
            if (response.status === 401) {
                redirectToLogin();
                throw new Error('Session expired. Please login again.');
            }

            // Check if response is ok before parsing JSON
            if (!response.ok) {
                let errorMessage = 'Failed to upload image';
                try {
                    const errorData = await response.json();
                    errorMessage = errorData.detail || errorData.error || errorMessage;
                } catch (e) {
                    errorMessage = `Server error: ${response.status} ${response.statusText}`;
                }
                throw new Error(errorMessage);
            }

            const data = await response.json();

            // Remove loading message
            loadingMsg.remove();

            // Store the uploaded image path
            selectedImagePath = data.image_path;
            selectedGroundtruth = null; // No ground truth for uploaded images
            selectedGroundtruthFields = null;

            // Display the uploaded image
            // For uploaded images, serve from FastAPI route
            // For Excel images, use relative path: ../images/filename.jpg
            let adjustedPath;
            if (data.image_path && data.image_path.startsWith('uploads/')) {
                // Use the filename from response if available, otherwise extract from image_path
                const filename = data.filename || data.image_path.replace('uploads/', '');
                const apiUrl = getApiUrl();
                // Ensure we use full absolute URL for uploaded images
                // FastAPI route is /api/uploads/{filename}
                // getApiUrl() returns full URL like "http://localhost:5000/api"
                adjustedPath = `${apiUrl}/uploads/${filename}`;
                console.log('Upload response data:', data);
                console.log('API URL:', apiUrl);
                console.log('Constructed image URL:', adjustedPath);
                console.log('Using filename:', filename);
                console.log('Window location:', window.location.href);
            } else if (data.image_path && data.image_path.startsWith('images/')) {
                adjustedPath = '../' + data.image_path;
            } else {
                adjustedPath = data.image_path;
            }
            
            // Set image source and display
            selectedImage.onerror = function() {
                console.error('Failed to load uploaded image:', adjustedPath);
                console.error('Image path from backend:', data.image_path);
                console.error('Constructed URL:', adjustedPath);
                addMessage(`Error: Could not load image. Check console for details.`, false, true);
                selectedImagePath = null; // Clear selected image path
                selectedGroundtruth = null;
                selectedGroundtruthFields = null;
                imageWrapper.style.display = 'none';
                imagePlaceholder.style.display = 'flex';
                groundtruthValue.textContent = '--';
            };
            
            selectedImage.onload = function() {
                console.log('Uploaded image loaded successfully:', adjustedPath);
            };
            
            selectedImage.src = adjustedPath;
            imageWrapper.style.display = 'flex';
            imagePlaceholder.style.display = 'none';
            
            // Set zoom image source
            if (zoomModalImage) {
                zoomModalImage.src = adjustedPath;
            }

            // Clear ground truth - no ground truth for uploaded images (not from Excel)
            groundtruthValue.textContent = '--';

            // Clear Excel selection if any
            if (excelSelect) {
                excelSelect.value = '';
            }

            addMessage(`Image uploaded: ${file.name} (your own image)`, false);
        } catch (error) {
            loadingMsg.remove();
            addMessage(`Error uploading image: ${error.message}`, false, true);
            e.target.value = ''; // Clear the input
            selectedImagePath = null; // Clear selected image path
            selectedGroundtruth = null;
            selectedGroundtruthFields = null;
            imageWrapper.style.display = 'none';
            imagePlaceholder.style.display = 'flex';
            groundtruthValue.textContent = '--';
        }
        });
    }

    // Handle Excel selection - load image and groundtruth
    excelSelect.addEventListener('change', function() {
        // Disable if processing - prevent any selection
        if (isProcessing) {
            this.value = '';
            addMessage('Please wait for the current inference to complete.', false, true);
            return;
        }
        
        // Double check - if somehow processing started, prevent selection
        if (isProcessing) {
            this.value = '';
            return;
        }
        
        const selectedOption = this.options[this.selectedIndex];
        if (selectedOption.value) {
            const imagePath = selectedOption.dataset.imagePath || selectedOption.value;
            const groundtruthFieldsJson = selectedOption.dataset.groundtruthFields || '{}';
            
            // Parse groundtruth fields
            try {
                selectedGroundtruthFields = JSON.parse(groundtruthFieldsJson);
            } catch (e) {
                console.error('Error parsing groundtruth fields:', e);
                selectedGroundtruthFields = {};
            }
            
            // Store selected data
            selectedImagePath = imagePath;
            selectedGroundtruth = selectedGroundtruthFields; // Store as object
            
            // Clear uploaded image input if any
            if (imageUpload) {
                imageUpload.value = '';
            }
            
            // Display image - adjust path for html/ directory structure
            if (imagePath) {
                // Backend returns "images/filename.jpg", but HTML is in html/ directory
                // So we need "../images/filename.jpg"
                const adjustedPath = imagePath.startsWith('images/') 
                    ? '../' + imagePath 
                    : imagePath;
                
                // Handle image load error
                selectedImage.onerror = function() {
                    console.error('Failed to load image:', adjustedPath);
                    addMessage(`Error: Could not load image ${imagePath}`, false, true);
                    imageWrapper.style.display = 'none';
                    imagePlaceholder.style.display = 'flex';
                };
                
                // Handle successful image load
                selectedImage.onload = function() {
                    console.log('Image loaded successfully:', adjustedPath);
                };
                
                // Set image source and display
                selectedImage.src = adjustedPath;
                imageWrapper.style.display = 'flex';
                imagePlaceholder.style.display = 'none';
                
                // Set zoom image source
                if (zoomModalImage) {
                    zoomModalImage.src = adjustedPath;
                }
                
                // Add message that image was selected from Excel
                const imageFilename = imagePath.split('/').pop() || 'image';
                addMessage(`Image uploaded: ${imageFilename} (from Excel)`, false);
            } else {
                imageWrapper.style.display = 'none';
                imagePlaceholder.style.display = 'flex';
            }
            
            // Display all groundtruth fields
            console.log('Displaying groundtruth fields:', selectedGroundtruthFields);
            displayGroundtruthFields(selectedGroundtruthFields);
            
            // Close dropdown after selection
            excelDropdown.classList.remove('show');
        } else {
            // Reset if no selection
            imageWrapper.style.display = 'none';
            imagePlaceholder.style.display = 'flex';
            groundtruthValue.textContent = '--';
            selectedImagePath = null;
            selectedGroundtruth = null;
            selectedGroundtruthFields = null;
        }
    });
    
    // Function to display all groundtruth fields
    function displayGroundtruthFields(fields) {
        if (!fields || typeof fields !== 'object' || Object.keys(fields).length === 0) {
            groundtruthValue.textContent = '--';
            return;
        }
        
        // Create formatted HTML for all fields
        let html = '';
        for (const [key, value] of Object.entries(fields)) {
            if (value && value.toString().trim() !== '' && value.toString().toLowerCase() !== 'nan') {
                html += `<div style="margin-bottom: 8px;"><strong style="color: #a0a0a0; font-size: 13px;">${key}:</strong><br><span style="color: #4a9eff; font-size: 15px;">${value}</span></div>`;
            }
        }
        
        if (html === '') {
            groundtruthValue.textContent = '--';
        } else {
            groundtruthValue.innerHTML = html;
        }
    }

    // Load Excel data on page load
    loadExcelData();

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
        
        scrollToBottom();
        
        return messageDiv;
    }

    // Handle send button click
    sendButton.addEventListener('click', handleSend);

    // Send message and get inference
    async function handleSend() {
        if (!selectedImagePath) {
            addMessage('Please select an image from Excel or upload your own image first.', false, true);
            return;
        }
        
        // Check if already processing
        if (isProcessing) {
            addMessage('Please wait for the current inference to complete.', false, true);
            return;
        }
        
        // Get selected model
        const selectedModel = modelSelect.value;
        const compareMode = compareModels.checked;
        
        // Set processing flag
        isProcessing = true;
        
        // Close Excel dropdown if open
        if (excelDropdown) {
            excelDropdown.classList.remove('show');
        }
        
        // Disable buttons and inputs
        sendButton.disabled = true;
        insertButton.disabled = true;
        uploadButton.disabled = true;
        if (excelSelect) {
            excelSelect.disabled = true;
            excelSelect.style.pointerEvents = 'none';
            excelSelect.style.opacity = '0.5';
            excelSelect.value = ''; // Clear any pending selection
        }
        if (uploadWrapper) {
            uploadWrapper.style.pointerEvents = 'none';
            uploadWrapper.style.opacity = '0.5';
            uploadWrapper.style.cursor = 'not-allowed';
        }
        
        // Add user message
        addMessage(`Analyzing image: ${selectedImagePath.split('/').pop()}`, true);
        
        // Show typing indicator
        const typingDiv = addMessage('Analyzing image...', false);
        
            try {
                if (compareMode) {
                // Compare all models
                const comparisonResults = await compareAllVLMModels(selectedImagePath);
                
                // Remove typing indicator
                typingDiv.remove();
                scrollToBottom();
                
                // Check SEAL model output for criteria - if SEAL has 2+ "na", show invalid for both and don't show predictions
                const sealResult = comparisonResults.results?.seal;
                if (sealResult && sealResult.prediction) {
                    const sealCriteriaCheck = checkImageCriteria(sealResult.prediction);
                    if (!sealCriteriaCheck.meetsCriteria) {
                        // SEAL model has 2+ "na" - show invalid message for both, no predictions
                        const botMessageDiv = addMessage('', false);
                        const contentDiv = botMessageDiv.querySelector('.message-content');
                        if (contentDiv) {
                            const warningDiv = document.createElement('div');
                            const isLightTheme = document.body.classList.contains('light-theme');
                            const textColor = isLightTheme ? '#000000' : '#ffc107';
                            warningDiv.style.cssText = `padding: 12px; background: rgba(255, 193, 7, 0.15); border: 2px solid rgba(255, 193, 7, 0.5); border-radius: 8px; color: ${textColor}; font-weight: 500;`;
                            warningDiv.textContent = '⚠️ Invalid: Please insert driving license';
                            contentDiv.appendChild(warningDiv);
                        }
                        return; // Don't show any predictions
                    }
                }
                
                // Add comparison view (only if SEAL is valid)
                const botMessageDiv = addMessage('Model Comparison:', false);
                addModelComparison(botMessageDiv, comparisonResults, selectedGroundtruthFields);
            } else {
                // Single model inference
                const inference = await getVLMInference(selectedImagePath, selectedModel);
                
                // Remove typing indicator
                typingDiv.remove();
                scrollToBottom();
                
                // Check if image meets criteria
                const criteriaCheck = checkImageCriteria(inference);
                
                // Only show prediction if image meets criteria
                if (!criteriaCheck.meetsCriteria) {
                    // Image doesn't meet criteria - show invalid message
                    const botMessageDiv = addMessage('', false);
                    const contentDiv = botMessageDiv.querySelector('.message-content');
                    if (contentDiv) {
                        const warningDiv = document.createElement('div');
                        const isLightTheme = document.body.classList.contains('light-theme');
                        const textColor = isLightTheme ? '#000000' : '#ffc107';
                        warningDiv.style.cssText = `padding: 12px; background: rgba(255, 193, 7, 0.15); border: 2px solid rgba(255, 193, 7, 0.5); border-radius: 8px; color: ${textColor}; font-weight: 500;`;
                        warningDiv.textContent = '⚠️ Invalid: Please insert driving license';
                        contentDiv.appendChild(warningDiv);
                    }
                    return;
                }
                
                // Helper function to format JSON prediction
                function formatPrediction(predictionText) {
                    try {
                        // Try to parse as JSON
                        const parsed = JSON.parse(predictionText);
                        // Format it nicely
                        let formatted = '';
                        for (const [key, value] of Object.entries(parsed)) {
                            formatted += `<div style="margin-top: 6px;"><strong style="color: #a0a0a0; font-size: 12px; text-transform: capitalize;">${key.replace(/_/g, ' ')}:</strong> <span style="color: #4a9eff;">${value}</span></div>`;
                        }
                        return formatted;
                    } catch (e) {
                        // If not JSON, return as is
                        return `<span style="color: #4a9eff;">${predictionText}</span>`;
                    }
                }
                
                // Add bot response with inference and model indicator
                const botMessageDiv = addMessage('', false);
                
                const contentDiv = botMessageDiv.querySelector('.message-content');
                if (contentDiv) {
                    // Clear default content
                    contentDiv.innerHTML = '';
                    
                    // Add model badge
                    const modelBadge = document.createElement('div');
                    modelBadge.className = 'model-badge';
                    modelBadge.textContent = selectedModel === 'base' ? 'Qwen3-vl:2b' : 'Qwen3_vl(SEAL)';
                    modelBadge.classList.add(`model-badge-${selectedModel}`);
                    contentDiv.appendChild(modelBadge);
                    
                    // Add formatted prediction
                    const predictionDiv = document.createElement('div');
                    predictionDiv.style.marginTop = '12px';
                    predictionDiv.style.fontSize = '14px';
                    predictionDiv.style.lineHeight = '1.8';
                    predictionDiv.innerHTML = formatPrediction(inference);
                    contentDiv.appendChild(predictionDiv);
                    
                    // Add model-specific border color
                    contentDiv.classList.add(`model-prediction-${selectedModel}`);
                    
                    // Only show ground truth if NOT from Excel (i.e., uploaded image)
                    // If selectedGroundtruthFields exists, it means it's from Excel, so don't show ground truth
                    const isFromExcel = selectedGroundtruthFields && Object.keys(selectedGroundtruthFields).length > 0;
                    
                    // Don't show ground truth for Excel selections
                    // Ground truth is only shown for uploaded images (which don't have selectedGroundtruthFields)
                }
            }
        } catch (error) {
            // Remove typing indicator
            typingDiv.remove();
            
            // Show error message
            addMessage(`Error: ${error.message}`, false, true);
        } finally {
            // Re-enable buttons and inputs
            isProcessing = false;
            sendButton.disabled = false;
            insertButton.disabled = false;
            uploadButton.disabled = false;
            if (excelSelect) {
                excelSelect.disabled = false;
                excelSelect.style.pointerEvents = 'auto';
                excelSelect.style.opacity = '1';
            }
            if (uploadWrapper) {
                uploadWrapper.style.pointerEvents = 'auto';
                uploadWrapper.style.opacity = '1';
                uploadWrapper.style.cursor = 'pointer';
            }
        }
    }

    // Function to get VLM inference
    async function getVLMInference(imagePath, modelType) {
        console.log('Sending VLM request:', { image_path: imagePath, model: modelType });
        
        try {
            const apiUrl = getApiUrl();
            const response = await fetch(`${apiUrl}/vlm-inference`, {
                method: 'POST',
                credentials: 'include', // Include cookies
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ 
                    image_path: imagePath,
                    model: modelType 
                })
            });
            
            console.log('Response status:', response.status);
            
            if (!response.ok) {
                const errorData = await response.json().catch(() => ({ error: 'Unknown error' }));
                throw new Error(errorData.error || `HTTP error! status: ${response.status}`);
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

    // Function to compare all VLM models
    async function compareAllVLMModels(imagePath) {
        console.log('Comparing all VLM models for:', imagePath);
        
        try {
            const apiUrl = getApiUrl();
            const response = await fetch(`${apiUrl}/vlm-compare-models`, {
                method: 'POST',
                credentials: 'include', // Include cookies
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ 
                    image_path: imagePath
                })
            });
            
            // Check for authentication errors
            if (response.status === 401) {
                redirectToLogin();
                throw new Error('Session expired. Please login again.');
            }
            
            if (!response.ok) {
                const errorData = await response.json().catch(() => ({ error: 'Unknown error' }));
                throw new Error(errorData.error || `HTTP error! status: ${response.status}`);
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

    // Helper function to check if image meets criteria (more than 2 fields with "na")
    function checkImageCriteria(predictionText) {
        try {
            // Try to parse as JSON
            const parsed = JSON.parse(predictionText);
            let naCount = 0;
            const fields = ['state', 'dob', 'last_name', 'first_name', 'gender', 'address'];
            
            for (const field of fields) {
                const value = parsed[field];
                if (!value || value.toLowerCase().trim() === 'na') {
                    naCount++;
                }
            }
            
            return {
                meetsCriteria: naCount < 2,  // Invalid if 2 or more "na" fields
                naCount: naCount,
                totalFields: fields.length
            };
        } catch (e) {
            // If not JSON, assume it doesn't meet criteria
            return {
                meetsCriteria: false,
                naCount: 6,
                totalFields: 6
            };
        }
    }

    // Function to add model comparison view
    function addModelComparison(messageDiv, comparisonResults, groundtruthFields) {
        const contentDiv = messageDiv.querySelector('.message-content');
        if (!contentDiv) return;
        
        const comparisonContainer = document.createElement('div');
        comparisonContainer.className = 'model-comparison-container';
        comparisonContainer.style.marginTop = '15px';
        
        const results = comparisonResults.results || {};
        const errors = comparisonResults.errors || {};
        
        // Helper function to format JSON prediction
        function formatPrediction(predictionText) {
            try {
                // Try to parse as JSON
                const parsed = JSON.parse(predictionText);
                // Format it nicely
                let formatted = '';
                for (const [key, value] of Object.entries(parsed)) {
                    formatted += `<div style="margin-top: 6px;"><strong style="color: #a0a0a0; font-size: 12px; text-transform: capitalize;">${key.replace(/_/g, ' ')}:</strong> <span style="color: #4a9eff;">${value}</span></div>`;
                }
                return formatted;
            } catch (e) {
                // If not JSON, return as is
                return `<span style="color: #4a9eff;">${predictionText}</span>`;
            }
        }
        
        // Add each model's result side by side - show all models
        for (const [modelId, result] of Object.entries(results)) {
            const modelCard = document.createElement('div');
            modelCard.className = 'model-comparison-card';
            
            modelCard.style.background = 'rgba(100, 100, 100, 0.1)';
            modelCard.style.border = '1px solid rgba(100, 100, 100, 0.3)';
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
            prediction.innerHTML = `<strong>Prediction:</strong><div style="margin-top: 6px;">${formatPrediction(result.prediction)}</div>`;
            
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
        scrollToBottom();
    }
});

