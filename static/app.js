// IELTS Writing Grader - Frontend Application
// Vanilla JavaScript for modern dashboard UI

// Application State
const state = {
    theme: 'light',
    model: 'local-model',
    masterPrompt: '',
    progress: {
        running: false,
        total: 0,
        done: 0,
        current: '',
        currentPhase: '',
        results: [],
        error: null
    },
    manualFeedback: {},
    settings: {
        modelName: 'local-model',
        lmStudioUrl: 'http://localhost:1234',
        timeout: 180,
        autoSave: true,
        showDetailedScores: true,
        enableNotifications: false,
        batchSize: 1,
        accentColor: '#4a87f5',
        systemPrompt: '',
        task1Prompt: '',
        task2Prompt: ''
    }
};

// DOM Elements
const elements = {
    // Layout
    sidebar: document.getElementById('sidebar'),
    sidebarToggle: document.getElementById('sidebar-toggle'),
    sidebarToggleTop: document.getElementById('sidebar-toggle-top'),
    themeToggle: document.getElementById('theme-toggle'),
    pageTitle: document.getElementById('page-title'),
    navLinks: document.querySelectorAll('.nav-link[data-page]'),
    pages: document.querySelectorAll('.page'),
    appStatus: document.getElementById('app-status'),
    lmStatus: document.getElementById('lm-status'),
    lmDot: document.querySelector('.status-dot'),
    lmText: document.querySelector('.status-text'),
    
    // Dashboard
    sessionForm: document.getElementById('session-form'),
    sessionName: document.getElementById('session-name'),
    task1Topic: document.getElementById('task1-topic'),
    task2Topic: document.getElementById('task2-topic'),
    enableFeedback: document.getElementById('enable-feedback'),
    essaysFile: document.getElementById('essays-file'),
    templateFile: document.getElementById('template-file'),
    imageFile: document.getElementById('image-file'),
    essaysPreview: document.getElementById('essays-preview'),
    templatePreview: document.getElementById('template-preview'),
    imagePreview: document.getElementById('image-preview'),
    imagePreviewContainer: document.getElementById('image-preview-container'),
    startGradingBtn: document.getElementById('start-grading-btn'),
    
    // Progress
    progressContainer: document.getElementById('progress-container'),
    progressFill: document.getElementById('progress-fill'),
    currentStudent: document.getElementById('current-student'),
    currentPhase: document.getElementById('current-phase'),
    progressCount: document.getElementById('progress-count'),
    progressPlaceholder: document.getElementById('progress-placeholder'),
    downloadSection: document.getElementById('download-section'),
    downloadDocx: document.getElementById('download-docx'),
    downloadXlsx: document.getElementById('download-xlsx'),
    
    // Results
    resultsContainer: document.getElementById('results-container'),
    historyContainer: document.getElementById('history-container'),
    
    // Settings
    modelName: document.getElementById('model-name'),
    lmStudioUrl: document.getElementById('lm-studio-url'),
    timeout: document.getElementById('timeout'),
    masterPrompt: document.getElementById('master-prompt'),
    systemPrompt: document.getElementById('system-prompt'),
    task1Prompt: document.getElementById('task1-prompt'),
    task2Prompt: document.getElementById('task2-prompt'),
    promptPreviewContent: document.getElementById('prompt-preview-content'),
    themeOptions: document.querySelectorAll('input[name="theme"]'),
    accentColor: document.getElementById('accent-color'),
    autoSave: document.getElementById('auto-save'),
    showDetailedScores: document.getElementById('show-detailed-scores'),
    enableNotifications: document.getElementById('enable-notifications'),
    batchSize: document.getElementById('batch-size'),
    settingsSize: document.getElementById('settings-size'),
    feedbackSize: document.getElementById('feedback-size'),
    totalSize: document.getElementById('total-size'),
    clearFeedbackBtn: document.getElementById('clear-feedback-btn'),
    resetSettingsBtn: document.getElementById('reset-settings-btn'),
    saveSettingsBtn: document.getElementById('save-settings-btn'),
    testConnectionBtn: document.getElementById('test-connection-btn'),
    exportSettingsBtn: document.getElementById('export-settings-btn'),
    importSettingsBtn: document.getElementById('import-settings-btn'),
    settingsStatus: document.getElementById('settings-status')
};

// Initialize Application
document.addEventListener('DOMContentLoaded', () => {
    initializeNavigation();
    initializeTheme();
    initializeFormHandlers();
    initializeSettings();
    checkLMStudioConnection();
    loadManualFeedback();
    updateStorageInfo();
    loadHistory();
    
    // Set default session name
    const today = new Date();
    const dateStr = today.toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' });
    elements.sessionName.value = `Grading Session - ${dateStr}`;
});

