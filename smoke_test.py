"""Run with the server stopped; tests use a temporary database, not live history."""
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import app

with TemporaryDirectory() as tmp:
    app.DB=Path(tmp)/'test.db'; app.init()
    c=app.app.test_client()
    good={'X-Device-Token':app.CONFIG['token']}
    bad={'X-Device-Token':'invalid'}
    lan={'REMOTE_ADDR':'192.168.1.20'}
    data=dict(device_id=app.CONFIG['device_id'],session='test-session',seq=1,temperature=28,humidity=55,output='offline')
    def send(headers, body=None, remote=lan):
        return c.post('/api/telemetry',json=data if body is None else body,headers=headers,environ_overrides=remote)
    r=send(good); assert r.status_code==200 and not r.json['alert']; print('PASS: authenticated telemetry')
    r=send(bad,remote={'REMOTE_ADDR':'127.0.0.1'}); assert r.status_code==401 and r.json['alert']; print('PASS: invalid token rejected')
    assert send(bad,remote={'REMOTE_ADDR':'127.0.0.1'}).status_code==429; print('PASS: IPS restriction')
    with app.connect() as db: db.execute('UPDATE sessions SET ts=?',(time.time()-5,))
    data['seq']=2
    r=send(good); assert r.status_code==200 and r.json['alert']; print('PASS: valid device receives active alarm')
    assert send(good).status_code==409; print('PASS: replay rejected')
    assert send(good,{**data,'humidity':999}).status_code==400; print('PASS: invalid sensor data rejected')
    with app.connect() as db:
        db.execute("UPDATE events SET ts=? WHERE status='ALERT'",(time.time()-21,))
        db.execute('UPDATE sessions SET ts=?',(time.time()-5,))
    data['seq']=3; data['output']='alert'
    r=send(good); assert r.status_code==200 and not r.json['alert']; print('PASS: alarm recovery')
    s=c.get('/api/status').json; assert s['online'] and s['counts']['ALERT']==4
    assert c.get('/').status_code==200
    assert c.get('/',environ_overrides=lan).status_code==403
    print('PASS: dashboard status and local-only access')
print('All backend smoke checks passed. Physical hardware still requires lab testing.')
