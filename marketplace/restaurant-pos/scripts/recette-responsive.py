"""Read-only staging browser recipe. Requires Playwright Python + Chromium/WebKit.
Usage: SMARTCO_STAGING_URL=https://... SMARTCO_STORAGE_STATE=/secure/state.json SMARTCO_CONFIG_ID=... SMARTCO_STAGING_CONFIRMED=YES python scripts/recette-responsive.py
"""
import os, json
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
url=os.environ['SMARTCO_STAGING_URL']; auth=os.environ['SMARTCO_STORAGE_STATE']; config=os.environ['SMARTCO_CONFIG_ID']
assert os.environ.get('SMARTCO_STAGING_CONFIRMED')=='YES' and urlparse(url).scheme=='https' and config.isdigit(), 'Explicit HTTPS staging only'
formats=[('desktop',1440,900,'chromium'),('ipad-landscape',1024,768,'webkit'),('ipad-portrait',768,1024,'webkit'),('ipad-large',1366,1024,'webkit'),('android-tablet',800,1280,'chromium'),('iphone',390,844,'webkit'),('android-phone',360,800,'chromium')]
report=[]
with sync_playwright() as pw:
    for name,w,h,engine in formats:
        browser=getattr(pw,engine).launch()
        try:
            context=browser.new_context(storage_state=auth,viewport={'width':w,'height':h},has_touch=name!='desktop',device_scale_factor=1,service_workers='block')
            for screen in ['Plan de salle','Caisse','Serveur','Cuisine','Encaissement','Sessions']:
                page=context.new_page()
                try:
                    page.goto(url); page.get_by_role('button',name=screen,exact=True).click(); page.get_by_test_id('config45').select_option(config)
                    page.get_by_text('Dernière lecture Odoo',exact=False).wait_for(timeout=15000)
                    layout=page.evaluate('''() => ({width:document.documentElement.clientWidth,scrollWidth:document.documentElement.scrollWidth})''')
                    report.append({'format':name,'screen':screen,'engine':engine,'layout':layout,'no_global_overflow':layout['scrollWidth']<=layout['width']+1})
                except Exception as e: report.append({'format':name,'screen':screen,'error':str(e)[:250]})
                finally: page.close()
            context.close()
        finally: browser.close()
print(json.dumps(report,indent=2,ensure_ascii=False))
if any(not r.get('no_global_overflow',False) for r in report): raise SystemExit(1)