// Navigation
function initializeNavigation() {
    if (!elements.pages || elements.pages.length === 0) {
        return;
    }

    // Sidebar toggle (mobile)
    if (elements.sidebarToggle) {
        elements.sidebarToggle.addEventListener('click', () => {
            if (elements.sidebar) {
                elements.sidebar.classList.toggle('active');
            }
        });
    }
    if (elements.sidebarToggleTop) {
        elements.sidebarToggleTop.addEventListener('click', () => {
            if (elements.sidebar) {
                elements.sidebar.classList.toggle('active');
            }
        });
    }

    // Nav link handling
    if (elements.navLinks && elements.navLinks.length > 0) {
        elements.navLinks.forEach(link => {
            link.addEventListener('click', (e) => {
                const page = link.getAttribute('data-page');
                if (page) {
                    e.preventDefault();
                    setActivePage(page);
                    if (window.innerWidth <= 768 && elements.sidebar) {
                        elements.sidebar.classList.remove('active');
                    }
                }
            });
        });
    }

    // Initial page from hash or path
    const path = window.location.pathname.replace('/', '');
    const hashPage = window.location.hash ? window.location.hash.replace('#', '') : '';
    const initial = hashPage || (['history', 'statistics', 'settings', 'about', 'dashboard'].includes(path) ? path : 'dashboard');
    setActivePage(initial, true);
}

function setActivePage(page, replaceHistory = false) {
    if (!page) return;
    const targetId = page;

    elements.pages.forEach(section => {
        section.classList.toggle('active', section.id === targetId);
    });

    if (elements.navLinks && elements.navLinks.length > 0) {
        elements.navLinks.forEach(link => {
            link.classList.toggle('active', link.getAttribute('data-page') === targetId);
        });
    }

    if (elements.pageTitle) {
        const titleMap = {
            dashboard: 'Dashboard',
            history: 'History',
            statistics: 'Statistics',
            settings: 'Settings',
            about: 'About Project'
        };
        elements.pageTitle.textContent = titleMap[targetId] || 'Dashboard';
    }

    const newHash = `#${targetId}`;
    if (replaceHistory) {
        history.replaceState(null, '', newHash);
    } else {
        history.pushState(null, '', newHash);
    }
}

// Theme Management
function initializeTheme() {
    // Load theme from localStorage
    const savedTheme = localStorage.getItem('ielts-theme');
    if (savedTheme) {
        state.theme = savedTheme;
        document.documentElement.setAttribute('data-theme', state.theme);
    }
    
    // Set accent color
    const savedAccent = localStorage.getItem('ielts-accent-color');
    if (savedAccent) {
        state.settings.accentColor = savedAccent;
        document.documentElement.style.setProperty('--accent-primary', savedAccent);
        if (elements.accentColor) {
            elements.accentColor.value = savedAccent;
        }
    }
    
    // Theme toggle event
    if (elements.themeToggle) {
        elements.themeToggle.addEventListener('click', toggleTheme);
    }
    
    // Accent color change event
    if (elements.accentColor) {
        elements.accentColor.addEventListener('change', (e) => {
            state.settings.accentColor = e.target.value;
            document.documentElement.style.setProperty('--accent-primary', e.target.value);
            saveSettings();
        });
    }
}

function toggleTheme() {
    state.theme = state.theme === 'light' ? 'dark' : 'light';
    document.documentElement.setAttribute('data-theme', state.theme);
    localStorage.setItem('ielts-theme', state.theme);
    
    // Update theme radio buttons
    if (elements.themeOptions && elements.themeOptions.length > 0) {
        elements.themeOptions.forEach(option => {
            option.checked = option.value === state.theme;
        });
    }
}

