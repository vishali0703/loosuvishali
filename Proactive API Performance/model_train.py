import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from datetime import datetime, timezone
from database import get_all_logs

def _prepare_xy(logs):
    xs = []
    ys = []
    for r in logs:
        if r.get('response_time') is None:
            continue
        if r.get('hour') is None or r.get('minute') is None:
            continue
        xs.append([float(r['hour']), float(r['minute'])])
        ys.append(float(r['response_time']))
    if not xs:
        return None, None, None
    X = np.array(xs)
    y = np.array(ys).reshape(-1, 1)
    scaler = StandardScaler()
    y_norm = scaler.fit_transform(y).ravel()
    return X, y_norm, scaler

def predict_next_response_time(db_path, source=None):
    logs = get_all_logs(db_path)
    if source:
        logs = [r for r in logs if str(r.get('source') or '') == str(source)]
    X, y_norm, scaler = _prepare_xy(logs)
    if X is None:
        return 0.0
    model = LinearRegression()
    model.fit(X, y_norm)
    now = datetime.now(timezone.utc)
    nxt_minute = (now.minute + 1) % 60
    feat = np.array([[now.hour, nxt_minute]])
    y_pred_norm = model.predict(feat)
    y_pred = scaler.inverse_transform(y_pred_norm.reshape(-1, 1)).ravel()[0]
    return float(max(y_pred, 0.0))

def detect_anomaly_flag(db_path, source=None):
    logs = get_all_logs(db_path)
    if source:
        logs = [r for r in logs if str(r.get('source') or '') == str(source)]
    if not logs:
        return False, 0.0
    ys = np.array([float(r['response_time']) for r in logs]).reshape(-1, 1)
    model = IsolationForest(contamination=0.02, random_state=42)
    model.fit(ys)
    latest = ys[-1].reshape(1, -1)
    pred = model.predict(latest)[0]
    score = model.decision_function(latest)[0]
    return bool(pred == -1), float(score)
