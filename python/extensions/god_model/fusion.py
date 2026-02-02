#!/usr/bin/env python3
"""GOD Model Fusion Swarms - Hub-and-Spoke Automation"""
import os, json, hashlib, logging
from datetime import datetime
from typing import Dict, Any, List
from dataclasses import dataclass, field
from enum import Enum

audit = logging.getLogger("fusion")
audit.setLevel(logging.INFO)
if not audit.handlers:
    h = logging.FileHandler("/tmp/fusion_audit.log")
    h.setFormatter(logging.Formatter('%(asctime)s | %(message)s'))
    audit.addHandler(h)

class Status(Enum):
    PENDING="pending"; APPROVED="approved"; EXECUTING="executing"; COMPLETED="completed"; FAILED="failed"

@dataclass
class Command:
    id: str; type: str; payload: Dict; status: Status=Status.PENDING
    created: str=field(default_factory=lambda: datetime.now().isoformat())
    result: Any=None; error: str=None

class CentralHub:
    def __init__(self): self.cmds={}
    def submit(self, typ: str, payload: Dict, approve: bool=True) -> Command:
        cid = hashlib.sha256(f"{typ}{datetime.now()}{payload}".encode()).hexdigest()[:16]
        cmd = Command(id=cid, type=typ, payload=payload)
        self.cmds[cid] = cmd
        audit.info(f"Submitted: {cid} | {typ}")
        if not approve: self._exec(cid)
        return cmd
    def approve(self, cid: str, ok: bool=True):
        cmd = self.cmds.get(cid)
        if cmd and cmd.status == Status.PENDING:
            cmd.status = Status.APPROVED if ok else Status.FAILED
            if ok: self._exec(cid)
        return cmd
    def _exec(self, cid: str):
        cmd = self.cmds[cid]; cmd.status = Status.EXECUTING
        try:
            handlers = {'webhook': self._webhook, 'batch': self._batch, 'file': self._file, 'shell': self._shell}
            cmd.result = handlers.get(cmd.type, lambda x: None)(cmd.payload)
            cmd.status = Status.COMPLETED
        except Exception as e:
            cmd.error = str(e); cmd.status = Status.FAILED
    def _webhook(self, p): 
        import requests
        r = requests.post(p['url'], json=p.get('data', {}), headers={'X-Fusion-Token': os.getenv('FUSION_TOKEN', 'secret')}, timeout=30)
        return {'ok': r.status_code == 200}
    def _batch(self, p): return get_batch().execute(p.get('tools', []))
    def _file(self, p):
        if p.get('op') == 'read':
            with open(p['path']) as f: return {'content': f.read()}
        elif p.get('op') == 'write':
            with open(p['path'], 'w') as f: f.write(p['content']); return {'written': len(p['content'])}
    def _shell(self, p):
        import subprocess
        r = subprocess.run(p['cmd'], shell=True, capture_output=True, text=True, timeout=60)
        return {'out': r.stdout, 'err': r.stderr, 'code': r.returncode}

class N8NConnector:
    def __init__(self, url=None, token=None):
        self.url = url or os.getenv("N8N_URL", "http://localhost:5678")
        self.token = token or os.getenv("FUSION_TOKEN", "secret")
    def send(self, path: str, data: Dict) -> Dict:
        import requests
        try:
            r = requests.post(f"{self.url}/{path}", json=data, headers={'X-Fusion-Token': self.token}, timeout=30)
            return {'ok': r.status_code == 200, 'status': r.status_code}
        except Exception as e:
            return {'ok': False, 'error': str(e)}

class BatchExecutor:
    def __init__(self):
        self.tools = {
            'file_read': lambda p: open(p['path']).read(),
            'file_write': lambda p: open(p['path'], 'w').write(p['content']) or {'written': len(p['content'])},
            'shell': lambda p: __import__('subprocess').run(p['cmd'], shell=True, capture_output=True, text=True, timeout=60).__dict__,
            'http': lambda p: __import__('requests').request(p.get('method', 'GET'), p['url'], json=p.get('data'), timeout=30).__dict__,
        }
    def execute(self, tools: List[Dict]) -> List[Dict]:
        results = []
        for i, t in enumerate(tools):
            try:
                r = self.tools.get(t['tool'], lambda x: None)(t.get('params', {}))
                results.append({'step': i, 'tool': t['tool'], 'ok': True, 'result': r})
            except Exception as e:
                results.append({'step': i, 'tool': t['tool'], 'ok': False, 'error': str(e)})
                if not t.get('continue'): break
        return results

_hub = None
_n8n = None
_batch = None

def get_hub():
    global _hub
    if _hub is None: _hub = CentralHub()
    return _hub

def get_n8n(url=None, token=None):
    global _n8n
    if _n8n is None: _n8n = N8NConnector(url, token)
    return _n8n

def get_batch():
    global _batch
    if _batch is None: _batch = BatchExecutor()
    return _batch
