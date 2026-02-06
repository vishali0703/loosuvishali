# Proactive API Performance Analyzer Using Machine Learning

Simple Flask app that logs API performance, trains a lightweight ML model, predicts next response time, and detects anomalies. Includes a dashboard with Chart.js and CSV upload.

## Features
- API log storage in SQLite
- CSV upload and fake log generator (1000 rows)
- Optional `/test_api` route to record real request timing
- Data preprocessing: null removal, timestamp to hour/minute, normalization for training
- ML: Linear Regression for prediction, IsolationForest for anomaly detection
- Dashboard: response time chart, latest prediction and anomaly indicator

## Routes
- `/` Dashboard
- `/upload` Upload CSV
- `/generate_logs` Generate fake logs
- `/predict` Predict latency
- `/anomaly` Anomaly detection
- `/logs` Logs JSON
- `/test_api` Simple test route

## Setup
```bash
python -m venv .venv
. .venv/Scripts/activate
pip install -r requirements.txt
python app.py
. .venv/Scripts/Activate.ps1; python app.py 
```

Open `http://localhost:5000/`.

## CSV Format
`timestamp,response_time,status_code`

