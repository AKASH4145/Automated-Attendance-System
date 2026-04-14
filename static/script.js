// Attendance System - Frontend JavaScript

const API_URL = 'http://localhost:5000/api';
// Removed camera logic variables as initialization is pushed to hardware node

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    // Removed canvas setup
    
    // Set default dates for report
    const today = new Date();
    const sevenDaysAgo = new Date(today.getTime() - 7 * 24 * 60 * 60 * 1000);
    document.getElementById('report-start').valueAsDate = sevenDaysAgo;
    document.getElementById('report-end').valueAsDate = today;
    
    // Load initial stats
    loadStats();
    loadTodayAttendance();
    
    // Setup tab switching
    setupTabs();
    
    // Setup form submissions
    document.getElementById('enroll-form').addEventListener('submit', handleEnroll);
    document.getElementById('quick-enroll-form').addEventListener('submit', handleQuickEnroll);
    
    // Set initial tab active
    switchTab('monitor');
    
    // Auto-refresh stats every 30 seconds
    setInterval(loadStats, 30000);
    setInterval(loadTodayAttendance, 10000);
});

// Tab Management
function setupTabs() {
    document.querySelectorAll('[onclick^="switchTab"]').forEach(btn => {
        btn.addEventListener('click', (e) => {
            switchTab(e.target.getAttribute('onclick').match(/'([^']+)'/)[1]);
        });
    });
}

function switchTab(tabName) {
    // Hide all tabs
    document.querySelectorAll('.tab-section').forEach(tab => {
        tab.classList.remove('active');
    });
    
    // Remove active from buttons
    document.querySelectorAll('.nav-buttons button').forEach(btn => {
        btn.classList.remove('active');
    });
    
    // Show selected tab
    document.getElementById(tabName).classList.add('active');
    
    // Highlight active button
    event.target?.classList.add('active');
}

// Camera logic removed (Managed by backend Python hardware node)

// Enrollment Functions
function openEnrollModal() {
    document.getElementById('enroll-modal').classList.add('active');
}

function closeEnrollModal() {
    document.getElementById('enroll-modal').classList.remove('active');
}

