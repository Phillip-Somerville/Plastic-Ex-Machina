"""Headless acceptance test of every pane at iPad width (820 x 1180), against a running server.
Usage: python3 ui_acceptance.py BASE_URL SHOTS_DIR"""
import sys, os, json, re
from playwright.sync_api import sync_playwright
BASE, SHOTS = sys.argv[1:3]; os.makedirs(SHOTS, exist_ok=True); res = {}; errors = []
def check(name, cond): res[name] = bool(cond)
with sync_playwright() as p:
    chrome = os.environ.get('PEM_CHROME') or ('/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None)   # else Playwright's own Chromium
    b = p.chromium.launch(executable_path=chrome, args=['--no-sandbox'])
    pg = b.new_page(viewport={'width': 820, 'height': 1180}, device_scale_factor=1)
    pg.on('pageerror', lambda e: errors.append(str(e))); pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' and 'fonts.g' not in m.text and 'ERR_' not in m.text else None)
    pg.goto(BASE, wait_until='domcontentloaded'); pg.wait_for_function("document.querySelector('#estate').textContent.includes('Education')")
    import urllib.request; reported = json.load(urllib.request.urlopen(BASE.rstrip('/') + '/api/status'))['education']['generation']   # was the literal 'education-v1' (gen1 only)
    check('status_shown', reported in pg.inner_text('#estate') and bool(reported))
    # Feed: a passage with an unfamiliar word
    pg.fill('#feed-title', 'Shore notes'); pg.fill('#feed-text', 'The blorvex stood in the shallows of the river while the light failed.\n\nBy morning a second blorvex had joined it near the reeds.')
    pg.click('#feed-go'); pg.wait_for_selector('#feed-out .thread')
    t = pg.inner_text('#feed-out')
    check('feed_conserved_and_verified', 'verified' in t and 'Conserved' in t); check('feed_interlinear', pg.locator('#feed-out .tok').count() > 15)
    check('feed_kinds_labelled', 'Faithful' in t and 'Prospective' in t); check('feed_asks', 'blorvex' in t and 'asked' in t)
    pg.screenshot(path=f'{SHOTS}/1_feed.png', full_page=True)
    # Teach: the question appears; answer it
    pg.click('nav [data-pane=teach]'); pg.wait_for_selector('#questions .q')
    check('teach_question_listed', 'blorvex' in pg.inner_text('#questions'))
    pg.click('[data-answer=blorvex]'); pg.fill('#t-def', 'a small pastry filled with jam'); pg.fill('#t-symbol', 'noun.food/NN'); pg.click('#teach-go'); pg.wait_for_selector('#teach-out .out')
    check('teach_applied', 'noun.food/NN' in pg.inner_text('#teach-out') and 're-read' in pg.inner_text('#teach-out'))
    pg.click('[data-tmode=correct]'); pg.fill('#t-word', 'blorvex'); pg.fill('#t-def', 'a large wading bird with long legs'); pg.fill('#t-symbol', 'noun.animal/NN'); pg.click('#teach-go')
    pg.wait_for_function("document.querySelector('#teach-out').innerText.includes('Corrected')")
    tt = pg.inner_text('#teach-out'); check('correction_keeps_both', 'Superseded' in tt and 'Current' in tt and 'noun.animal/NN' in tt)
    pg.screenshot(path=f'{SHOTS}/2_teach.png', full_page=True)
    # Feed again: the taught word is linked and classified
    pg.click('nav [data-pane=feed]'); pg.fill('#feed-title', 'Shore notes, later'); pg.fill('#feed-text', 'Each blorvex fed patiently in the shallows.'); pg.click('#feed-go')
    pg.wait_for_function("document.querySelector('#feed-out').innerText.includes('Shore notes, later')")
    check('later_occurrence_taught', pg.locator('#feed-out .tok.taught').count() >= 1 and 'noun.animal/NN' in pg.inner_text('#feed-out .thread'))
    pg.locator('#feed-out .tok.taught').first.click(); check('definition_expansion', 'wading bird' in pg.inner_text('#feed-out .expansion'))
    # Converse: recall, ask, repair
    pg.click('nav [data-pane=converse]'); pg.fill('#conv-text', 'river shallows reeds'); pg.click('#conv-go'); pg.wait_for_selector('#conv-out .out')
    check('recall_faithful', 'Faithful' in pg.inner_text('#conv-out') and 'sha256' in pg.inner_text('#conv-out'))
    pg.click('[data-mode=ask]'); pg.fill('#conv-text', 'blorvex'); pg.click('#conv-go'); pg.wait_for_function("document.querySelector('#conv-out').innerText.includes('taught as')")
    check('ask_shows_teaching', 'wading bird' in pg.inner_text('#conv-out'))
    pg.click('[data-mode=repair]'); pg.fill('#conv-text', 'She walked down to the ___ to watch the boats.'); pg.click('#conv-go'); pg.wait_for_function("document.querySelector('#conv-out').innerText.includes('Retrospective')")
    check('repair_retrospective', 'Likely symbols' in pg.inner_text('#conv-out'))
    pg.locator('[data-fb]').first.click()
    pg.screenshot(path=f'{SHOTS}/3_converse.png', full_page=True)
    # Associate
    pg.click('nav [data-pane=associate]'); pg.fill('#a-word', 'river'); pg.click('#assoc-go'); pg.wait_for_selector('#assoc-out .out', timeout=240000)
    at = pg.inner_text('#assoc-out'); check('associate_both_arms', 'By symbolic context' in at and 'By literal context' in at)
    pg.screenshot(path=f'{SHOTS}/4_associate.png', full_page=True)
    # Reinterpret
    pg.click('nav [data-pane=reinterpret]'); pg.wait_for_function("document.querySelectorAll('#ri-pick option').length > 2")
    val = pg.eval_on_selector_all('#ri-pick option', "os => os.filter(o => o.textContent.startsWith('Shore notes (')).map(o => o.value)")[0]
    pg.select_option('#ri-pick', val); pg.wait_for_selector('#ri-out .out')
    rt = pg.inner_text('#ri-out'); check('reinterpret_versions_and_proof', 'rebuilt from its units and matches' in rt and 'Current reading' in rt and rt.count('Earlier reading') >= 2)
    pg.screenshot(path=f'{SHOTS}/5_reinterpret.png', full_page=True)
    # Library and estate
    pg.click('nav [data-pane=library]'); pg.wait_for_selector('#lib-list a'); pg.locator('#lib-list a').first.click(); pg.wait_for_selector('#lib-view .thread')
    check('library_passage', 'verified' in pg.inner_text('#lib-view'))
    pg.fill('#u-form', 'river'); pg.click('#u-go'); pg.wait_for_selector('#u-out .out'); check('unit_certificate', 'exact' in pg.inner_text('#u-out'))
    pg.click('#cap-go'); pg.wait_for_selector('#est-out table'); check('capacity', 'personal' in pg.inner_text('#est-out'))
    pg.fill('#exp-pass', 'acceptance passphrase 7'); pg.click('#exp-go'); pg.wait_for_function("document.querySelector('#est-out').innerText.includes('Exported')"); check('export_encrypted', 'encrypted' in pg.inner_text('#est-out'))
    pg.screenshot(path=f'{SHOTS}/6_library.png', full_page=True)
    # External comparison: off by default, separate, never ingested
    pg.click('nav [data-pane=external]'); check('external_off_by_default', not pg.is_visible('#ext-box'))
    pg.check('#ext-on'); pg.fill('#ext-model', 'chas'); pg.fill('#ext-prompt', 'What is a blorvex?'); pg.fill('#ext-resp', 'A blorvex is a kind of heron.'); pg.click('#ext-go')
    pg.wait_for_function("document.querySelector('#ext-out').innerText.includes('external:chas')"); check('external_not_ingested', 'Ingested: no' in pg.inner_text('#ext-out'))
    pg.screenshot(path=f'{SHOTS}/7_external.png', full_page=True)
    # no horizontal overflow at iPad width
    check('no_horizontal_overflow', pg.evaluate('document.documentElement.scrollWidth') <= 822)
    # Anticipate (stage 5): inactive under the operational designation; active only under a scratch designation (ANTICIPATE=on)
    want_on = os.environ.get('ANTICIPATE') == 'on'
    pg.click('nav.panes button[data-pane=anticipate]'); pg.wait_for_function("document.querySelector('#an-status').textContent.length > 0")
    st = pg.inner_text('#an-status'); check('anticipate_status_shown', ('is active' in st) if want_on else ('inactive' in st))
    pg.fill('#an-text', 'The keeper walked the'); pg.click('#an-go'); pg.wait_for_selector('#an-out .out')
    t = pg.inner_text('#an-out')
    if want_on: check('anticipate_prospective_labelled', 'not recall' in t and 'equivalence' in t and 'Conserved support' in t and 'personal passages before event' in t)
    else: check('anticipate_abstains_when_inactive', 'Abstained' in t and 'not active' in t)
    pg.screenshot(path=f'{SHOTS}/9_anticipate.png', full_page=True)
    b.close()
res['page_errors'] = errors; res['all_pass'] = all(v for k, v in res.items() if k != 'page_errors') and not errors
print(json.dumps(res, indent=1)); json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results_ui.json'), 'w'), indent=1)
