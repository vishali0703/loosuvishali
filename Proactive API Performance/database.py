import sqlite3
from datetime import datetime, timezone

def _connect(db_path):
    return sqlite3.connect(db_path, check_same_thread=False)

def init_db(db_path):
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute(
        'CREATE TABLE IF NOT EXISTS logs (id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp TEXT, response_time REAL, status_code INTEGER, hour INTEGER, minute INTEGER)'
    )
    try:
        cur.execute("PRAGMA table_info('logs')")
        cols = [r[1] for r in cur.fetchall()]
        if 'source' not in cols:
            cur.execute("ALTER TABLE logs ADD COLUMN source TEXT")
        cur.execute("PRAGMA table_info('logs')")
        cols = [r[1] for r in cur.fetchall()]
        if 'endpoint' not in cols:
            cur.execute("ALTER TABLE logs ADD COLUMN endpoint TEXT")
    except Exception:
        pass
    conn.commit()
    conn.close()

def _parse_ts(ts):
    if 'T' in ts:
        ts = ts.replace('T', ' ')
    fmt = '%Y-%m-%d %H:%M:%S'
    try:
        return datetime.strptime(ts, fmt)
    except Exception:
        try:
            return datetime.fromisoformat(ts)
        except Exception:
            return datetime.now(timezone.utc)

def insert_log(db_path, timestamp_str, response_time, status_code, source='unknown', endpoint=None):
    dt = _parse_ts(timestamp_str)
    hour = dt.hour
    minute = dt.minute
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute(
        'INSERT INTO logs (timestamp, response_time, status_code, hour, minute, source, endpoint) VALUES (?, ?, ?, ?, ?, ?, ?)',
        (
            dt.strftime('%Y-%m-%d %H:%M:%S'),
            float(response_time),
            int(status_code),
            hour,
            minute,
            str(source) if source is not None else 'unknown',
            endpoint,
        ),
    )
    conn.commit()
    conn.close()

def get_all_logs(db_path):
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute('SELECT id, timestamp, response_time, status_code, hour, minute, source, endpoint FROM logs ORDER BY id ASC')
    rows = cur.fetchall()
    conn.close()
    return [
        {
            'id': r[0],
            'timestamp': r[1],
            'response_time': r[2],
            'status_code': r[3],
            'hour': r[4],
            'minute': r[5],
            'source': r[6],
            'endpoint': r[7],
        }
        for r in rows
    ]

def get_latest_log(db_path):
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute('SELECT id, timestamp, response_time, status_code, hour, minute, source, endpoint FROM logs ORDER BY id DESC LIMIT 1')
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    return {
        'id': row[0],
        'timestamp': row[1],
        'response_time': row[2],
        'status_code': row[3],
        'hour': row[4],
        'minute': row[5],
        'source': row[6],
        'endpoint': row[7],
    }
