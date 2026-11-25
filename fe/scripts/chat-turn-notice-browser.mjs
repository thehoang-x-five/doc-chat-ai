// Real compact notice component with explicit callbacks; no API or model calls.
import assert from 'node:assert/strict';
import { mkdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL, fileURLToPath } from 'node:url';
const fe = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const origin = process.env.FE_TEST_ORIGIN || 'http://127.0.0.1:5174';
const output = path.join(fe, 'test-results', 'chat-turn-notice-' + new Date().toISOString().replaceAll(':', '-'));
const source = await fetch(origin + '/src/components/ui/button.tsx').then(r => r.text());
const react = source.match(/from\s+"([^"]*\/react\.js[^"]*)"/)?.[1];
assert.ok(react);
const modulePath = process.env.PUPPETEER_MODULE || path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js');
const { puppeteer } = await import(pathToFileURL(modulePath).href);
const browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true,
  args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
const receipt = { scope: 'Actual ChatTurnNotice with synthetic props; no serving or AI-quality claims.', checks: [], errors: [], unexpected: [] };
const check = (name, passed) => { receipt.checks.push({ name, passed: Boolean(passed) }); assert.ok(passed, name); console.log('PASS ' + name); };
const harness = `
import React from ${JSON.stringify(react)};
import ReactDOM from '/node_modules/.vite/deps/react-dom_client.js';
import { ChatTurnNotice } from '/src/components/chat/ChatTurnNotice.tsx';
import '/src/index.css'; import '/src/workspace.css';
const h=React.createElement;
window.fixture={retry:0,stop:0};
function Frame(){
 const [state,update]=React.useState({status:'cancelled',unanswered:true,streaming:false,stopping:false,vi:true});
 window.update=next=>update(previous=>({...previous,...next}));
 return h('main',{className:'workspace-main',style:{maxWidth:'760px',margin:'24px auto',padding:'16px'}},
  h(ChatTurnNotice,{...state,onRetry(){window.fixture.retry++},onStop(){window.fixture.stop++}}));
}
ReactDOM.createRoot(document.getElementById('root')).render(h(Frame));
`;
let page;
try {
 await mkdir(output,{recursive:true});
 page=await browser.newPage();
 page.on('pageerror',error=>receipt.errors.push(error.message));
 await page.setRequestInterception(true);
 page.on('request',request=>{
  const url=new URL(request.url());
  if(url.pathname==='/src/main.tsx')return void request.respond({status:200,contentType:'application/javascript',body:harness});
  if(url.pathname.startsWith('/api/') || url.origin!==origin && !['data:','blob:'].includes(url.protocol)){
   receipt.unexpected.push(request.url());return void request.abort();
  }
  void request.continue();
 });
 await page.evaluateOnNewDocument(()=>document.addEventListener('DOMContentLoaded',()=>document.documentElement.classList.add('dark'),{once:true}));
 await page.goto(origin,{waitUntil:'networkidle0'});
 await page.waitForSelector('[data-chat-turn-notice]');
 check('stopped_has_one_notice_and_one_retry',await page.evaluate(()=>document.querySelectorAll('[role=status]').length===1 && document.querySelectorAll('button').length===1 && document.body.textContent.includes('Đã dừng trả lời.') && !document.body.textContent.includes('Tin nhắn cuối')));
 await page.click('button');
 check('retry_is_explicit_once',await page.evaluate(()=>window.fixture.retry===1));
 for(const width of [1440,390,320]){
  await page.setViewport({width,height:500});
  check('no_overlap_'+width,await page.evaluate(()=>{
   const notice=document.querySelector('[data-chat-turn-notice]');
   const text=notice.querySelector('span').getBoundingClientRect();
   const button=notice.querySelector('button').getBoundingClientRect();
   return document.documentElement.scrollWidth<=innerWidth && text.right<=button.left && button.right<=innerWidth;
  }));
  await page.screenshot({path:path.join(output,'stopped-'+width+'.png'),fullPage:true});
 }
 for(const status of ['failed','running','resume_queued','waiting_human']){
  await page.evaluate(status=>window.update({status}),status);
  await page.waitForFunction(status=>document.body.textContent.includes(({failed:'Agent chưa hoàn tất',running:'Agent đang xử lý',resume_queued:'Đang chờ tiếp tục',waiting_human:'Đang chờ câu trả lời'})[status]),{},status);
  check(status+'_never_duplicates_unanswered_notice',await page.evaluate(()=>document.querySelectorAll('[role=status]').length===1 && !document.body.textContent.includes('Tin nhắn cuối')));
  if(status==='running'){
   await page.click('button');
   check('running_keeps_stop_and_no_retry',await page.evaluate(()=>window.fixture.stop===1 && window.fixture.retry===1));
  }
  if(['resume_queued','waiting_human'].includes(status))check(status+'_cannot_resend',await page.$$eval('button',rows=>rows.length===0));
 }
 await page.evaluate(()=>window.update({status:undefined,vi:false}));
 await page.waitForFunction(()=>document.body.textContent.includes('The last message has no reply.'));
 check('ordinary_unanswered_retains_one_notice_and_retry',await page.$$eval('[role=status]',rows=>rows.length===1));
 await page.evaluate(()=>window.update({streaming:true}));
 await page.waitForSelector('[data-chat-turn-notice]',{hidden:true});
 check('streaming_hides_stale_notices',!(await page.$('[data-chat-turn-notice]')));
 await page.evaluate(()=>window.update({streaming:false,unanswered:false}));
 check('answered_has_no_notice',!(await page.$('[data-chat-turn-notice]')));
 check('no_browser_or_network_errors',receipt.errors.length===0&&receipt.unexpected.length===0);
} catch(error) { receipt.failure=error.stack;process.exitCode=1; }
finally {
 receipt.passed=!receipt.failure&&receipt.checks.every(row=>row.passed);
 await writeFile(path.join(output,'result.json'),JSON.stringify(receipt,null,2),{flag:'wx'});
 console.log(output);await browser.close();
}
