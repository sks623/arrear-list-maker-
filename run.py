from flask import Flask, render_template
from flask_socketio import SocketIO
from app.routes import init_routes
from app.websocket import init_websocket
import os

# Create Flask app with correct template and static folders
app = Flask(__name__,
            template_folder='app/templates',
            static_folder='app/static')
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key')
app.config['UPLOAD_FOLDER'] = os.path.join(os.getcwd(), 'sessions')
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024

socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

init_routes(app)
init_websocket(socketio)

@app.route('/')
def index():
    return render_template('index.html')

if __name__ == '__main__':
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)