async function handleEnroll(e) {
    e.preventDefault();
    
    const rollNo = document.getElementById('roll-no').value;
    const name = document.getElementById('student-name').value;
    const email = document.getElementById('student-email').value;
    const file = document.getElementById('face-image').files[0];
    
    if (!file) {
        showAlert('Please select a photo', 'enroll', 'error');
        return;
    }
    
    const formData = new FormData();
    formData.append('roll_no', rollNo);
    formData.append('name', name);
    formData.append('email', email);
    formData.append('file', file);
    
    try {
        const response = await fetch(`${API_URL}/enroll`, {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (response.ok) {
            showAlert(result.message, 'enroll', 'success');
            document.getElementById('enroll-form').reset();
            loadStats();
            
            // Clear file input display
            document.getElementById('face-image').value = '';
        } else {
            showAlert(result.error || 'Enrollment failed', 'enroll', 'error');
        }
    } catch (err) {
        showAlert('Error: ' + err.message, 'enroll', 'error');
    }
}

async function handleQuickEnroll(e) {
    e.preventDefault();
    
    const rollNo = document.getElementById('modal-roll').value;
    const name = document.getElementById('modal-name').value;
    const email = document.getElementById('modal-email').value;
    const file = document.getElementById('modal-photo').files[0];
    
    if (!file) {
        showAlert('Please select a photo', 'modal', 'error');
        return;
    }
    
    const formData = new FormData();
    formData.append('roll_no', rollNo);
    formData.append('name', name);
    formData.append('email', email);
    formData.append('file', file);
    
    try {
        const response = await fetch(`${API_URL}/enroll`, {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (response.ok) {
            showAlert(result.message, 'modal', 'success');
            closeEnrollModal();
            document.getElementById('quick-enroll-form').reset();
            loadStats();
        } else {
            showAlert(result.error || 'Enrollment failed', 'modal', 'error');
        }
    } catch (err) {
        showAlert('Error: ' + err.message, 'modal', 'error');
    }
}

// API Functions
async function loadStats() {
    try {
        const response = await fetch(`${API_URL}/stats`);
        const data = await response.json();
        
        document.getElementById('total-students').textContent = data.total_students;
        document.getElementById('present-today').textContent = data.today_present;
        document.getElementById('absent-today').textContent = data.today_absent;
        
        const percent = data.total_students > 0 
            ? Math.round((data.today_present / data.total_students) * 100)
            : 0;
        document.getElementById('attendance-percent').textContent = percent + '%';
    } catch (err) {
        console.error('Error loading stats:', err);
    }
}

async function loadTodayAttendance() {
    try {
        const response = await fetch(`${API_URL}/attendance/today`);
        const data = await response.json();
        
        const list = document.getElementById('today-attendance');
        
        if (data.records.length === 0) {
            list.innerHTML = `
                <p style="color: var(--text-muted); text-align: center; padding: 20px;">
                    No attendance recorded yet
                </p>
            `;
            return;
        }
        
        list.innerHTML = data.records.map(record => `
            <div class="attendance-item">
                <div class="attendance-info">
                    <div class="attendance-name">${record.name}</div>
                    <div class="attendance-time">${record.roll_no} • ${new Date(record.time).toLocaleTimeString()}</div>
                </div>
                <div class="confidence-badge">${(record.confidence * 100).toFixed(0)}%</div>
            </div>
        `).join('');
    } catch (err) {
        console.error('Error loading attendance:', err);
    }
}

async function generateReport() {
    const startDate = document.getElementById('report-start').value;
    const endDate = document.getElementById('report-end').value;
    
    if (!startDate || !endDate) {
        showAlert('Please select both start and end dates', 'records', 'error');
        return;
    }
    
    try {
        const response = await fetch(
            `${API_URL}/attendance/report?start_date=${startDate}&end_date=${endDate}`
        );
        const data = await response.json();
        
        const content = document.getElementById('report-content');
        
        if (data.report.length === 0) {
            content.innerHTML = '<p style="text-align: center; color: var(--text-muted);">No records found</p>';
            return;
        }
        
        // Create table
        let html = `
            <table style="width: 100%; border-collapse: collapse; margin-top: 20px;">
                <thead>
                    <tr style="background: rgba(37, 99, 235, 0.1); border-bottom: 2px solid rgba(37, 99, 235, 0.3);">
                        <th style="padding: 12px; text-align: left;">Roll No</th>
                        <th style="padding: 12px; text-align: left;">Name</th>
                        <th style="padding: 12px; text-align: center;">Present Days</th>
                        <th style="padding: 12px; text-align: center;">Attendance %</th>
                    </tr>
                </thead>
                <tbody>
        `;
        
        const totalDays = Math.ceil(
            (new Date(endDate) - new Date(startDate)) / (1000 * 60 * 60 * 24)
        ) + 1;
        
        data.report.forEach(record => {
            const percent = Math.round((record.present / totalDays) * 100);
            const rowColor = percent >= 75 ? 'rgba(16, 185, 129, 0.1)' : 'rgba(239, 68, 68, 0.1)';
            
            html += `
                <tr style="background: ${rowColor}; border-bottom: 1px solid rgba(51, 65, 85, 0.3);">
                    <td style="padding: 12px;">${record.roll_no}</td>
                    <td style="padding: 12px;">${record.name}</td>
                    <td style="padding: 12px; text-align: center;">${record.present}/${totalDays}</td>
                    <td style="padding: 12px; text-align: center; font-weight: 600;">${percent}%</td>
                </tr>
            `;
        });
        
        html += '</tbody></table>';
        content.innerHTML = html;
    } catch (err) {
        showAlert('Error generating report: ' + err.message, 'records', 'error');
    }
}

// Utility Functions
function showAlert(message, section, type) {
    let alertElement = null;
    
    if (section === 'modal') {
        alertElement = document.getElementById('modal-alert');
    } else if (section === 'enroll') {
        alertElement = document.getElementById('enroll-alert');
    } else if (section === 'monitor') {
        // Create temporary alert in monitor section
        const status = document.getElementById('status');
        alertElement = document.createElement('div');
        alertElement.className = `alert alert-${type}`;
        alertElement.textContent = message;
        status.parentElement.insertBefore(alertElement, status);
        setTimeout(() => alertElement.remove(), 3000);
        return;
    }
    
    if (alertElement) {
        alertElement.innerHTML = `<div class="alert alert-${type}">${message}</div>`;
        setTimeout(() => {
            alertElement.innerHTML = '';
        }, 4000);
    }
}

// Drag and drop for file inputs
['face-image', 'modal-photo'].forEach(id => {
    const input = document.getElementById(id);
    const label = input.parentElement.querySelector('label');
    
    label.addEventListener('dragover', (e) => {
        e.preventDefault();
        label.style.background = 'linear-gradient(135deg, rgba(37, 99, 235, 0.3), rgba(16, 185, 129, 0.3))';
    });
    
    label.addEventListener('dragleave', () => {
        label.style.background = 'linear-gradient(135deg, rgba(37, 99, 235, 0.1), rgba(16, 185, 129, 0.1))';
    });
    
    label.addEventListener('drop', (e) => {
        e.preventDefault();
        label.style.background = 'linear-gradient(135deg, rgba(37, 99, 235, 0.1), rgba(16, 185, 129, 0.1))';
        input.files = e.dataTransfer.files;
    });
});

// Close modal on outside click
document.getElementById('enroll-modal').addEventListener('click', (e) => {
    if (e.target.id === 'enroll-modal') {
        closeEnrollModal();
    }
});

// Removed cleanup for hardware stream
