from flask_socketio import emit, join_room, leave_room
from backend.session_manager import session_manager

def init_websocket(socketio):
    """Initialize WebSocket event handlers"""

    @socketio.on('connect')
    def handle_connect():
        """Client connected"""
        emit('connected', {'message': 'Connected to server'})

    @socketio.on('join_session')
    def handle_join_session(data):
        """Client joins a session room for logs"""
        session_id = data.get('session_id')
        if session_id:
            join_room(session_id)
            emit('joined', {'session_id': session_id})

    @socketio.on('leave_session')
    def handle_leave_session(data):
        """Client leaves a session room"""
        session_id = data.get('session_id')
        if session_id:
            leave_room(session_id)
            emit('left', {'session_id': session_id})

    def broadcast_log(session_id, message):
        """Broadcast log message to session room"""
        socketio.emit('log_message', {
            'message': message,
            'timestamp': str(datetime.now())
        }, room=session_id)

    # Set the broadcaster in session manager
    session_manager.set_log_broadcaster(broadcast_log)

from datetime import datetime
