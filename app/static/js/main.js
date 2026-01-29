class ArrearListMaker {
    constructor() {
        this.sessionId = null;
        this.villages = [];
        this.currentTab = 'demand';
    }

    async createNewSession() {
        try {
            const response = await fetch('/api/sessions', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' }
            });

            const data = await response.json();
            if (data.success) {
                this.sessionId = data.session_id;
                document.getElementById('session-info').textContent = `Session: ${this.sessionId.substring(0, 8)}...`;

                // Join WebSocket room
                wsClient.joinSession(this.sessionId);
                wsClient.log('New session created', 'success');

                // Set VNC iframe URL
                document.getElementById('vnc-frame').src = `http://localhost:6080/vnc.html?autoconnect=true`;
            } else {
                wsClient.log('Failed to create session: ' + data.error, 'error');
            }
        } catch (error) {
            wsClient.log('Error creating session: ' + error.message, 'error');
        }
    }

    async loginRevenue() {
        if (!this.sessionId) {
            wsClient.log('Please create a session first', 'warning');
            return;
        }

        const userId = document.getElementById('user-id').value;
        const password = document.getElementById('password').value;
        const year = document.getElementById('year').value;

        if (!userId || !password) {
            wsClient.log('Please enter User ID and Password', 'warning');
            return;
        }

        try {
            const response = await fetch('/api/login-revenue', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    session_id: this.sessionId,
                    user_id: userId,
                    password: password,
                    year: year
                })
            });

            const data = await response.json();
            if (data.success) {
                wsClient.log('Revenue login started. Please solve CAPTCHA in VNC viewer.', 'info');

                // Poll for villages
                this.pollVillages();
            } else {
                wsClient.log('Login failed: ' + data.error, 'error');
            }
        } catch (error) {
            wsClient.log('Error during login: ' + error.message, 'error');
        }
    }

    async loginBhulekh() {
        if (!this.sessionId) {
            wsClient.log('Please create a session first', 'warning');
            return;
        }

        const userId = document.getElementById('user-id').value;
        const password = document.getElementById('password').value;

        if (!userId || !password) {
            wsClient.log('Please enter User ID and Password', 'warning');
            return;
        }

        try {
            const response = await fetch('/api/login-bhulekh', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    session_id: this.sessionId,
                    user_id: userId,
                    password: password
                })
            });

            const data = await response.json();
            if (data.success) {
                wsClient.log('Bhulekh login started. Please solve CAPTCHA in VNC viewer.', 'info');

                // Poll for villages
                this.pollVillages();
            } else {
                wsClient.log('Bhulekh login failed: ' + data.error, 'error');
            }
        } catch (error) {
            wsClient.log('Error during Bhulekh login: ' + error.message, 'error');
        }
    }

    async pollVillages() {
        // Poll for villages every 3 seconds
        const interval = setInterval(async () => {
            try {
                const response = await fetch(`/api/villages/${this.sessionId}`);
                const data = await response.json();

                if (data.success && data.villages.length > 0) {
                    this.villages = data.villages;
                    this.renderVillageList();
                    wsClient.log(`Loaded ${data.villages.length} villages`, 'success');
                    clearInterval(interval);
                }
            } catch (error) {
                console.error('Error polling villages:', error);
            }
        }, 3000);

        // Stop polling after 5 minutes
        setTimeout(() => clearInterval(interval), 300000);
    }

    renderVillageList() {
        const containers = ['demand', 'khatiyan', 'tenant'];

        containers.forEach(type => {
            const container = document.getElementById(`village-list-${type}`);
            container.innerHTML = '';

            this.villages.forEach((village, index) => {
                const item = document.createElement('div');
                item.className = 'village-item';

                const checkbox = document.createElement('input');
                checkbox.type = 'checkbox';
                checkbox.id = `${type}-village-${index}`;
                checkbox.value = village;

                const label = document.createElement('label');
                label.htmlFor = `${type}-village-${index}`;
                label.textContent = village;

                item.appendChild(checkbox);
                item.appendChild(label);
                container.appendChild(item);
            });
        });
    }

    selectAllVillages(type) {
        const checkboxes = document.querySelectorAll(`#village-list-${type} input[type="checkbox"]`);
        const allChecked = Array.from(checkboxes).every(cb => cb.checked);

        checkboxes.forEach(cb => {
            cb.checked = !allChecked;
        });
    }

    getSelectedVillages(type) {
        const checkboxes = document.querySelectorAll(`#village-list-${type} input[type="checkbox"]:checked`);
        return Array.from(checkboxes).map(cb => cb.value);
    }

    async scrapeDemand() {
        if (!this.sessionId) {
            wsClient.log('Please create a session first', 'warning');
            return;
        }

        const selectedVillages = this.getSelectedVillages('demand');
        if (selectedVillages.length === 0) {
            wsClient.log('Please select at least one village', 'warning');
            return;
        }

        try {
            const response = await fetch('/api/scrape-demand', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    session_id: this.sessionId,
                    villages: selectedVillages
                })
            });

            const data = await response.json();
            if (data.success) {
                wsClient.log(`Started scraping demand for ${selectedVillages.length} villages`, 'info');
            } else {
                wsClient.log('Failed to start scraping: ' + data.error, 'error');
            }
        } catch (error) {
            wsClient.log('Error starting scraping: ' + error.message, 'error');
        }
    }

    async downloadKhatiyan() {
        if (!this.sessionId) {
            wsClient.log('Please create a session first', 'warning');
            return;
        }

        const selectedVillages = this.getSelectedVillages('khatiyan');
        const year = document.getElementById('year').value;

        if (selectedVillages.length === 0) {
            wsClient.log('Please select at least one village', 'warning');
            return;
        }

        try {
            const response = await fetch('/api/download-khatiyan', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    session_id: this.sessionId,
                    villages: selectedVillages,
                    year: year
                })
            });

            const data = await response.json();
            if (data.success) {
                wsClient.log(`Started downloading khatiyan for ${selectedVillages.length} villages`, 'info');
            } else {
                wsClient.log('Failed to start download: ' + data.error, 'error');
            }
        } catch (error) {
            wsClient.log('Error starting download: ' + error.message, 'error');
        }
    }

    async scrapeTenant() {
        if (!this.sessionId) {
            wsClient.log('Please create a session first', 'warning');
            return;
        }

        const selectedVillages = this.getSelectedVillages('tenant');
        if (selectedVillages.length === 0) {
            wsClient.log('Please select at least one village', 'warning');
            return;
        }

        try {
            const response = await fetch('/api/scrape-tenant', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    session_id: this.sessionId,
                    villages: selectedVillages
                })
            });

            const data = await response.json();
            if (data.success) {
                wsClient.log(`Started scraping tenant details for ${selectedVillages.length} villages`, 'info');
            } else {
                wsClient.log('Failed to start scraping: ' + data.error, 'error');
            }
        } catch (error) {
            wsClient.log('Error starting scraping: ' + error.message, 'error');
        }
    }

    async generateReports() {
        if (!this.sessionId) {
            wsClient.log('Please create a session first', 'warning');
            return;
        }

        try {
            const response = await fetch('/api/generate-reports', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    session_id: this.sessionId
                })
            });

            const data = await response.json();
            if (data.success) {
                wsClient.log('Started generating reports', 'info');

                // Poll for completion and list files
                setTimeout(() => this.listReportFiles(), 10000);
            } else {
                wsClient.log('Failed to generate reports: ' + data.error, 'error');
            }
        } catch (error) {
            wsClient.log('Error generating reports: ' + error.message, 'error');
        }
    }

    async listReportFiles() {
        try {
            const response = await fetch(`/api/session-files/${this.sessionId}`);
            const data = await response.json();

            if (data.success) {
                const reportFiles = data.files.filter(f => f.path.includes('Final Reports'));
                const container = document.getElementById('report-files');
                container.innerHTML = '';

                reportFiles.forEach(file => {
                    const item = document.createElement('div');
                    item.className = 'file-item';

                    const span = document.createElement('span');
                    span.textContent = file.name;

                    const button = document.createElement('button');
                    button.textContent = 'Download';
                    button.onclick = () => this.downloadFile(file.path);

                    item.appendChild(span);
                    item.appendChild(button);
                    container.appendChild(item);
                });

                wsClient.log(`Found ${reportFiles.length} report files`, 'success');
            }
        } catch (error) {
            wsClient.log('Error listing files: ' + error.message, 'error');
        }
    }

    downloadFile(filepath) {
        window.open(`/api/download-file/${this.sessionId}/${filepath}`, '_blank');
    }

    switchTab(tabName) {
        // Hide all tabs
        document.querySelectorAll('.tab-content').forEach(tab => {
            tab.classList.remove('active');
        });
        document.querySelectorAll('.tab-btn').forEach(btn => {
            btn.classList.remove('active');
        });

        // Show selected tab
        document.getElementById(`${tabName}-tab`).classList.add('active');
        event.target.classList.add('active');

        this.currentTab = tabName;
    }

    refreshVNC() {
        const frame = document.getElementById('vnc-frame');
        frame.src = frame.src;
        wsClient.log('VNC viewer refreshed', 'info');
    }

    clearLogs() {
        document.getElementById('logs-container').innerHTML = '';
    }
}

// Global app instance
const app = new ArrearListMaker();

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    wsClient.log('Application loaded. Create a new session to begin.', 'info');
});
