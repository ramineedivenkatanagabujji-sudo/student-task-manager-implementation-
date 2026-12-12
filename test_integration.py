import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from app import make_server

class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = Path(self.temp.name) / 'test.db'
        self.start_server()
        self.addCleanup(self.stop_server)

    def start_server(self):
        self.server = make_server(port=0, db_path=self.db)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f'http://127.0.0.1:{self.server.server_port}'

    def stop_server(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join()

    def call(self, path, method='GET', data=None):
        body = json.dumps(data).encode() if data is not None else None
        request = Request(self.url + path, data=body, method=method,
                          headers={'Content-Type': 'application/json'})
        try:
            with urlopen(request, timeout=5) as response:
                return response.status, json.load(response)
        except HTTPError as response:
            return response.code, json.load(response)

    def create(self, **overrides):
        task = {'title':'Architecture report','due_date':'2026-12-16','priority':'High'}
        return self.call('/api/tasks', 'POST', task | overrides)

    def test_health(self):
        self.assertEqual(self.call("/health"), (200, {"status":"ok", "database":"reachable"}))

    def test_frontend_served(self):
        with urlopen(self.url + '/', timeout=5) as response:
            self.assertIn(b'My academic tasks', response.read())
        for path in ('/app.js', '/style.css'):
            with urlopen(self.url + path, timeout=5) as response:
                self.assertEqual(response.status, 200)

    def test_create_and_list(self):
        self.assertEqual(self.call('/api/tasks'), (200, []))
        status, task = self.create()
        self.assertEqual(status, 201)
        self.assertFalse(task['completed'])
        self.assertEqual(self.call('/api/tasks'), (200, [task]))

    def test_update_and_reopen(self):
        _, task = self.create()
        path = f"/api/tasks/{task['id']}"
        status, updated = self.call(path, 'PATCH', {'completed':True})
        self.assertEqual(status, 200); self.assertTrue(updated['completed'])
        self.assertFalse(self.call(path, 'PATCH', {'completed':False})[1]['completed'])

    def test_delete(self):
        _, task = self.create()
        self.assertEqual(self.call(f"/api/tasks/{task['id']}", 'DELETE'), (200, {'deleted':True}))
        self.assertEqual(self.call('/api/tasks'), (200, []))

    def test_invalid_inputs(self):
        for bad in ({'title':'  '}, {'due_date':'2026-02-30'}, {'priority':'Urgent'}, {'title':'x'*101}):
            with self.subTest(bad=bad):
                self.assertEqual(self.create(**bad)[0], 400)
        self.assertEqual(self.call('/api/tasks'), (200, []))

    def test_invalid_update_and_missing_task(self):
        _, task = self.create()
        self.assertEqual(self.call(f"/api/tasks/{task['id']}", 'PATCH', {'completed':'true'})[0], 400)
        self.assertEqual(self.call('/api/tasks/9999', 'PATCH', {'completed':True})[0], 404)
        self.assertEqual(self.call('/api/tasks/9999', 'DELETE')[0], 404)

    def test_persistence_after_restart(self):
        _, task = self.create()
        self.stop_server(); self.start_server()
        self.assertEqual(self.call('/api/tasks'), (200, [task]))

    def test_sql_like_title_is_data(self):
        text = "Task'); DROP TABLE tasks; --"
        status, task = self.create(title=text)
        self.assertEqual(status, 201); self.assertEqual(task['title'], text)
        self.assertEqual(self.call('/api/tasks'), (200, [task]))

if __name__ == '__main__': unittest.main()
