import os
from datetime import datetime
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

from utils.database import get_db_connection, init_db
from services.ai_service import query_ai_assistant, check_record_completeness

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'fieldguard-sih2026-secret-key-mha')

# Upload Configuration
UPLOAD_FOLDER = os.path.join(app.root_path, 'static', 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB limit

# Ensure database is initialized on start
init_db()

# Helper ID Generators
def generate_auto_ids():
    conn = get_db_connection()
    c = conn.cursor()
    
    c.execute('SELECT COUNT(*) FROM tests')
    t_count = c.fetchone()[0] + 1
    
    c.execute('SELECT COUNT(*) FROM samples')
    s_count = c.fetchone()[0] + 1

    c.execute('SELECT COUNT(*) FROM evidence')
    e_count = c.fetchone()[0] + 1

    conn.close()

    auto_test_id = f"FG-TEST-2026-{t_count:03d}"
    auto_sample_id = f"SMP-2026-{s_count:03d}"
    auto_evd_id = f"EVD-2026-{e_count:03d}"
    return auto_test_id, auto_sample_id, auto_evd_id


# ==========================================
# PAGE ROUTES
# ==========================================

@app.route('/')
def index_page():
    return render_template('index.html')

@app.route('/dashboard')
def dashboard_page():
    conn = get_db_connection()
    c = conn.cursor()

    c.execute('SELECT COUNT(*) FROM tests')
    total_tests = c.fetchone()[0]

    c.execute('SELECT COUNT(*) FROM samples')
    total_samples = c.fetchone()[0]

    c.execute("SELECT COUNT(*) FROM tests WHERE status LIKE '%Pending%' OR status LIKE '%Verification%'")
    pending_verif = c.fetchone()[0]

    c.execute('SELECT COUNT(*) FROM reports')
    reports_gen = c.fetchone()[0]

    c.execute('SELECT * FROM tests ORDER BY id DESC LIMIT 6')
    recent_tests = [dict(row) for row in c.fetchall()]

    conn.close()

    stats = {
        "total_tests": total_tests,
        "total_samples": total_samples,
        "pending_verification": pending_verif,
        "reports_generated": reports_gen
    }

    return render_template('dashboard.html', active_page='dashboard', stats=stats, recent_tests=recent_tests)

@app.route('/test/new')
def new_test_page():
    auto_t_id, auto_s_id, _ = generate_auto_ids()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return render_template('test.html', active_page='test', auto_test_id=auto_t_id, auto_sample_id=auto_s_id, current_time=now_str)

@app.route('/guide')
def guide_page():
    return render_template('guide.html', active_page='guide')

@app.route('/samples')
def samples_page():
    conn = get_db_connection()
    c = conn.cursor()

    search_query = request.args.get('search', '').strip()
    status_filter = request.args.get('status', '').strip()

    sql = 'SELECT * FROM samples WHERE 1=1'
    params = []

    if search_query:
        sql += ' AND (sample_id LIKE ? OR test_id LIKE ? OR description LIKE ?)'
        params.extend([f'%{search_query}%', f'%{search_query}%', f'%{search_query}%'])

    if status_filter:
        sql += ' AND status = ?'
        params.append(status_filter)

    sql += ' ORDER BY id DESC'
    c.execute(sql, params)
    samples_list = [dict(row) for row in c.fetchall()]

    c.execute('SELECT test_id, location FROM tests ORDER BY id DESC')
    existing_tests = [dict(row) for row in c.fetchall()]

    conn.close()

    _, auto_s_id, _ = generate_auto_ids()
    return render_template('samples.html', active_page='samples', samples=samples_list, existing_tests=existing_tests, auto_sample_id=auto_s_id, current_search=search_query, current_status=status_filter)

@app.route('/evidence')
def evidence_page():
    conn = get_db_connection()
    c = conn.cursor()

    c.execute('SELECT * FROM evidence ORDER BY id DESC')
    evidence_records = [dict(row) for row in c.fetchall()]

    c.execute('SELECT test_id, location FROM tests ORDER BY id DESC')
    existing_tests = [dict(row) for row in c.fetchall()]

    conn.close()

    _, _, auto_e_id = generate_auto_ids()
    return render_template('evidence.html', active_page='evidence', evidence_records=evidence_records, existing_tests=existing_tests, auto_evd_id=auto_e_id)

@app.route('/ai-assistant')
def ai_assistant_page():
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('SELECT test_id, category, preliminary_result FROM tests ORDER BY id DESC')
    existing_tests = [dict(row) for row in c.fetchall()]
    conn.close()

    return render_template('ai_assistant.html', active_page='ai', existing_tests=existing_tests)

@app.route('/reports')
def reports_page():
    conn = get_db_connection()
    c = conn.cursor()

    selected_test_id = request.args.get('test_id')
    c.execute('SELECT * FROM tests ORDER BY id DESC')
    existing_tests = [dict(row) for row in c.fetchall()]

    selected_test = None
    linked_sample = None
    attached_evidence = []

    if selected_test_id:
        c.execute('SELECT * FROM tests WHERE test_id = ?', (selected_test_id,))
        row = c.fetchone()
        if row:
            selected_test = dict(row)
    elif existing_tests:
        selected_test = existing_tests[0]

    if selected_test:
        c.execute('SELECT * FROM samples WHERE test_id = ? LIMIT 1', (selected_test['test_id'],))
        s_row = c.fetchone()
        if s_row:
            linked_sample = dict(s_row)

        c.execute('SELECT * FROM evidence WHERE test_id = ?', (selected_test['test_id'],))
        attached_evidence = [dict(r) for r in c.fetchall()]

    conn.close()

    report_date = datetime.now().strftime("%B %d, %Y")
    return render_template('reports.html', active_page='reports', existing_tests=existing_tests, selected_test=selected_test, linked_sample=linked_sample, attached_evidence=attached_evidence, report_date=report_date)

@app.route('/analytics')
def analytics_page():
    return render_template('analytics.html', active_page='analytics')

@app.route('/presentation')
def presentation_page():
    return render_template('presentation.html', active_page='presentation')

@app.route('/help')
def help_page():
    return render_template('help.html', active_page='help')


# ==========================================
# REST API ENDPOINTS
# ==========================================

@app.route('/api/dashboard', methods=['GET'])
def api_dashboard():
    conn = get_db_connection()
    c = conn.cursor()

    c.execute('SELECT COUNT(*) FROM tests')
    total_tests = c.fetchone()[0]

    c.execute('SELECT COUNT(*) FROM samples')
    total_samples = c.fetchone()[0]

    c.execute("SELECT COUNT(*) FROM tests WHERE status LIKE '%Pending%' OR status LIKE '%Verification%'")
    pending_verif = c.fetchone()[0]

    c.execute('SELECT COUNT(*) FROM reports')
    reports_gen = c.fetchone()[0]

    # Status counts breakdown
    c.execute('SELECT status, COUNT(*) FROM tests GROUP BY status')
    status_counts = {row[0]: row[1] for row in c.fetchall()}

    conn.close()

    return jsonify({
        "total_tests": total_tests,
        "total_samples": total_samples,
        "pending_verification": pending_verif,
        "reports_generated": reports_gen,
        "status_counts": status_counts
    })

@app.route('/api/tests', methods=['GET', 'POST'])
def create_test_api():
    conn = get_db_connection()
    c = conn.cursor()

    if request.method == 'GET':
        c.execute('SELECT * FROM tests ORDER BY id DESC')
        tests = [dict(row) for row in c.fetchall()]
        conn.close()
        return jsonify(tests)

    # POST (Form Submission from Wizard)
    test_id = request.form.get('test_id')
    date_time = request.form.get('date_time') or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    location = request.form.get('location', 'Unspecified Location')
    officer_id = request.form.get('officer_id', 'IND-MHA-8842')
    category = request.form.get('category', 'Unknown Substance')
    notes = request.form.get('notes', '')

    sample_id = request.form.get('sample_id')
    packaging_condition = request.form.get('packaging_condition', 'Intact / Tamper Evident')
    quantity_category = request.form.get('quantity_category', 'Small (1-50g)')
    sample_description = request.form.get('sample_description', 'Field sample recovered during interdiction')

    kit_name = request.form.get('kit_name', 'Multi-Panel Colorimetric Kit A')
    kit_serial = request.form.get('kit_serial', 'K-8812-X')
    kit_expiry = request.form.get('kit_expiry', '2027-12-31')
    observation = request.form.get('observation', 'Screening observation recorded.')
    preliminary_result = request.form.get('preliminary_result', 'Presumptive Positive')

    status = "Verification Pending" if preliminary_result == 'Presumptive Positive' else "Field Screening Complete"
    completeness_score = 85

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        c.execute('''
            INSERT INTO tests (test_id, date_time, location, officer_id, category, kit_name, kit_serial, kit_expiry, observation, preliminary_result, status, notes, completeness_score, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (test_id, date_time, location, officer_id, category, kit_name, kit_serial, kit_expiry, observation, preliminary_result, status, notes, completeness_score, now_str))

        if sample_id:
            c.execute('''
                INSERT INTO samples (sample_id, test_id, description, packaging_condition, quantity_category, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (sample_id, test_id, sample_description, packaging_condition, quantity_category, status, now_str, now_str))

        # Check evidence file upload
        if 'evidence_file' in request.files:
            file = request.files['evidence_file']
            if file and file.filename != '':
                filename = secure_filename(file.filename)
                save_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(save_path)

                _, _, auto_evd_id = generate_auto_ids()
                evd_desc = request.form.get('evidence_description', 'Photographic evidence attached during field wizard')

                c.execute('''
                    INSERT INTO evidence (evidence_id, test_id, sample_id, filename, description, timestamp, uploaded_by)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (auto_evd_id, test_id, sample_id, filename, evd_desc, now_str, officer_id))

        conn.commit()
    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({"status": "error", "message": str(e)}), 400

    conn.close()

    if request.is_json:
        return jsonify({"status": "success", "test_id": test_id})
    
    return redirect(url_for('reports_page', test_id=test_id))

@app.route('/api/tests/<test_id>', methods=['GET'])
def get_test_by_id(test_id):
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('SELECT * FROM tests WHERE test_id = ?', (test_id,))
    test = c.fetchone()
    conn.close()
    if test:
        return jsonify(dict(test))
    return jsonify({"error": "Test record not found"}), 404

@app.route('/api/samples', methods=['GET', 'POST'])
def create_sample_api():
    conn = get_db_connection()
    c = conn.cursor()

    if request.method == 'GET':
        c.execute('SELECT * FROM samples ORDER BY id DESC')
        samples = [dict(row) for row in c.fetchall()]
        conn.close()
        return jsonify(samples)

    sample_id = request.form.get('sample_id')
    test_id = request.form.get('test_id')
    description = request.form.get('description', 'Physical sample')
    packaging_condition = request.form.get('packaging_condition', 'Intact / Tamper Evident')
    quantity_category = request.form.get('quantity_category', 'Small (1-50g)')
    status = request.form.get('status', 'Registered')

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        c.execute('''
            INSERT INTO samples (sample_id, test_id, description, packaging_condition, quantity_category, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (sample_id, test_id, description, packaging_condition, quantity_category, status, now_str, now_str))
        conn.commit()
    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({"status": "error", "message": str(e)}), 400

    conn.close()

    if request.is_json:
        return jsonify({"status": "success", "sample_id": sample_id})
    return redirect(url_for('samples_page'))

@app.route('/api/samples/<sample_id>/status', methods=['POST', 'PUT'])
def update_sample_status(sample_id):
    new_status = request.form.get('status') or (request.json and request.json.get('status'))
    if not new_status:
        return jsonify({"error": "Missing status value"}), 400

    conn = get_db_connection()
    c = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    c.execute('UPDATE samples SET status = ?, updated_at = ? WHERE sample_id = ?', (new_status, now_str, sample_id))
    conn.commit()
    conn.close()

    if request.is_json:
        return jsonify({"status": "success", "sample_id": sample_id, "new_status": new_status})
    return redirect(url_for('samples_page'))

@app.route('/api/evidence', methods=['POST'])
def upload_evidence_api():
    evidence_id = request.form.get('evidence_id')
    test_id = request.form.get('test_id')
    sample_id = request.form.get('sample_id', '')
    description = request.form.get('description', 'Demo Evidence Attachment')
    uploaded_by = request.form.get('uploaded_by', 'IND-MHA-8842')

    if 'evidence_file' not in request.files:
        return jsonify({"error": "No file part"}), 400

    file = request.files['evidence_file']
    if file.filename == '':
        return jsonify({"error": "No selected file"}), 400

    filename = secure_filename(file.filename)
    save_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(save_path)

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = get_db_connection()
    c = conn.cursor()
    c.execute('''
        INSERT INTO evidence (evidence_id, test_id, sample_id, filename, description, timestamp, uploaded_by)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (evidence_id, test_id, sample_id, filename, description, now_str, uploaded_by))
    conn.commit()
    conn.close()

    if request.is_json:
        return jsonify({"status": "success", "evidence_id": evidence_id, "filename": filename})
    return redirect(url_for('evidence_page'))

@app.route('/api/ai-assistant', methods=['POST'])
def api_ai_assistant():
    data = request.get_json() or {}
    query = data.get('query', '')
    test_id = data.get('test_id')

    if not query:
        return jsonify({"error": "Query string required"}), 400

    test_context = None
    if test_id:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute('SELECT * FROM tests WHERE test_id = ?', (test_id,))
        t_row = c.fetchone()
        if t_row:
            test_context = dict(t_row)
        conn.close()

    ai_response = query_ai_assistant(query, test_context)

    # Log query
    conn = get_db_connection()
    c = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute('INSERT INTO ai_logs (question, response, created_at) VALUES (?, ?, ?)', (query, ai_response, now_str))
    conn.commit()
    conn.close()

    return jsonify({"response": ai_response})

@app.route('/api/check-completeness', methods=['POST'])
def api_check_completeness():
    data = request.get_json() or {}
    test_id = data.get('test_id')

    if not test_id:
        return jsonify({"error": "Test ID required"}), 400

    conn = get_db_connection()
    c = conn.cursor()

    c.execute('SELECT * FROM tests WHERE test_id = ?', (test_id,))
    t_row = c.fetchone()
    test_data = dict(t_row) if t_row else None

    c.execute('SELECT * FROM samples WHERE test_id = ?', (test_id,))
    s_row = c.fetchone()
    sample_data = dict(s_row) if s_row else None

    c.execute('SELECT * FROM evidence WHERE test_id = ?', (test_id,))
    evidence_list = [dict(r) for r in c.fetchall()]

    conn.close()

    result = check_record_completeness(test_data, sample_data, evidence_list)
    return jsonify(result)

@app.route('/api/generate-report', methods=['POST'])
def api_generate_report():
    data = request.get_json() or {}
    test_id = data.get('test_id')

    if not test_id:
        return jsonify({"error": "Test ID required"}), 400

    conn = get_db_connection()
    c = conn.cursor()
    c.execute('SELECT * FROM tests WHERE test_id = ?', (test_id,))
    t_row = c.fetchone()

    if not t_row:
        conn.close()
        return jsonify({"error": "Test record not found"}), 404

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    report_id = f"RPT-2026-{int(datetime.now().timestamp()):04d}"
    content = f"Formal Field Test Report generated for {test_id} on {now_str}."

    c.execute('INSERT INTO reports (report_id, test_id, generated_at, content) VALUES (?, ?, ?, ?)', (report_id, test_id, now_str, content))
    conn.commit()
    conn.close()

    return jsonify({"status": "success", "report_id": report_id, "test_id": test_id})

@app.route('/api/analytics', methods=['GET'])
def api_analytics():
    conn = get_db_connection()
    c = conn.cursor()

    c.execute('SELECT COUNT(*) FROM tests')
    total_tests = c.fetchone()[0]

    c.execute('SELECT status, COUNT(*) FROM tests GROUP BY status')
    status_counts = {row[0]: row[1] for row in c.fetchall()}

    c.execute('SELECT category, COUNT(*) FROM tests GROUP BY category')
    category_counts = {row[0]: row[1] for row in c.fetchall()}

    conn.close()

    return jsonify({
        "total_tests": total_tests,
        "status_counts": status_counts,
        "category_counts": category_counts
    })

@app.route('/api/search', methods=['GET'])
def api_search():
    query = request.args.get('q', '').strip()
    if not query:
        return jsonify({"results": []})

    conn = get_db_connection()
    c = conn.cursor()

    results = []

    # Search Tests
    c.execute('SELECT test_id, location, category, preliminary_result FROM tests WHERE test_id LIKE ? OR location LIKE ? OR category LIKE ?', (f'%{query}%', f'%{query}%', f'%{query}%'))
    for row in c.fetchall():
        results.append({
            "title": row['test_id'],
            "subtitle": f"{row['category']} - {row['location']} ({row['preliminary_result']})",
            "type": "Field Test",
            "url": f"/reports?test_id={row['test_id']}"
        })

    # Search Samples
    c.execute('SELECT sample_id, test_id, description, status FROM samples WHERE sample_id LIKE ? OR description LIKE ?', (f'%{query}%', f'%{query}%'))
    for row in c.fetchall():
        results.append({
            "title": row['sample_id'],
            "subtitle": f"{row['description']} ({row['status']})",
            "type": "Sample",
            "url": f"/samples?search={row['sample_id']}"
        })

    conn.close()
    return jsonify({"results": results[:8]})


if __name__ == '__main__':
    print("==================================================")
    print(" FIELDGUARD - Digital Companion for Field Drug Testing")
    print(" Ministry of Home Affairs • Smart India Hackathon 2026")
    print(" Running locally at: http://127.0.0.1:5000")
    print("==================================================")
    app.run(host='127.0.0.1', port=5000, debug=True)
