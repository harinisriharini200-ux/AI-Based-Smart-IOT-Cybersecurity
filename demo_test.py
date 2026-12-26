"""Controlled single-request tests against this PC only; no traffic flooding."""
import argparse,json,urllib.request,urllib.error,uuid
from pathlib import Path
p=argparse.ArgumentParser(); p.add_argument('phase',choices=['normal','invalid','replay']); args=p.parse_args()
c=json.loads(Path('config.json').read_text())
data=dict(device_id=c['device_id'],session=uuid.uuid4().hex,seq=1,temperature=28,humidity=55,output='unknown')
def send(token,body):
    req=urllib.request.Request('http://127.0.0.1:5000/api/telemetry',data=json.dumps(body).encode(),headers={'Content-Type':'application/json','X-Device-Token':token})
    try:
        with urllib.request.urlopen(req,timeout=5) as r: print(r.status,r.read().decode())
    except urllib.error.HTTPError as e: print(e.code,e.read().decode())
if args.phase=='normal': send(c['token'],data)
if args.phase=='invalid': send('invalid-lab-token',data)
if args.phase=='replay': send(c['token'],data); send(c['token'],data)
