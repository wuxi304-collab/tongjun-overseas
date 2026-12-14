"""Submit a synthetic inquiry through the real built Japanese-to-English RFQ flow."""
import json
import os
import sys
from playwright.sync_api import sync_playwright

origin = sys.argv[1]
if not origin.startswith('http://127.0.0.1:'):
    raise SystemExit('test fixture must be loopback')
with sync_playwright() as driver:
    browser = driver.chromium.launch(executable_path=os.environ.get('RFQ_TEST_CHROMIUM'))
    ctx = browser.new_context()
    ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith(origin + '/') else r.abort())
    page = ctx.new_page()
    page.goto(origin + '/ja/rfq')
    page.locator('a.tj-primary').click()
    page.wait_for_url(origin + '/rfq?source=locale-ja')
    fields = {
        'name':'Test Reviewer', 'company':'Synthetic Buyer', 'email':'buyer@example.invalid',
        'country':'Japan', 'grade':'UNS S32750', 'standard':'ASTM A240',
        'size':'18 × 2000 × 6000 mm', 'qty':'12 tonnes',
        'application':'Synthetic heat exchanger procurement test',
        'certificate':'EN 10204 3.1', 'notes':'Ultrasonic testing scope to be confirmed'
    }
    for name, value in fields.items():
        page.locator(f'[name="{name}"]').fill(value)
    page.locator('#rfqForm input[type=checkbox][required]').check()
    with page.expect_response(lambda r: r.url.endswith('/api/rfq') and r.request.method == 'POST') as found:
        page.locator('#rfqForm button[type=submit]').click()
    response = found.value
    assert response.status == 202, response.status
    payload = response.json()
    assert payload['status'] == 'PENDING_REVIEW' and payload['duplicate'] is False, payload
    page.wait_for_url(origin + '/thank-you')
    print(json.dumps({'request_id':payload['request_id'], 'status':response.status,
                      'browser':browser.version,'thank_you':True,
                      'post':response.request.post_data_json}))
    browser.close()