// Form Handling
function initializeFormHandlers() {
    // File input handlers
    if (elements.essaysFile) {
        elements.essaysFile.addEventListener('change', (e) => {
            const file = e.target.files[0];
            if (elements.essaysPreview) {
                elements.essaysPreview.textContent = file ? file.name : 'No file selected';
            }
        });
    }
    
    if (elements.templateFile) {
        elements.templateFile.addEventListener('change', (e) => {
            const file = e.target.files[0];
            if (elements.templatePreview) {
                elements.templatePreview.textContent = file ? file.name : 'No file selected';
            }
        });
    }
    
    if (elements.imageFile) {
        elements.imageFile.addEventListener('change', (e) => {
            const file = e.target.files[0];
            if (file) {
                if (elements.imagePreview) {
                    elements.imagePreview.textContent = file.name;
                }
                const reader = new FileReader();
                reader.onload = (e) => {
                    const img = document.createElement('img');
                    img.src = e.target.result;
                    if (elements.imagePreviewContainer) {
                        elements.imagePreviewContainer.innerHTML = '';
                        elements.imagePreviewContainer.appendChild(img);
                        elements.imagePreviewContainer.style.display = 'block';
                    }
                };
                reader.readAsDataURL(file);
            } else {
                if (elements.imagePreview) {
                    elements.imagePreview.textContent = 'No file selected';
                }
                if (elements.imagePreviewContainer) {
                    elements.imagePreviewContainer.innerHTML = '';
                    elements.imagePreviewContainer.style.display = 'none';
                }
            }
        });
    }
    
    // Form submission
    if (elements.sessionForm) {
        elements.sessionForm.addEventListener('submit', handleSessionSubmit);
    }
}

