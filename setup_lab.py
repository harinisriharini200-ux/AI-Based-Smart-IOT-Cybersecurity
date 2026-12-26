import json, secrets
from pathlib import Path
p=Path('config.json')
if not p.exists():
    p.write_text(json.dumps({'device_id':'ESP32-001','token':secrets.token_hex(16)},indent=2))
print('config.json ready. Copy its token into Arduino firmware; keep it private.')
