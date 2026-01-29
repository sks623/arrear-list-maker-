class WebSocketClient {
    constructor() {
        this.socket = null;
        this.sessionId = null;
        this.connect();
    }

    connect() {
        this.socket = io();

        this.socket.on('connect', () => {
            console.log('WebSocket connected');
            this.log('Connected to server', 'success');
        });

        this.socket.on('disconnect', () => {
            console.log('WebSocket disconnected');
            this.log('Disconnected from server', 'warning');
        });

        this.socket.on('log_message', (data) => {
            this.log(data.message, 'info');
        });

        this.socket.on('joined', (data) => {
            console.log('Joined session:', data.session_id);
        });
    }

    joinSession(sessionId) {
        this.sessionId = sessionId;
        this.socket.emit('join_session', { session_id: sessionId });
    }

    leaveSession() {
        if (this.sessionId) {
            this.socket.emit('leave_session', { session_id: this.sessionId });
            this.sessionId = null;
        }
    }

    log(message, type = 'info') {
        const logsContainer = document.getElementById('logs-container');
        const logEntry = document.createElement('div');
        logEntry.className = `log-entry ${type}`;

        const timestamp = new Date().toLocaleTimeString();
        logEntry.textContent = `[${timestamp}] ${message}`;

        logsContainer.appendChild(logEntry);
        logsContainer.scrollTop = logsContainer.scrollHeight;
    }
}

// Global WebSocket client instance
const wsClient = new WebSocketClient();
