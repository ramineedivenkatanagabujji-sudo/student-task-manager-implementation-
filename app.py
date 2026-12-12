"""StudyTrack WSGI application and local development server."""
import argparse
import json
import os
import re
import sqlite3
from http import HTTPStatus
from pathlib import Path
from socketserver import ThreadingMixIn
from wsgiref.simple_server import WSGIServer, make_server as wsgi_server
from repository import TaskRepository
from service import TaskService, ValidationError

STATIC = Path(__file__).resolve().parent / 'static'
ASSETS = {'/': ('index.html', 'text/html'), '/app.js': ('app.js', 'text/javascript'),
          '/style.css': ('style.css', 'text/css')}


def create_app(db_path='tasks.db'):
    """Construct a WSGI application using the existing service and repository."""
    service = TaskService(TaskRepository(db_path))

    def application(environ, start_response):
        def respond(status, body, content_type='application/json'):
            if content_type == 'application/json':
                body = json.dumps(body).encode('utf-8')
            start_response(f'{status} {HTTPStatus(status).phrase}', [
                ('Content-Type', content_type + '; charset=utf-8'),
                ('Content-Length', str(len(body))), ('Cache-Control', 'no-store'),
                ('X-Content-Type-Options', 'nosniff'),
                ('Content-Security-Policy', "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'"),
                ('Referrer-Policy', 'no-referrer')])
            return [body]

        def read_json():
            try:
                length = int(environ.get('CONTENT_LENGTH') or '0')
                if not 0 < length <= 16384:
                    raise ValueError()
                if environ.get('CONTENT_TYPE', '').split(';')[0].strip().lower() != 'application/json':
                    raise ValueError()
                return json.loads(environ['wsgi.input'].read(length))
            except (ValueError, UnicodeError):
                raise ValidationError('Provide valid JSON (maximum 16 KB).') from None

        method, path = environ['REQUEST_METHOD'], environ['PATH_INFO']
        try:
            if method == 'GET' and path in ASSETS:
                filename, kind = ASSETS[path]
                return respond(200, (STATIC / filename).read_bytes(), kind)
            if method == 'GET' and path == '/health':
                with service.repository.connection() as db:
                    db.execute('SELECT 1 FROM tasks LIMIT 1').fetchone()
                return respond(200, {'status': 'ok', 'database': 'reachable'})
            if path == '/api/tasks':
                if method == 'GET': return respond(200, service.list())
                if method == 'POST': return respond(201, service.create(read_json()))
                return respond(405, {'error': 'Method not allowed.'})
            match = re.fullmatch(r'/api/tasks/([1-9][0-9]{0,17})', path)
            if match:
                task_id = int(match.group(1))
                if method == 'PATCH':
                    task = service.set_completed(task_id, read_json())
                    return respond(200, task) if task else respond(404, {'error': 'Task not found.'})
                if method == 'DELETE':
                    return respond(200, {'deleted': True}) if service.delete(task_id) else respond(404, {'error': 'Task not found.'})
                return respond(405, {'error': 'Method not allowed.'})
            return respond(404, {'error': 'Not found.'})
        except ValidationError as exc:
            return respond(400, {'error': str(exc)})
        except sqlite3.Error:
            return respond(503, {'error': 'Database unavailable. Please retry.'})
    return application


class ThreadedWSGIServer(ThreadingMixIn, WSGIServer):
    daemon_threads = True


def make_server(host='127.0.0.1', port=8000, db_path='tasks.db'):
    return wsgi_server(host, port, create_app(db_path), server_class=ThreadedWSGIServer)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=int(os.environ.get('PORT', '8000')))
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--db', default=os.environ.get('TASK_DB', 'tasks.db'))
    args = parser.parse_args()
    with make_server(args.host, args.port, args.db) as server:
        print(f'Open http://{args.host}:{server.server_port}', flush=True)
        try: server.serve_forever()
        except KeyboardInterrupt: pass