async function handleSessionSubmit(e) {
    e.preventDefault();
    
    // Validate form
    if (!elements.essaysFile.files[0]) {
        showStatus('Please select an essays DOCX file', 'error');
        return;
    }
    
    if (!elements.task1Topic.value.trim() || !elements.task2Topic.value.trim()) {
        showStatus('Please enter both Task 1 and Task 2 topics', 'error');
        return;
    }
    
    // Prepare form data
    const formData = new FormData();
    formData.append('essays_file', elements.essaysFile.files[0]);
    formData.append('task1_topic', elements.task1Topic.value.trim());
    formData.append('task2_topic', elements.task2Topic.value.trim());
    formData.append('session_name', elements.sessionName.value.trim() || 'Grading Session');
    formData.append('has_image', elements.imageFile.files[0] ? 'yes' : 'no');

    if (elements.systemPrompt && elements.systemPrompt.value.trim()) {
        formData.append('system_prompt', elements.systemPrompt.value.trim());
    }
    if (elements.modelName && elements.modelName.value.trim()) {
        formData.append('model_name', elements.modelName.value.trim());
    }
    if (elements.task1Prompt && elements.task1Prompt.value.trim()) {
        formData.append('task1_prompt', elements.task1Prompt.value.trim());
    }
    if (elements.task2Prompt && elements.task2Prompt.value.trim()) {
        formData.append('task2_prompt', elements.task2Prompt.value.trim());
    }
    
    if (elements.templateFile.files[0]) {
        formData.append('xlsx_file', elements.templateFile.files[0]);
    }
    
    if (elements.imageFile.files[0]) {
        formData.append('task1_image', elements.imageFile.files[0]);
    }
    
    // Disable form and start grading
    disableForm(true);
    resetProgress();
    showProgress(true);
    
    try {
        const response = await fetch('/upload', {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (result.error) {
            throw new Error(result.error);
        }
        
        state.progress.total = result.total;
        elements.progressCount.textContent = `0/${result.total}`;
        
        // Start polling for progress
        pollProgress();
        
    } catch (error) {
        console.error('Upload error:', error);
        showStatus(`Upload failed: ${error.message}`, 'error');
        disableForm(false);
        showProgress(false);
    }
}

// Progress Management
function resetProgress() {
    state.progress = {
        running: false,
        total: 0,
        done: 0,
        current: '',
        currentPhase: '',
        results: [],
        error: null
    };
    
    elements.progressFill.style.width = '0%';
    elements.currentStudent.textContent = 'Waiting to start...';
    elements.currentPhase.textContent = 'Idle';
    elements.currentPhase.className = 'phase-badge';
    elements.progressCount.textContent = '0/0';
    elements.downloadSection.style.display = 'none';
    elements.resultsContainer.innerHTML = '';
}

function showProgress(show) {
    elements.progressContainer.style.display = show ? 'block' : 'none';
    elements.progressPlaceholder.style.display = show ? 'none' : 'block';
}

function disableForm(disabled) {
    const inputs = elements.sessionForm.querySelectorAll('input, textarea, button');
    inputs.forEach(input => {
        input.disabled = disabled;
    });
    elements.startGradingBtn.textContent = disabled ? 'Processing...' : 'Start Grading';
}

async function pollProgress() {
    try {
        const response = await fetch('/progress');
        const progress = await response.json();
        
        updateProgressUI(progress);
        
        // Continue polling if still running
        if (progress.running || (progress.total > 0 && progress.done < progress.total)) {
            setTimeout(pollProgress, 1000);
        } else {
            // Grading completed
            disableForm(false);
            if (progress.error) {
                showStatus(`Grading error: ${progress.error}`, 'error');
            } else {
                showStatus('Grading completed successfully!', 'success');
                showDownloadSection();
            }
        }
        
    } catch (error) {
        console.error('Progress polling error:', error);
        setTimeout(pollProgress, 2000);
    }
}

function updateProgressUI(progress) {
    state.progress = progress;
    
    // Update progress bar
    const percentage = progress.total > 0 ? Math.round((progress.done / progress.total) * 100) : 0;
    elements.progressFill.style.width = `${percentage}%`;
    
    // Update text
    elements.progressCount.textContent = `${progress.done}/${progress.total}`;
    const attempt = progress.attempt || 0;
    if (attempt > 0) {
        elements.currentStudent.textContent = `${progress.current || 'Processing...'} (attempt ${attempt}/50)`;
    } else {
        elements.currentStudent.textContent = progress.current || 'Processing...';
    }
    
    // Update phase badge
    const phase = progress.currentPhase || progress.current_phase;
    if (phase === 'task1') {
        elements.currentPhase.textContent = 'Task 1';
        elements.currentPhase.className = 'phase-badge';
    } else if (phase === 'task2') {
        elements.currentPhase.textContent = 'Task 2';
        elements.currentPhase.className = 'phase-badge';
    } else if (phase === 'done') {
        elements.currentPhase.textContent = 'Completed';
        elements.currentPhase.className = 'phase-badge';
    } else {
        elements.currentPhase.textContent = 'Idle';
        elements.currentPhase.className = 'phase-badge';
    }
    
    // Update results
    if (progress.results && progress.results.length > 0) {
        renderResults(progress.results);
    }
}

function renderResults(results) {
    elements.resultsContainer.innerHTML = '';
    
    results.forEach(result => {
        const resultCard = createResultCard(result);
        elements.resultsContainer.appendChild(resultCard);
    });
}


// History Management
async function loadHistory() {
    if (!elements.historyContainer) {
        return;
    }
    try {
        const response = await fetch('/api/history');
        const history = await response.json();
        if (!Array.isArray(history) || history.length === 0) {
            elements.historyContainer.innerHTML = '<div class="empty-state"><h3>No history yet</h3><p>Run a grading session to see history here.</p></div>';
            return;
        }

        const cards = history.map(session => {
            const date = session.date || '';
            const count = session.student_count || 0;
            const task1 = escapeHtml(session.task1_topic || '');
            const task2 = escapeHtml(session.task2_topic || '');
            const results = Array.isArray(session.results) ? session.results : [];
            const studentsHtml = results.map(r => {
                const name = escapeHtml(r.student || 'Student');
                const id = escapeHtml(r.student_id || '');
                const t1fb = r.task1_scores && r.task1_scores.feedback ? escapeHtml(r.task1_scores.feedback) : 'No Task 1 feedback';
                const t2fb = r.task2_scores && r.task2_scores.feedback ? escapeHtml(r.task2_scores.feedback) : 'No Task 2 feedback';
                return `
                    <div class="result-card">
                        <div class="student-header">
                            <div>
                                <div class="student-name">${name}</div>
                                <div class="student-id">${id || 'No ID'}</div>
                            </div>
                        </div>
                        <div class="feedback-section">
                            <h4>Task 1 Feedback</h4>
                            <div class="feedback-text">${t1fb}</div>
                            <h4 style="margin-top: var(--spacing-md);">Task 2 Feedback</h4>
                            <div class="feedback-text">${t2fb}</div>
                        </div>
                    </div>
                `;
            }).join('');
            return `
                <div class="history-card">
                    <div class="history-header">
                        <div>
                            <div class="history-title">${escapeHtml(session.name || 'Session')}</div>
                            <div class="history-meta">${date}</div>
                        </div>
                        <div class="history-badge">${count} students</div>
                    </div>
                    <div class="history-details active">
                        <div class="topics-grid">
                            <div class="topic-card">
                                <div class="topic-label">Task 1</div>
                                <div class="topic-content">${task1}</div>
                            </div>
                            <div class="topic-card">
                                <div class="topic-label">Task 2</div>
                                <div class="topic-content">${task2}</div>
                            </div>
                        </div>
                        <div class="students-grid">
                            ${studentsHtml || '<div class="loading">No students found.</div>'}
                        </div>
                    </div>
                </div>
            `;
        }).join('');

        elements.historyContainer.innerHTML = cards;
    } catch (error) {
        console.error('History load error:', error);
        elements.historyContainer.innerHTML = '<div class="loading">Failed to load history.</div>';
    }
}

function createResultCard(result) {
    const card = document.createElement('div');
    card.className = 'result-card';
    
    // Student header
    const header = document.createElement('div');
    header.className = 'student-header';
    
    const nameSection = document.createElement('div');
    nameSection.innerHTML = `
        <div class="student-name">${escapeHtml(result.student)}</div>
        <div class="student-id">${result.student_id || 'No ID'}</div>
    `;
    
    const scoreSection = document.createElement('div');
    scoreSection.innerHTML = `
        <div class="band-score">${result.task2_scores?.overall || result.task1_scores?.overall || '-'}</div>
    `;
    
    header.appendChild(nameSection);
    header.appendChild(scoreSection);
    
    // Scores grid
    const scoresGrid = document.createElement('div');
    scoresGrid.className = 'scores-grid';
    
    if (result.task1_scores) {
        const t1Card = createScoreCard('Task 1', result.task1_scores);
        scoresGrid.appendChild(t1Card);
    }
    
    if (result.task2_scores) {
        const t2Card = createScoreCard('Task 2', result.task2_scores);
        scoresGrid.appendChild(t2Card);
    }
    
    // Feedback section
    const feedbackSection = document.createElement('div');
    feedbackSection.className = 'feedback-section';
    
    let feedbackContent = '';
    if (result.task1_scores?.feedback) {
        feedbackContent += `<h4>Task 1 Feedback</h4><div class="feedback-text">${escapeHtml(result.task1_scores.feedback)}</div>`;
    }
    if (result.task2_scores?.feedback) {
        feedbackContent += `<h4>Task 2 Feedback</h4><div class="feedback-text">${escapeHtml(result.task2_scores.feedback)}</div>`;
    }
    
    if (feedbackContent) {
        feedbackSection.innerHTML = feedbackContent;
    } else {
        feedbackSection.innerHTML = '<p>No feedback available</p>';
    }
    
    // Manual feedback section
    const manualFeedback = document.createElement('div');
    manualFeedback.className = 'manual-feedback';
    manualFeedback.innerHTML = `
        <h4>Add Manual Feedback</h4>
        <textarea placeholder="Enter your manual feedback here...">${state.manualFeedback[result.student] || ''}</textarea>
        <div class="feedback-actions">
            <button class="feedback-btn save-feedback" data-student="${result.student}">Save Feedback</button>
            <button class="feedback-btn toggle-feedback" data-student="${result.student}">Toggle Section</button>
        </div>
    `;
    
    card.appendChild(header);
    card.appendChild(scoresGrid);
    card.appendChild(feedbackSection);
    card.appendChild(manualFeedback);
    
    // Add event listeners
    card.querySelectorAll('.save-feedback').forEach(btn => {
        btn.addEventListener('click', (e) => {
            const student = e.target.getAttribute('data-student');
            const textarea = manualFeedback.querySelector('textarea');
            state.manualFeedback[student] = textarea.value;
            saveManualFeedback();
            showStatus('Manual feedback saved', 'success');
        });
    });
    
    card.querySelectorAll('.toggle-feedback').forEach(btn => {
        btn.addEventListener('click', () => {
            manualFeedback.style.display = manualFeedback.style.display === 'none' ? 'block' : 'none';
        });
    });
    
    return card;
}

function createScoreCard(title, scores) {
    const card = document.createElement('div');
    card.className = 'criterion-score';
    
    const criteria = [];
    if (title === 'Task 1') {
        criteria.push(['task_achievement', 'Task Achievement']);
        criteria.push(['coherence', 'Coherence']);
        criteria.push(['lexical', 'Lexical']);
        criteria.push(['grammar', 'Grammar']);
    } else {
        criteria.push(['task_response', 'Task Response']);
        criteria.push(['coherence', 'Coherence']);
        criteria.push(['lexical', 'Lexical']);
        criteria.push(['grammar', 'Grammar']);
    }
    
    let html = `<h4>${title}</h4>`;
    criteria.forEach(([key, name]) => {
        if (scores[key] !== undefined) {
            html += `
                <div class="criterion-score">
                    <div class="criterion-name">${name}</div>
                    <div class="criterion-value">${scores[key]}</div>
                </div>
            `;
        }
    });
    
    if (scores.overall !== undefined) {
        html += `
            <div style="margin-top: ${getCssVariable('--spacing-md')}; padding-top: ${getCssVariable('--spacing-md')}; border-top: 1px solid var(--border-color);">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <span style="font-size: var(--font-size-sm); color: var(--text-secondary);">Overall Band</span>
                    <span style="font-size: 1.5rem; font-weight: 800; color: var(--text-primary);">${scores.overall}</span>
                </div>
            </div>
        `;
    }
    
    card.innerHTML = html;
    return card;
}

function showDownloadSection() {
    elements.downloadSection.style.display = 'block';
    elements.downloadDocx.href = '/download/results.docx';
    elements.downloadXlsx.href = '/download/results.xlsx';
}

// Settings Management
function initializeSettings() {
    if (!elements.modelName && !elements.masterPrompt && !elements.systemPrompt) {
        return;
    }

    // Load settings from localStorage
    const savedSettings = localStorage.getItem('ielts-settings');
    if (savedSettings) {
        try {
            state.settings = { ...state.settings, ...JSON.parse(savedSettings) };
        } catch (e) {
            console.warn('Failed to parse saved settings:', e);
        }
    }
    
    // Populate settings form
    if (elements.modelName) elements.modelName.value = state.settings.modelName;
    if (elements.lmStudioUrl) elements.lmStudioUrl.value = state.settings.lmStudioUrl;
    if (elements.timeout) elements.timeout.value = state.settings.timeout;
    if (elements.autoSave) elements.autoSave.checked = state.settings.autoSave;
    if (elements.showDetailedScores) elements.showDetailedScores.checked = state.settings.showDetailedScores;
    if (elements.enableNotifications) elements.enableNotifications.checked = state.settings.enableNotifications;
    if (elements.batchSize) elements.batchSize.value = state.settings.batchSize;
    if (elements.systemPrompt) elements.systemPrompt.value = state.settings.systemPrompt || '';
    if (elements.task1Prompt) elements.task1Prompt.value = state.settings.task1Prompt || '';
    if (elements.task2Prompt) elements.task2Prompt.value = state.settings.task2Prompt || '';

    const previewSource = elements.systemPrompt || elements.masterPrompt;
    if (elements.promptPreviewContent && previewSource && previewSource.value) {
        elements.promptPreviewContent.textContent = previewSource.value.substring(0, 200) + '...';
    }
    
    // Theme radio buttons
    if (elements.themeOptions && elements.themeOptions.length > 0) {
        elements.themeOptions.forEach(option => {
            option.checked = option.value === state.theme;
            option.addEventListener('change', () => {
                if (option.checked) {
                    state.theme = option.value;
                    toggleTheme();
                    saveSettings();
                }
            });
        });
    }
    
    // Settings form handlers
    if (elements.saveSettingsBtn) elements.saveSettingsBtn.addEventListener('click', saveSettings);
    if (elements.testConnectionBtn) elements.testConnectionBtn.addEventListener('click', testLMStudioConnection);
    if (elements.clearFeedbackBtn) elements.clearFeedbackBtn.addEventListener('click', clearManualFeedback);
    if (elements.resetSettingsBtn) elements.resetSettingsBtn.addEventListener('click', resetSettings);
    if (elements.exportSettingsBtn) elements.exportSettingsBtn.addEventListener('click', exportSettings);
    if (elements.importSettingsBtn) elements.importSettingsBtn.addEventListener('click', importSettings);
    
    // Real-time settings updates
    if (elements.modelName) {
        elements.modelName.addEventListener('change', (e) => {
            state.settings.modelName = e.target.value;
            if (state.settings.autoSave) saveSettings();
        });
    }
    
    if (elements.lmStudioUrl) {
        elements.lmStudioUrl.addEventListener('change', (e) => {
            state.settings.lmStudioUrl = e.target.value;
            if (state.settings.autoSave) saveSettings();
        });
    }
    
    if (elements.timeout) {
        elements.timeout.addEventListener('change', (e) => {
            state.settings.timeout = parseInt(e.target.value);
            if (state.settings.autoSave) saveSettings();
        });
    }
    
    if (elements.autoSave) {
        elements.autoSave.addEventListener('change', (e) => {
            state.settings.autoSave = e.target.checked;
            saveSettings();
        });
    }
    
    if (elements.showDetailedScores) {
        elements.showDetailedScores.addEventListener('change', (e) => {
            state.settings.showDetailedScores = e.target.checked;
            if (state.settings.autoSave) saveSettings();
        });
    }
    
    if (elements.enableNotifications) {
        elements.enableNotifications.addEventListener('change', (e) => {
            state.settings.enableNotifications = e.target.checked;
            if (state.settings.autoSave) saveSettings();
        });
    }
    
    if (elements.batchSize) {
        elements.batchSize.addEventListener('change', (e) => {
            state.settings.batchSize = parseInt(e.target.value);
            if (state.settings.autoSave) saveSettings();
        });
    }

    if (elements.systemPrompt) {
        elements.systemPrompt.addEventListener('change', (e) => {
            state.settings.systemPrompt = e.target.value;
            if (state.settings.autoSave) saveSettings();
        });
    }
    if (elements.task1Prompt) {
        elements.task1Prompt.addEventListener('change', (e) => {
            state.settings.task1Prompt = e.target.value;
            if (state.settings.autoSave) saveSettings();
        });
    }
    if (elements.task2Prompt) {
        elements.task2Prompt.addEventListener('change', (e) => {
            state.settings.task2Prompt = e.target.value;
            if (state.settings.autoSave) saveSettings();
        });
    }
}

function saveSettings() {
    try {
        if (elements.systemPrompt) state.settings.systemPrompt = elements.systemPrompt.value;
        if (elements.masterPrompt) state.settings.systemPrompt = elements.masterPrompt.value;
        if (elements.task1Prompt) state.settings.task1Prompt = elements.task1Prompt.value;
        if (elements.task2Prompt) state.settings.task2Prompt = elements.task2Prompt.value;

        localStorage.setItem('ielts-settings', JSON.stringify(state.settings));
        showStatus('Settings saved successfully', 'success');
        
        // Update master prompt preview
        const previewSource = elements.systemPrompt || elements.masterPrompt;
        if (elements.promptPreviewContent && previewSource) {
            if (previewSource.value) {
                elements.promptPreviewContent.textContent = previewSource.value.substring(0, 200) + '...';
            } else {
                elements.promptPreviewContent.textContent = 'No prompt saved yet.';
            }
        }
        
        updateStorageInfo();
    } catch (error) {
        console.error('Failed to save settings:', error);
        showStatus('Failed to save settings', 'error');
    }
}

async function testLMStudioConnection() {
    try {
        const response = await fetch('/lm_test');
        const result = await response.json();
        
        if (result.result && !result.result.startsWith('ERROR')) {
            showStatus('LM Studio connection successful', 'success');
            updateLMStatus(true);
        } else {
            throw new Error(result.result || 'Connection failed');
        }
    } catch (error) {
        console.error('LM Studio connection test failed:', error);
        showStatus(`Connection failed: ${error.message}`, 'error');
        updateLMStatus(false);
    }
}

function clearManualFeedback() {
    if (confirm('Are you sure you want to clear all manual feedback?')) {
        state.manualFeedback = {};
        localStorage.removeItem('ielts-manual-feedback');
        updateStorageInfo();
        showStatus('Manual feedback cleared', 'success');
    }
}

function resetSettings() {
    if (confirm('Are you sure you want to reset all settings to default?')) {
        state.settings = {
            modelName: 'local-model',
            lmStudioUrl: 'http://localhost:1234',
            timeout: 180,
            autoSave: true,
            showDetailedScores: true,
            enableNotifications: false,
            batchSize: 1,
            accentColor: '#4a87f5'
        };
        
        // Reset form values
        elements.modelName.value = state.settings.modelName;
        elements.lmStudioUrl.value = state.settings.lmStudioUrl;
        elements.timeout.value = state.settings.timeout;
        elements.autoSave.checked = state.settings.autoSave;
        elements.showDetailedScores.checked = state.settings.showDetailedScores;
        elements.enableNotifications.checked = state.settings.enableNotifications;
        elements.batchSize.value = state.settings.batchSize;
        elements.accentColor.value = state.settings.accentColor;
        
        // Reset theme
        state.theme = 'light';
        document.documentElement.setAttribute('data-theme', state.theme);
        localStorage.setItem('ielts-theme', state.theme);
        elements.themeOptions.forEach(option => option.checked = option.value === 'light');
        
        // Update accent color
        document.documentElement.style.setProperty('--accent-primary', state.settings.accentColor);
        
        saveSettings();
        showStatus('Settings reset to default', 'success');
    }
}

function exportSettings() {
    const data = {
        settings: state.settings,
        theme: state.theme,
        accentColor: state.settings.accentColor,
        manualFeedback: state.manualFeedback
    };
    
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'ielts-settings.json';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    
    showStatus('Settings exported successfully', 'success');
}

function importSettings() {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = 'application/json';
    input.onchange = (e) => {
        const file = e.target.files[0];
        if (file) {
            const reader = new FileReader();
            reader.onload = (event) => {
                try {
                    const data = JSON.parse(event.target.result);
                    
                    if (data.settings) {
                        state.settings = { ...state.settings, ...data.settings };
                        // Update form values
                        elements.modelName.value = state.settings.modelName;
                        elements.lmStudioUrl.value = state.settings.lmStudioUrl;
                        elements.timeout.value = state.settings.timeout;
                        elements.autoSave.checked = state.settings.autoSave;
                        elements.showDetailedScores.checked = state.settings.showDetailedScores;
                        elements.enableNotifications.checked = state.settings.enableNotifications;
                        elements.batchSize.value = state.settings.batchSize;
                    }
                    
                    if (data.theme) {
                        state.theme = data.theme;
                        document.documentElement.setAttribute('data-theme', state.theme);
                        localStorage.setItem('ielts-theme', state.theme);
                        elements.themeOptions.forEach(option => option.checked = option.value === state.theme);
                    }
                    
                    if (data.accentColor) {
                        state.settings.accentColor = data.accentColor;
                        document.documentElement.style.setProperty('--accent-primary', data.accentColor);
                        elements.accentColor.value = data.accentColor;
                    }
                    
                    if (data.manualFeedback) {
                        state.manualFeedback = data.manualFeedback;
                        saveManualFeedback();
                    }
                    
                    saveSettings();
                    updateStorageInfo();
                    showStatus('Settings imported successfully', 'success');
                    
                } catch (error) {
                    console.error('Import error:', error);
                    showStatus('Failed to import settings: Invalid file format', 'error');
                }
            };
            reader.readAsText(file);
        }
    };
    input.click();
}

// LM Studio Connection Status
async function checkLMStudioConnection() {
    try {
        const response = await fetch('/lm_test');
        const result = await response.json();
        
        if (result.result && !result.result.startsWith('ERROR')) {
            updateLMStatus(true);
        } else {
            updateLMStatus(false);
        }
    } catch (error) {
        updateLMStatus(false);
    }
}

function updateLMStatus(connected) {
    if (!elements.lmDot || !elements.lmText) {
        return;
    }
    if (connected) {
        elements.lmDot.className = 'status-dot connected';
        elements.lmText.textContent = 'LM Studio Connected';
    } else {
        elements.lmDot.className = 'status-dot disconnected';
        elements.lmText.textContent = 'LM Studio Disconnected';
    }
}

// Manual Feedback Management
function loadManualFeedback() {
    const saved = localStorage.getItem('ielts-manual-feedback');
    if (saved) {
        try {
            state.manualFeedback = JSON.parse(saved);
        } catch (e) {
            console.warn('Failed to parse manual feedback:', e);
        }
    }
}

function saveManualFeedback() {
    try {
        localStorage.setItem('ielts-manual-feedback', JSON.stringify(state.manualFeedback));
        updateStorageInfo();
    } catch (error) {
        console.error('Failed to save manual feedback:', error);
    }
}

function updateStorageInfo() {
    const settingsSize = JSON.stringify(state.settings).length;
    const feedbackSize = JSON.stringify(state.manualFeedback).length;
    const totalSize = settingsSize + feedbackSize;
    
    if (elements.settingsSize) elements.settingsSize.textContent = formatBytes(settingsSize);
    if (elements.feedbackSize) elements.feedbackSize.textContent = formatBytes(feedbackSize);
    if (elements.totalSize) elements.totalSize.textContent = formatBytes(totalSize);
}

function formatBytes(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

// Utility Functions
function showStatus(message, type = 'info') {
    let target = elements.settingsStatus || elements.appStatus;
    if (!target) {
        target = document.createElement('div');
        target.id = 'app-status';
        target.className = 'settings-status';
        document.body.appendChild(target);
        elements.appStatus = target;
    }

    target.textContent = message;
    target.className = `settings-status show ${type}`;
    
    setTimeout(() => {
        target.classList.remove('show');
    }, 3000);
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function getCssVariable(name) {
    return getComputedStyle(document.documentElement).getPropertyValue(name);
}

// Notification Support (if enabled)
function showNotification(message) {
    if (state.settings.enableNotifications && 'Notification' in window) {
        if (Notification.permission === 'granted') {
            new Notification('IELTS Grader', {
                body: message,
                icon: '/favicon.ico'
            });
        } else if (Notification.permission !== 'denied') {
            Notification.requestPermission().then(permission => {
                if (permission === 'granted') {
                    new Notification('IELTS Grader', {
                        body: message,
                        icon: '/favicon.ico'
                    });
                }
            });
        }
    }
}

// Handle window resize for responsive design
window.addEventListener('resize', () => {
    // Close sidebar on desktop if open
    if (window.innerWidth > 768 && elements.sidebar) {
        elements.sidebar.classList.remove('active');
    }
});

// Export for potential use in other modules
window.IELTSGrader = {
    state,
    elements,
    showStatus,
    showNotification
};
