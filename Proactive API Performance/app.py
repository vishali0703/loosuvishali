from flask import Flask, request, jsonify, render_template, redirect, url_for, Response
from datetime import datetime, timezone
import os
import csv
import time
import io
import requests
from urllib.parse import urlparse
from database import init_db, insert_log, get_all_logs, get_latest_log
from model_train import predict_next_response_time, detect_anomaly_flag

app = Flask(__name__)

DB_PATH = os.path.join(os.path.dirname(__file__), 'api_logs.sqlite')
init_db(DB_PATH)

@app.route('/index')
def index_page():
    return render_template('index.html')

@app.route('/')
def root_index():
    return render_template('index.html')

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

@app.route('/upload', methods=['GET', 'POST'])
def upload():
    if request.method == 'POST':
        file = request.files.get('file')
        if not file:
            return redirect(url_for('upload'))
        reader = csv.DictReader(file.stream)
        for row in reader:
            ts = row.get('timestamp')
            rt = row.get('response_time')
            sc = row.get('status_code')
            src = row.get('source') or 'csv_upload'
            endpoint = row.get('endpoint')
            if endpoint:
                try:
                    host = urlparse(endpoint).netloc or endpoint
                    src = host
                except Exception:
                    pass
            if ts is None or rt is None or sc is None:
                continue
            try:
                insert_log(DB_PATH, ts, float(rt), int(sc), src, endpoint)
            except Exception:
                continue
        return redirect(url_for('dashboard'))
    return render_template('upload.html')

@app.route('/generate_logs', methods=['POST'])
def generate_logs():
    import random
    base = datetime.now(timezone.utc)
    for i in range(1000):
        ts = (base).strftime('%Y-%m-%d %H:%M:%S')
        noise = random.gauss(0, 50)
        rt = max(50 + noise, 5)
        if random.random() < 0.02:
            rt *= 4
        sc = 200 if random.random() < 0.95 else 500
        insert_log(DB_PATH, ts, float(rt), int(sc), 'generator', None)
        base = base.replace(second=(base.second + 1) % 60)
        if base.second == 0:
            base = base.replace(minute=(base.minute + 1) % 60)
    return jsonify({'status': 'ok'})

@app.route('/simulate', methods=['POST'])
def simulate():
    import random
    try:
        count = int(request.args.get('count', '100'))
    except Exception:
        count = 100
    base = datetime.now(timezone.utc)
    for i in range(count):
        ts = (base).strftime('%Y-%m-%d %H:%M:%S')
        noise = random.gauss(0, 40)
        rt = max(60 + noise, 5)
        if random.random() < 0.03:
            rt *= 3
        sc = 200 if random.random() < 0.97 else 500
        insert_log(DB_PATH, ts, float(rt), int(sc), 'simulator', None)
        base = base.replace(second=(base.second + 1) % 60)
        if base.second == 0:
            base = base.replace(minute=(base.minute + 1) % 60)
    return jsonify({'status': 'ok', 'count': count})

@app.route('/logs')
def logs():
    src = request.args.get('source')
    data = get_all_logs(DB_PATH)
    if src:
        data = [d for d in data if str(d.get('source') or '') == str(src)]
    return jsonify(data)

@app.route('/download_logs')
def download_logs():
    src = request.args.get('source')
    data = get_all_logs(DB_PATH)
    if src:
        data = [d for d in data if str(d.get('source') or '') == str(src)]
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['timestamp', 'endpoint', 'response_time', 'status_code'])
    for d in data:
        writer.writerow([d['timestamp'], d.get('endpoint') or '', d['response_time'], d['status_code']])
    csv_data = output.getvalue()
    output.close()
    fname = f"api_logs_{src or 'all'}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.csv"
    resp = Response(csv_data, mimetype='text/csv')
    resp.headers['Content-Disposition'] = f'attachment; filename={fname}'
    return resp

@app.route('/sample_public', methods=['POST'])
def sample_public():
    urls = [
        'https://jsonplaceholder.typicode.com/posts',
        'https://api.github.com/users/octocat',
        'https://dummyjson.com/products',
    ]
    try:
        count = int(request.args.get('count', '50'))
    except Exception:
        count = 50
    for i in range(count):
        for url in urls:
            start = time.time()
            try:
                r = requests.get(url, timeout=10)
                status = r.status_code
            except Exception:
                status = 500
            end = time.time()
            rt = int((end - start) * 1000)
            ts = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
            host = urlparse(url).netloc
            src = host
            insert_log(DB_PATH, ts, float(rt), int(status), src, url)
    return jsonify({'status': 'ok', 'count': count * len(urls)})

@app.route('/predict')
def predict():
    src = request.args.get('source')
    value = predict_next_response_time(DB_PATH, source=src)
    return jsonify({'predicted_response_time': value, 'source': src or 'all'})

@app.route('/anomaly')
def anomaly():
    src = request.args.get('source')
    flag, score = detect_anomaly_flag(DB_PATH, source=src)
    return jsonify({'is_anomaly': flag, 'score': score, 'source': src or 'all'})

@app.route('/test_api')
def test_api():
    start = time.time()
    time.sleep(0.01)
    end = time.time()
    rt = (end - start) * 1000.0
    ts = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
    insert_log(DB_PATH, ts, float(rt), 200, 'test_api')
    return jsonify({'logged': True})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)

