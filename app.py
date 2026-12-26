import json, hmac, math, sqlite3, threading, time, csv, io
from datetime import datetime, timezone
from pathlib import Path
import joblib
from contextlib import contextmanager
from flask import Flask, request, jsonify, render_template, abort, Response

ROOT=Path(__file__).resolve().parent
CONFIG=json.loads((ROOT/'config.json').read_text())
MODEL=joblib.load(ROOT/'model.joblib')
DB=ROOT/'security.db'
app=Flask(__name__); app.config['MAX_CONTENT_LENGTH']=2048
LOCK=threading.Lock(); ALERT_SECONDS=20

@contextmanager
def connect():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row

    try:
        with c:
            yield c
    finally:
        c.close()

def init():
    with connect() as c:
        c.executescript('''CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, ts REAL, source TEXT, status TEXT, reason TEXT, temperature REAL, humidity REAL, interval REAL, score REAL, session TEXT, seq INTEGER, reported_output TEXT);
        CREATE TABLE IF NOT EXISTS sessions(session TEXT PRIMARY KEY, seq INTEGER, ts REAL);
        CREATE TABLE IF NOT EXISTS restrictions(source TEXT PRIMARY KEY, until REAL);
        CREATE TABLE IF NOT EXISTS network_events(id INTEGER PRIMARY KEY, ts REAL, source TEXT, destination TEXT, packets INTEGER, connections INTEGER, resets INTEGER, duration REAL, protocol TEXT, ports INTEGER, score REAL, result TEXT);''')
init()

def active(c,now):
    r=c.execute("SELECT MAX(ts) FROM events WHERE status='ALERT'").fetchone()[0]
    return r is not None and now-r<ALERT_SECONDS

def record(c, now, source, status, reason, temp=None, hum=None, interval=None, score=None, session=None, seq=None, output=None):
    c.execute('INSERT INTO events(ts,source,status,reason,temperature,humidity,interval,score,session,seq,reported_output) VALUES(?,?,?,?,?,?,?,?,?,?,?)',(now,source,status,reason,temp,hum,interval,score,session,seq,output))

@app.post('/api/telemetry')
def telemetry():
    now=time.time(); source='Local test' if request.remote_addr in ('127.0.0.1','::1') else 'LAN device'
    with LOCK, connect() as c:
        def reject(reason,code):
            record(c,now,source+' / '+request.remote_addr,'ALERT',reason)
            return jsonify(accepted=False,alert=True,reason=reason),code
        if not hmac.compare_digest(request.headers.get('X-Device-Token','').encode(),CONFIG['token'].encode()):
            blocked=c.execute('SELECT until FROM restrictions WHERE source=?',(request.remote_addr,)).fetchone()
            if blocked and blocked[0]>now:
                return reject('IPS: invalid client temporarily restricted',429)
            c.execute('INSERT OR REPLACE INTO restrictions VALUES(?,?)',(request.remote_addr,now+20))
            return reject('Authentication failed; IPS restriction set for 20s',401)
        if request.content_length is None or request.content_length>1024:
            return reject('Invalid body length',400)
        data=request.get_json(silent=True)
        if not isinstance(data,dict) or data.get('device_id')!=CONFIG['device_id']:
            return reject('Invalid device or JSON',400)
        session=data.get('session'); seq=data.get('seq'); t=data.get('temperature'); h=data.get('humidity'); output=data.get('output','unknown')
        if not isinstance(session,str) or not 1<=len(session)<=64 or type(seq) is not int or not 0<=seq<2**31 or output not in ('normal','alert','offline','unknown'):
            return reject('Invalid message fields',400)
        if any(type(v) not in (int,float) or not -1000<=v<=1000 or not math.isfinite(v) for v in (t,h)) or not -10<=t<=60 or not 0<=h<=100:
            return reject('Invalid sensor values',400)
        prev=c.execute('SELECT seq,ts FROM sessions WHERE session=?',(session,)).fetchone()
        if prev and seq<=prev['seq']:
            return reject('Repeated or old sequence (replay)',409)
        interval=now-prev['ts'] if prev else None
        score=None; reason='Authenticated telemetry'; status='NORMAL'
        if interval is not None:
            score=float(MODEL.predict_proba([[interval,request.content_length]])[0,1])
            if 0<=interval<2:
                return reject('IPS: request rate limited',429)
            elif 2<=interval<=10 and score>=.8:
                status,reason='ALERT','Unusual communication (synthetic AI model)'
        c.execute('INSERT OR REPLACE INTO sessions VALUES(?,?,?)',(session,seq,now))
        record(c,now,source,status,reason,t,h,interval,score,session,seq,output)
        return jsonify(accepted=True,alert=active(c,now),reason=reason)

def local_only():
    if request.remote_addr not in ('127.0.0.1','::1'): abort(403)

@app.get('/')
def home():
    local_only(); return render_template('index.html')

@app.get('/api/status')
def status():
    local_only(); now=time.time()
    with connect() as c:
        latest=c.execute("SELECT * FROM events WHERE source='LAN device' AND temperature IS NOT NULL ORDER BY id DESC LIMIT 1").fetchone()
        rows=[dict(r) for r in c.execute('SELECT * FROM events ORDER BY id DESC LIMIT 100')]
        counts=dict(c.execute('SELECT status,COUNT(*) FROM events GROUP BY status').fetchall())
        last=c.execute("SELECT * FROM events WHERE status='ALERT' ORDER BY id DESC LIMIT 1").fetchone()
        return jsonify(events=rows,latest=dict(latest) if latest else None,online=bool(latest and now-latest['ts']<15),alert=active(c,now),last_alert=dict(last) if last else None,counts=counts,server_time=now,network=[dict(r) for r in c.execute("SELECT * FROM network_events ORDER BY id DESC LIMIT 60")],restrictions=[dict(r) for r in c.execute("SELECT * FROM restrictions WHERE until>?",(now,))])

@app.get('/report.csv')
def report():
    local_only()
    with connect() as c: rows=c.execute('SELECT * FROM events ORDER BY id DESC').fetchall()
    buf=io.StringIO(); w=csv.writer(buf)
    if rows:
        w.writerow(rows[0].keys()); w.writerows([tuple(r) for r in rows])
    return Response(buf.getvalue(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=security_events.csv'})

if __name__=='__main__':
    app.run(host='0.0.0.0',port=5000,debug=False)
