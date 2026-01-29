import os
import uuid
import threading
from datetime import datetime
from backend.scraper_backend import RevenueScraper

class SessionManager:
    def __init__(self):
        self.sessions = {}
        self.lock = threading.Lock()
        self.log_broadcaster = None

    def create_session(self, base_folder):
        """Create a new session with unique ID"""
        session_id = str(uuid.uuid4())
        session_folder = os.path.join(base_folder, session_id)
        os.makedirs(session_folder, exist_ok=True)

        with self.lock:
            self.sessions[session_id] = {
                'id': session_id,
                'folder': session_folder,
                'scraper': None,
                'created_at': datetime.now(),
                'status': 'created',
                'villages': [],
                'current_operation': None
            }

        return session_id

    def get_session(self, session_id):
        """Get session details"""
        with self.lock:
            return self.sessions.get(session_id)

    def get_scraper(self, session_id):
        """Get or create scraper instance for session"""
        with self.lock:
            session = self.sessions.get(session_id)
            if not session:
                return None

            if not session['scraper']:
                # Create scraper with log callback
                def log_callback(message):
                    if self.log_broadcaster:
                        self.log_broadcaster(session_id, message)

                scraper = RevenueScraper(log_callback=log_callback)
                session['scraper'] = scraper

            return session['scraper']

    def update_session(self, session_id, updates):
        """Update session state"""
        with self.lock:
            session = self.sessions.get(session_id)
            if session:
                session.update(updates)
                return True
            return False

    def stop_session(self, session_id):
        """Stop all operations in session"""
        with self.lock:
            session = self.sessions.get(session_id)
            if session and session['scraper']:
                try:
                    session['scraper'].close()
                except:
                    pass
                session['scraper'] = None
                session['status'] = 'stopped'
                return True
            return False

    def set_log_broadcaster(self, func):
        """Set WebSocket log broadcaster function"""
        self.log_broadcaster = func

    def list_session_files(self, session_id):
        """List all files in session folder"""
        session = self.get_session(session_id)
        if not session:
            return []

        folder = session['folder']
        files = []

        for root, dirs, filenames in os.walk(folder):
            for filename in filenames:
                filepath = os.path.join(root, filename)
                relpath = os.path.relpath(filepath, folder)
                files.append({
                    'name': filename,
                    'path': relpath,
                    'size': os.path.getsize(filepath)
                })

        return files

# Global session manager instance
session_manager = SessionManager()
