"""Passive, metadata-only capture of inbound TCP traffic to the lab server."""
import argparse, ipaddress, sqlite3, time
from pathlib import Path
import joblib
from scapy.all import sniff, IP, TCP, show_interfaces
from network.features import summarize
p=argparse.ArgumentParser(); p.add_argument('--list',action='store_true'); p.add_argument('--iface'); p.add_argument('--server-ip'); args=p.parse_args()
if args.list: show_interfaces(); raise SystemExit
if not args.iface or not args.server_ip: p.error('Provide --iface and --server-ip')
ip=str(ipaddress.IPv4Address(args.server_ip))
model=joblib.load('network_model.joblib')
with sqlite3.connect('security.db') as c:
    c.execute('CREATE TABLE IF NOT EXISTS network_events(id INTEGER PRIMARY KEY, ts REAL, source TEXT, destination TEXT, packets INTEGER, connections INTEGER, resets INTEGER, duration REAL, protocol TEXT, ports INTEGER, score REAL, result TEXT)')
print('Monitoring inbound TCP to lab server port 5000; Ctrl+C stops.')
try:
    while True:
        groups={}; start=time.monotonic()
        def collect(pkt):
            if IP not in pkt or TCP not in pkt: return
            a,b=pkt[IP],pkt[TCP]
            if a.dst!=ip or b.dport!=5000: return
            f=int(b.flags)
            if a.src not in groups and len(groups)>=256: return
            bucket=groups.setdefault(a.src,[])
            if len(bucket)<10000: bucket.append((b.dport,int(bool(f&2) and not bool(f&16)),int(bool(f&4))))
        sniff(iface=args.iface,filter=f'tcp and dst host {ip} and dst port 5000',timeout=5,store=False,prn=collect)
        elapsed=time.monotonic()-start
        for source,rows in groups.items():
            x=summarize(rows,elapsed); score=float(model.predict_proba([x])[0,1]); result='Suspicious' if score>=.8 else 'Normal'
            with sqlite3.connect('security.db') as c:
                c.execute('INSERT INTO network_events(ts,source,destination,packets,connections,resets,duration,protocol,ports,score,result) VALUES(?,?,?,?,?,?,?,?,?,?,?)',(time.time(),source,ip,*x[:4],'TCP',x[5],score,result))
            print(source, 'packets=',x[0], 'SYN=',x[1], 'RST=',x[2],result,round(score,2),flush=True)
except KeyboardInterrupt: print('Capture stopped')
