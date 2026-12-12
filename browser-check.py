"""Optional browser smoke test; requires Playwright and a Chromium browser.
Run from repository root: python evidence/browser-check.py
Set CHROMIUM_PATH to use a system Chromium instead of Playwright's bundled browser.
"""
import os
import sys
import tempfile
import threading
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import make_server
from playwright.sync_api import sync_playwright, expect

with tempfile.TemporaryDirectory() as tmp:
    server = make_server(port=0, db_path=Path(tmp) / 'browser.db')
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as p:
            kwargs = {'headless': True}
            if os.environ.get('CHROMIUM_PATH'):
                kwargs['executable_path'] = os.environ['CHROMIUM_PATH']
            browser = p.chromium.launch(**kwargs)
            page = browser.new_page(viewport={'width': 1200, 'height': 900}, device_scale_factor=1)
            page.goto(f'http://127.0.0.1:{server.server_port}/')
            expect(page.locator('#empty')).to_be_visible()
            print('PASS: Initial empty dashboard loads.')
            for title, date, priority in [('Submit software architecture report','2026-12-16','High'),('Prepare database design notes','2026-12-18','Medium'),('Review Python fundamentals','2026-12-20','Low')]:
                page.locator('input[name=title]').fill(title)
                page.locator('input[name=due_date]').fill(date)
                page.locator('select[name=priority]').select_option(priority)
                page.get_by_role('button', name='+ Add task').click()
                expect(page.get_by_text(title,exact=True)).to_be_visible()
            expect(page.locator('#total')).to_have_text('3')
            print('PASS: Three tasks added using the browser form.')
            page.get_by_role('checkbox',name='Mark Review Python fundamentals completed').check()
            expect(page.locator('#completed')).to_have_text('1')
            expect(page.locator('#pending')).to_have_text('2')
            print('PASS: Completion updates the dashboard counts.')
            page.locator('#filter').select_option('completed')
            expect(page.locator('#tasks li')).to_have_count(1)
            page.locator('#filter').select_option('all')
            print('PASS: Completed filter displays one matching task.')
            page.reload()
            expect(page.locator('#total')).to_have_text('3')
            expect(page.locator('#completed')).to_have_text('1')
            print('PASS: Data survives browser reload.')
            page.screenshot(path=str(Path(__file__).resolve().parent / 'dashboard.png'), full_page=True)
            page.once('dialog', lambda dialog: dialog.accept())
            page.get_by_role('button',name='Delete Prepare database design notes').click()
            expect(page.locator('#total')).to_have_text('2')
            print('PASS: Delete confirmation removes the selected task.')
            browser.close()
    finally:
        server.shutdown(); server.server_close(); thread.join()
print('All browser checks passed.')
