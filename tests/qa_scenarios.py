"""Run after python build_frontend.py with python tests/qa_scenarios.py."""
from math import isclose
import os
import shutil
from qa_browser import open_page, sync_playwright


def check_scenarios(browser, width):
    page = open_page(browser, width)
    page.set_default_timeout(8000)
    try:
        baseline = page.evaluate("""() => {
            const w = ACTModel.saveEngineering(3, Adaptive.defaults(3));
            ACTApp.openWork(w.id);
            return w;
        }""")
        page.locator('#result-panel [data-do="scenario-review"]').click()
        field = page.locator('#case-review [data-case="0"]')
        assert page.locator('#case-save').is_disabled()
        for invalid in ('', '-1', '1e999'):
            field.fill(invalid)
            assert page.locator('#case-save').is_disabled()
            assert page.locator('#case-output').inner_text() == ''
        field.fill('2000')
        assert '100%' in page.locator('#case-output').inner_text()
        page.locator('#case-reset').click()
        assert page.locator('#case-save').is_disabled()
        field.fill('2000')
        page.locator('#case-title').fill('Double throughput')
        page.locator('#case-note').fill('Peak demand')
        with page.expect_download() as download:
            page.locator('#case-report').click()
        report = download.value.path().read_text(encoding='utf-8')
        assert 'Double throughput' in report and 'Peak demand' in report
        assert page.locator('#case-review').evaluate('el => el.scrollWidth <= el.clientWidth + 2')
        page.locator('#case-save').click()
        assert page.evaluate('id => ACTModel.record(id)', baseline['id']) == baseline
        saved = page.evaluate("ACTModel.db.works.find(w => w.title === 'Double throughput')")
        assert saved['saved'] and baseline['id'] in saved['note']
        assert isclose(saved['result']['metrics'][0]['value'],
                       2 * baseline['result']['metrics'][0]['value'])
        assert not page._errors, page._errors
    finally:
        page.close()


if __name__ == '__main__':
    with sync_playwright() as pw:
        chrome = os.getenv('ACTCALC_CHROMIUM_EXECUTABLE') or shutil.which('chromium')
        browser = pw.chromium.launch(headless=True, executable_path=chrome)
        for width in (320, 390, 768, 1440):
            check_scenarios(browser, width)
        browser.close()
