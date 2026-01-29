from flask import request, jsonify, send_file, current_app
import os
import threading
from backend.session_manager import session_manager

def init_routes(app):

    @app.route('/api/sessions', methods=['POST'])
    def create_session():
        """Create a new session"""
        try:
            session_id = session_manager.create_session(app.config['UPLOAD_FOLDER'])
            session = session_manager.get_session(session_id)
            return jsonify({
                'success': True,
                'session_id': session_id,
                'folder': session['folder']
            })
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/sessions/<session_id>', methods=['GET'])
    def get_session(session_id):
        """Get session details"""
        session = session_manager.get_session(session_id)
        if not session:
            return jsonify({'success': False, 'error': 'Session not found'}), 404

        # Don't include scraper object in response
        response = {k: v for k, v in session.items() if k != 'scraper'}
        return jsonify({'success': True, 'session': response})

    @app.route('/api/login-revenue', methods=['POST'])
    def login_revenue():
        """Start Revenue portal login"""
        data = request.json
        session_id = data.get('session_id')
        user_id = data.get('user_id')
        password = data.get('password')
        year = data.get('year')

        scraper = session_manager.get_scraper(session_id)
        if not scraper:
            return jsonify({'success': False, 'error': 'Invalid session'}), 400

        def login_thread():
            try:
                scraper.login(user_id, password)
                if scraper.wait_for_login_success():
                    scraper.navigate_to_demand_page()
                    villages = scraper.get_villages(year)
                    session_manager.update_session(session_id, {
                        'villages': villages,
                        'status': 'revenue_logged_in'
                    })
            except Exception as e:
                scraper.log(f"Login error: {e}")

        thread = threading.Thread(target=login_thread, daemon=True)
        thread.start()

        return jsonify({'success': True, 'message': 'Login started'})

    @app.route('/api/villages/<session_id>', methods=['GET'])
    def get_villages(session_id):
        """Get available villages for session"""
        session = session_manager.get_session(session_id)
        if not session:
            return jsonify({'success': False, 'error': 'Session not found'}), 404

        return jsonify({
            'success': True,
            'villages': session.get('villages', [])
        })

    @app.route('/api/login-bhulekh', methods=['POST'])
    def login_bhulekh():
        """Start Bhulekh portal login"""
        data = request.json
        session_id = data.get('session_id')
        user_id = data.get('user_id')
        password = data.get('password')

        scraper = session_manager.get_scraper(session_id)
        if not scraper:
            return jsonify({'success': False, 'error': 'Invalid session'}), 400

        def login_thread():
            try:
                scraper.login_bhulekh(user_id, password)
                scraper.wait_for_login_success()
                scraper.navigate_to_tenant_details()
                villages = scraper.get_bhulekh_villages()
                session_manager.update_session(session_id, {
                    'villages': villages,
                    'status': 'bhulekh_logged_in'
                })
            except Exception as e:
                scraper.log(f"Bhulekh login error: {e}")

        thread = threading.Thread(target=login_thread, daemon=True)
        thread.start()

        return jsonify({'success': True, 'message': 'Bhulekh login started'})

    @app.route('/api/scrape-demand', methods=['POST'])
    def scrape_demand():
        """Start demand scraping"""
        data = request.json
        session_id = data.get('session_id')
        villages = data.get('villages', [])

        scraper = session_manager.get_scraper(session_id)
        session = session_manager.get_session(session_id)

        if not scraper or not session:
            return jsonify({'success': False, 'error': 'Invalid session'}), 400

        output_folder = os.path.join(session['folder'], 'demand')

        def scrape_thread():
            try:
                session_manager.update_session(session_id, {
                    'status': 'scraping_demand',
                    'current_operation': 'Scraping demand data'
                })
                scraper.scrape_villages(villages, output_folder)
                session_manager.update_session(session_id, {
                    'status': 'demand_complete',
                    'current_operation': None
                })
            except Exception as e:
                scraper.log(f"Scraping error: {e}")

        thread = threading.Thread(target=scrape_thread, daemon=True)
        thread.start()

        return jsonify({'success': True, 'message': 'Demand scraping started'})

    @app.route('/api/download-khatiyan', methods=['POST'])
    def download_khatiyan():
        """Download khatiyan files"""
        data = request.json
        session_id = data.get('session_id')
        villages = data.get('villages', [])
        year = data.get('year')

        scraper = session_manager.get_scraper(session_id)
        session = session_manager.get_session(session_id)

        if not scraper or not session:
            return jsonify({'success': False, 'error': 'Invalid session'}), 400

        output_folder = os.path.join(session['folder'], 'unpaid khatiyan')
        scraper.download_path = output_folder

        def download_thread():
            try:
                session_manager.update_session(session_id, {
                    'status': 'downloading_khatiyan',
                    'current_operation': 'Downloading khatiyan files'
                })
                scraper.download_khatiyan_villages(villages, output_folder, year)
                session_manager.update_session(session_id, {
                    'status': 'khatiyan_complete',
                    'current_operation': None
                })
            except Exception as e:
                scraper.log(f"Download error: {e}")

        thread = threading.Thread(target=download_thread, daemon=True)
        thread.start()

        return jsonify({'success': True, 'message': 'Khatiyan download started'})

    @app.route('/api/scrape-tenant', methods=['POST'])
    def scrape_tenant():
        """Scrape tenant details"""
        data = request.json
        session_id = data.get('session_id')
        villages = data.get('villages', [])

        scraper = session_manager.get_scraper(session_id)
        session = session_manager.get_session(session_id)

        if not scraper or not session:
            return jsonify({'success': False, 'error': 'Invalid session'}), 400

        output_folder = os.path.join(session['folder'], 'tenant details')

        def scrape_thread():
            try:
                session_manager.update_session(session_id, {
                    'status': 'scraping_tenant',
                    'current_operation': 'Scraping tenant details'
                })
                scraper.scrape_tenant_villages(villages, output_folder)
                session_manager.update_session(session_id, {
                    'status': 'tenant_complete',
                    'current_operation': None
                })
            except Exception as e:
                scraper.log(f"Tenant scraping error: {e}")

        thread = threading.Thread(target=scrape_thread, daemon=True)
        thread.start()

        return jsonify({'success': True, 'message': 'Tenant scraping started'})

    @app.route('/api/generate-reports', methods=['POST'])
    def generate_reports():
        """Generate final reports"""
        data = request.json
        session_id = data.get('session_id')

        scraper = session_manager.get_scraper(session_id)
        session = session_manager.get_session(session_id)

        if not scraper or not session:
            return jsonify({'success': False, 'error': 'Invalid session'}), 400

        def generate_thread():
            try:
                session_manager.update_session(session_id, {
                    'status': 'generating_reports',
                    'current_operation': 'Generating final reports'
                })
                scraper.generate_reports(session_folder=session['folder'])
                session_manager.update_session(session_id, {
                    'status': 'reports_complete',
                    'current_operation': None
                })
            except Exception as e:
                scraper.log(f"Report generation error: {e}")

        thread = threading.Thread(target=generate_thread, daemon=True)
        thread.start()

        return jsonify({'success': True, 'message': 'Report generation started'})

    @app.route('/api/session-files/<session_id>', methods=['GET'])
    def list_session_files(session_id):
        """List all files in session"""
        files = session_manager.list_session_files(session_id)
        return jsonify({'success': True, 'files': files})

    @app.route('/api/download-file/<session_id>/<path:filepath>', methods=['GET'])
    def download_file(session_id, filepath):
        """Download a specific file"""
        session = session_manager.get_session(session_id)
        if not session:
            return jsonify({'success': False, 'error': 'Session not found'}), 404

        full_path = os.path.join(session['folder'], filepath)
        if not os.path.exists(full_path):
            return jsonify({'success': False, 'error': 'File not found'}), 404

        return send_file(full_path, as_attachment=True)

    @app.route('/api/stop/<session_id>', methods=['POST'])
    def stop_session(session_id):
        """Stop all operations in session"""
        success = session_manager.stop_session(session_id)
        if success:
            return jsonify({'success': True, 'message': 'Session stopped'})
        return jsonify({'success': False, 'error': 'Session not found'}), 404
