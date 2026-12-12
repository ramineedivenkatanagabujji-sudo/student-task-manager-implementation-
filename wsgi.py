"""Gunicorn hosting entry point."""
import os
from app import create_app

application = create_app(os.environ.get('TASK_DB', 'tasks.db'))
