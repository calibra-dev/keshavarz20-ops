import json, tempfile, pathlib, hashlib, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from playwright.sync_api import sync_playwright
from openpyxl import Workbook, load_workbook
from datetime import datetime
root=pathlib.Path(__file__).parent
html=root/'index.html'
assert hashlib.sha256(html.read_bytes()).hexdigest()=='385b70990a53375b392c1f03e17f020f2d7c8d35c4a97fe2e299699a82b579dd'
print('PASS exact HTML SHA256',flush=True)
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/index.html'
passed=[]
def check(name,condition):
 assert condition,name
 passed.append(name);print('PASS',name,flush=True)
with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
 pth=pathlib.Path(tmp)
 def fixture(name,sheets):
  w=Workbook();w.remove(w.active)
  for n,rows in sheets:
   s=w.create_sheet(n)
   for r in rows:s.append(r)
  p=pth/name;w.save(p);return p
 browser=pw.chromium.launch(headless=True,args=['--no-sandbox'])
 ctx=browser.new_context(viewport={'width':1366,'height':900},accept_downloads=True)
 ctx.route('https://**/*',lambda route:route.abort())
 page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept())
 page.goto(url,wait_until='domcontentloaded')
 page.wait_for_selector('#tabs button')
 def settings():page.locator('#tabs button').nth(9).click()
 def state():return page.evaluate('JSON.parse(JSON.stringify(DATA))')
 def upload(p):
  settings();page.locator('#allExcelFile').set_input_files(str(p));page.wait_for_selector('#excel-preview')
 def mode(m):page.locator('#imp_mode').select_option(m)
 def commit():
  page.locator('#commitExcel').click();page.wait_for_selector('#excel-preview',state='detached')
 def cancel():page.get_by_role('button',name='انصراف',exact=True).click()
 def undo():settings();page.get_by_role('button',name='بازگردانی پشتیبان قبلی').click()
 check('initial ten tabs',page.locator('#tabs button').count()==10)
 original=state()
 complete=fixture('all.xlsx',[
 ('بانک‌ها',[['شناسه','نام','موجودی اولیه (ریال)','پس‌انداز'],['bank_a','آزمایشی الف',1000000,'خیر'],['bank_b','آزمایشی ب',200000,'بله']]),
 ('ورودی',[['شناسه','بانک','تاریخ','مبلغ (ریال)','نوع','شرح'],['inc1','آزمایشی الف','1405/09/12',100000,'پوز','test']]),
 ('خروجی',[['شناسه','بانک','تاریخ','مبلغ (ریال)','نوع پرداخت','شرح'],['out1','آزمایشی الف','1405/09/12',10000,'نقدی','test']]),
 ('تبادل',[['شناسه','از','به','تاریخ','مبلغ (ریال)'],['tr1','آزمایشی الف','آزمایشی ب','1405/09/12',30000]]),
 ('چک‌ها',[['شناسه','بانک','شماره چک','صیادی','تاریخ ثبت','سررسید','مبلغ (ریال)','طرف حساب','شرح','وضعیت','تاریخ پاس‌شدن','مهاجرت‌شده'],['ck1','آزمایشی الف','000123','0012345678901234','1405/09/01','1405/09/12',40000,'شرکت آزمایشی','','پاس‌شده','1405/09/12','خیر'],['ck2','آزمایشی الف','000124','','1405/09/01','1405/09/20',50000,'شرکت آزمایشی','','در جریان','','خیر']]),
 ('بیمه',[['شناسه','نام/نوع','تاریخ ثبت','مبلغ (ریال)','تاریخ واریز','مبلغ واریز (ریال)'],['ins1','بیمه آزمایشی','1405/09/12',70000,'1405/09/12',0]]),
 ('متفرقه',[['شناسه','بانک','تاریخ','مبلغ (ریال)','شرح'],['misc1','آزمایشی الف','1405/09/12',5000,'test']]),
 ('لیست‌ها',[['گروه','نام'],['شرکت‌های دارویی','شرکت آزمایشی'],['انواع ورودی','پوز'],['انواع بیمه','بیمه آزمایشی']]),
 ('تعطیلات',[['تاریخ','شرح'],['1405/09/13','تعطیل آزمایشی']])])
 upload(complete);mode('restore')
 check('all-sheet restore validation',page.locator('#commitExcel').is_enabled())
 commit(); baseline=state()
 check('all seven record categories', [len(baseline[k]) for k in ['banks','incomes','outflows','transfers','checks','insurance','misc']]==[2,1,1,1,2,1,1])
 check('bank total exact',page.evaluate('totalBook()')==1245000)
 check('transfer debit and credit exact',page.evaluate('DATA.banks.map(bankBook)')==[1015000,230000])
 check('commitments exact',page.evaluate('totalCommit()')==50000)
 check('profit exact',page.evaluate('plMonth(140509).profit')==45000)
 check('leading zeros retained',baseline['checks'][0]['chqNo']=='000123' and baseline['checks'][0]['sayadi']=='0012345678901234')
 check('insurance zero retained',baseline['insurance'][0]['depAmount']==0)
 check('settings preserved',baseline['settings']['holidays']['1405/09/13']=='تعطیل آزمایشی' and 'شرکت آزمایشی' in baseline['settings']['pharmacies'])
 page.reload(wait_until='domcontentloaded');check('native localStorage persists after reload',state()==baseline)
 for i in range(10):
  page.locator('#tabs button').nth(i).click();check('render tab '+str(i),len(page.locator('#view').inner_text())>10)
 settings()
 with page.expect_download() as dl:page.evaluate('exportExcel()')
 exported=pth/'exported.xlsx';dl.value.save_as(exported)
 w=load_workbook(exported);check('export readable all nine sheets',len(w.sheetnames)==9)
 upload(exported);mode('restore');check('export reimport valid',page.locator('#commitExcel').is_enabled());commit();check('exact export roundtrip',state()==baseline)
 upload(exported);mode('add');check('duplicate records skipped',page.evaluate('IMPORT_PLAN.sheets.every(s=>s.err.length===0&&s.ok.length===0)'));cancel()
 add=fixture('add.xlsx',[('ورودی',[['بانک','تاریخ','مبلغ (تومان)','نوع'],['آزمایشی الف','۱۴۰۵/۰۹/۱۲',1234,'پوز']])])
 upload(add);mode('add');check('valid add',page.locator('#commitExcel').is_enabled());commit();check('toman exactly 10x',page.evaluate('totalBook()')==1257340)
 upload(add);mode('add');check('repeat no-id skipped',page.evaluate('IMPORT_PLAN.sheets.every(s=>s.err.length===0&&s.ok.length===0)'));cancel();undo();check('rollback exact',state()==baseline)
 for name,rows in [
 ('negative',[['بانک','تاریخ','مبلغ'],['آزمایشی الف','1405/09/12',-1]]),
 ('date',[['بانک','تاریخ','مبلغ'],['آزمایشی الف','1405/09/31',100]]),
 ('formula',[['بانک','تاریخ','مبلغ'],['آزمایشی الف','1405/09/12','=1+1']]),
 ('unknown-bank',[['بانک','تاریخ','مبلغ'],['unknown','1405/09/12',100]]),
 ('ambiguous',[['بانک','تاریخ','مبلغ (ریال)','مبلغ (تومان)'],['آزمایشی الف','1405/09/12',100,100]])]:
  upload(fixture(name+'.xlsx',[('ورودی',rows)]));check(name+' blocked',page.locator('#commitExcel').is_disabled() and state()==baseline);cancel()
 upload(fixture('transfer.xlsx',[('تبادل',[['از','به','تاریخ','مبلغ'],['آزمایشی الف','آزمایشی الف','1405/09/12',100]])]));check('self-transfer blocked',page.locator('#commitExcel').is_disabled());cancel()
 upload(fixture('empty.xlsx',[('ورودی',[['بانک','تاریخ','مبلغ']])]));mode('replace');check('empty section replacement valid',page.locator('#commitExcel').is_enabled());commit();check('only income cleared',state()['incomes']==[] and state()['checks']==baseline['checks']);undo();check('empty replacement rollback',state()==baseline)
 bad=pth/'bad.xlsx';bad.write_bytes(b'Not ZIP');settings();page.locator('#allExcelFile').set_input_files(str(bad));page.wait_for_function('document.getElementById("excelStatus").textContent===""');check('corrupt workbook rejected',state()==baseline and not page.locator('#excel-preview').count())
 settings()
 with page.expect_download() as dl:page.evaluate('downloadAllTemplate()')
 template=pth/'template.xlsx';dl.value.save_as(template);t=load_workbook(template);check('template ten sheets',len(t.sheetnames)==10 and t['چک‌ها'].max_row==1)
 page.set_viewport_size({'width':390,'height':844});settings();check('mobile RTL no overflow',page.evaluate('document.documentElement.dir==="rtl" && document.documentElement.scrollWidth <= innerWidth+2'))
 check('no JS exceptions',not errors)
 browser.close()
server.shutdown()
print('TOTAL PASSED',len(passed)+1,flush=True)
