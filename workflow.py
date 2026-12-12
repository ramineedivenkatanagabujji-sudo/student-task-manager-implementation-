"""Exercise the actual HTTP API on a local server or a deployed HTTPS URL."""
import json
import sys
import tempfile
import threading
from pathlib import Path
from urllib.request import Request, urlopen
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import make_server


def run(base):
    def call(path, method='GET', body=None):
        data = json.dumps(body).encode() if body is not None else None
        with urlopen(Request(base + path, data=data, method=method,
                             headers={'Content-Type': 'application/json'}), timeout=90) as r:
            result = json.load(r)
            print(f'{method} {path} -> {r.status}: {json.dumps(result)}')
            return r.status, result
    assert call('/health')[1]['status'] == 'ok'
    status, task = call('/api/tasks', 'POST', {'title':'Reviewer demo: architecture report', 'due_date':'2026-12-16','priority':'High'})
    assert status == 201 and not task['completed']
    path = '/api/tasks/' + str(task['id'])
    try:
        assert task in call('/api/tasks')[1]
        assert call(path, 'PATCH', {'completed':True})[1]['completed'] is True
        assert any(t['id'] == task['id'] and t['completed'] for t in call('/api/tasks')[1])
    finally:
        assert call(path, 'DELETE')[1]['deleted'] is True
    print('PASS: input -> validation -> SQLite -> output -> completion -> cleanup')

if __name__ == '__main__':
    if len(sys.argv) > 1:
        run(sys.argv[1].rstrip('/'))
    else:
        with tempfile.TemporaryDirectory() as tmp:
            with make_server(port=0, db_path=Path(tmp)/'demo.db') as server:
                t = threading.Thread(target=server.serve_forever, daemon=True); t.start()
                try: run(f'http://127.0.0.1:{server.server_port}')
                finally: server.shutdown(); t.join()
