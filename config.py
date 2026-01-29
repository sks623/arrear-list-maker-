import os
from datetime import timedelta

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key'
    SESSION_FOLDER = os.path.join(os.getcwd(), 'sessions')
    VNC_DISPLAY = ':99'
    VNC_PORT = 5900
    NOVNC_PORT = 6080
    CHROME_DRIVER_PATH = '/usr/bin/chromedriver'
    SESSION_TIMEOUT = timedelta(hours=4)
    MAX_CONTENT_LENGTH = 500 * 1024 * 1024
