// Real reply component/auth/query/API transport with explicit doubles; no AI calls.
import assert from 'node:assert/strict';
import { mkdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL, fileURLToPath } from 'node:url';
const fe = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const origin = process.env.FE_TEST_ORIGIN || 'http://127.0.0.1:5174';
const out = path.join(fe, 'test-results', 'actor-wait-' + new Date().toISOString().replaceAll(':', '-'));
const source = await fetch(origin + '/src/components/agents/ActorWaitReply.tsx').then(r => r.text());
const react = source.match(/from\s+"([^"]*\/react\.js[^"]*)"/)?.[1];
const query = source.match(/from\s+"([^"]*react-query[^"]*)"/)?.[1];
assert.ok(react && query);
const modulePath = process.env.PUPPETEER_MODULE || path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js');
const { puppeteer } = await import(pathToFileURL(modulePath).href);
const browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true,
  args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
const receipt = { scope: 'Real component/query/auth with explicit API doubles; not live AI or serving business writes.', checks: [], errors: [], unexpected: [] };
const check = (name, value) => { receipt.checks.push({ name, passed: Boolean(value) }); console.log((value ? 'PASS ' : 'FAIL ') + name); assert.ok(value, name); };
const id = '12345678-1234-1234-1234-123456789abc';
const wait = { version: 'actor-wait:v1', id, run_id: id, actor_id: id, actor_run_id: id, question_message_id: id,
  revision: 1, status: 'pending', expires_at: '2099-01-01T00:00:00Z', automatic_retry: false };
const harness = `
import React from ${JSON.stringify(react)};
import ReactDOM from '/node_modules/.vite/deps/react-dom_client.js';
import { QueryClient, QueryClientProvider } from ${JSON.stringify(query)};
import { AuthProvider } from '/src/lib/auth.tsx';
import { useAuthStore } from '/src/lib/authStore.ts';
import { advanceSession } from '/src/lib/sessionScope.ts';
import { ActorWaitReply } from '/src/components/agents/ActorWaitReply.tsx';
import '/src/index.css';
const h=React.createElement;
const client=new QueryClient({defaultOptions:{queries:{retry:false,refetchOnWindowFocus:false}}});
useAuthStore.setState({user:{id:'fixture',role:'user',name:'Fixture',email:'fixture@example.invalid'},bootstrapped:true,loading:false});
function Frame(){
 const [vi,setVi]=React.useState(true);
 const [value,setValue]=React.useState(${JSON.stringify(wait)});
 window.probe={language:setVi,value:setValue,refresh(){client.invalidateQueries({queryKey:['actor-wait']})},
  principal(){advanceSession();useAuthStore.setState({user:{id:'new-user',role:'user',name:'New',email:'new@example.invalid'}})}};
 return h('main',{style:{maxWidth:'760px',margin:'24px auto',padding:'16px'}},
  h('p',null,vi?'Bạn muốn luyện chủ đề nào?':'Which topic should we practice?'),
  h(ActorWaitReply,{value,messageId:${JSON.stringify(id)},vi,onComplete(){window.fixture.completed++}}));
}
ReactDOM.createRoot(document.getElementById('root')).render(h(QueryClientProvider,{client},h(AuthProvider,null,h(Frame))));
`;
let page;
try {
 await mkdir(out,{recursive:true});
 page=await browser.newPage();
 page.on('pageerror', error=>receipt.errors.push(error.message));
 await page.setRequestInterception(true);
 page.on('request', request=>{
  const url=new URL(request.url());
  if(url.pathname==='/src/main.tsx')return void request.respond({status:200,contentType:'application/javascript',body:harness});
  if(url.pathname.startsWith('/api/') || url.origin!==origin && !['data:','blob:'].includes(url.protocol)){
   receipt.unexpected.push(request.url());return void request.abort();
  }
  void request.continue();
 });
 await page.evaluateOnNewDocument(wait=>{
  localStorage.setItem('accessToken','fixture-only');
  document.addEventListener('DOMContentLoaded',()=>document.documentElement.classList.add('dark'),{once:true});
  const f=window.fixture={data:wait,posts:[],completed:0,mode:'normal',gets:0};
  const original=window.fetch.bind(window);
  const json=(body,status=200)=>new Response(JSON.stringify(body),{status,headers:{'Content-Type':'application/json','Cache-Control':'no-store'}});
  window.fetch=async(input,options={})=>{
   const url=new URL(typeof input==='string'?input:input.url||input,location.origin);
   if(!url.pathname.startsWith('/api/'))return original(input,options);
   if(url.pathname.includes('/wait/')){
    if(options.method==='POST'){
     const body=JSON.parse(options.body);f.posts.push(body);
     if(f.mode==='post-error')return json({detail:'Unavailable'},503);
     f.data={...f.data,status:'queued',...(body.decision?{decision:body.decision}:{})};return json(f.data,202);
    }
    f.gets++;
    if(f.mode==='get-error')return json({detail:'Unavailable'},503);
    if(f.mode==='late')await new Promise(resolve=>{f.release=resolve});
    return json(f.data);
   }
   if(url.pathname.endsWith('/stop')){f.data={...f.data,status:'cancelled'};return json({event_type:'failed',payload:{status:'cancelled'}})}
   if(url.pathname==='/api/v1/auth/me')return json({id:'fixture',email:'fixture@example.invalid',full_name:'Fixture',role_global:'USER'});
   if(url.pathname==='/api/v1/workspaces')return json([]);
   throw new Error('Unexpected API '+url.pathname);
  };
 },wait);
 await page.goto(origin,{waitUntil:'networkidle0'});
 await page.waitForSelector('textarea');
 check('pending_has_compact_reply_and_stop', await page.$$('textarea').then(rows=>rows.length===1));
 for(const width of [1440,390,320]){
  await page.setViewport({width,height:850});
  check('layout_no_overlap_'+width, await page.evaluate(()=>{
   const area=document.querySelector('textarea').getBoundingClientRect();
   const buttons=[...document.querySelectorAll('form button')].map(n=>n.getBoundingClientRect());
   return document.documentElement.scrollWidth<=innerWidth && buttons.every(b=>b.left>=area.right && b.right<=innerWidth);
  }));
  await page.screenshot({path:path.join(out,'pending-'+width+'.png'),fullPage:true});
 }
 await page.type('textarea','Luyện ví dụ ngắn.');
 await page.evaluate(()=>{window.fixture.mode='post-error'});
 await page.click('button[aria-label="Trả lời làm rõ"]');
 await page.waitForSelector('[role="alert"]');
 check('failed_post_never_retries_automatically',await page.evaluate(()=>window.fixture.posts.length===1));
 await page.evaluate(()=>{window.fixture.mode='normal'});
 await page.click('button[aria-label="Trả lời làm rõ"]');
 await page.waitForFunction(()=>window.fixture.posts.length===2 && !document.querySelector('textarea'));
 check('manual_retry_reuses_same_nonce',await page.evaluate(()=>window.fixture.posts[0].idempotency_key===window.fixture.posts[1].idempotency_key));
 check('reply_does_not_send_checkpoint_or_grants',await page.evaluate(()=>Object.keys(window.fixture.posts[0]).sort().join(',')==='content,expected_revision,idempotency_key'));
 await page.evaluate(()=>{window.fixture.data.status='answered';window.probe.refresh()});
 await page.waitForFunction(()=>window.fixture.completed===1);
 await page.evaluate(()=>window.probe.refresh());
 check('answered_refreshes_history_once',await page.evaluate(()=>window.fixture.completed===1));
 await page.evaluate(()=>{window.fixture.data.status='pending';window.probe.refresh();window.probe.language(false)});
 await page.waitForSelector('textarea[aria-label="Reply to clarification"]');
 check('english_controls_render',Boolean(await page.$('button[aria-label="Reply to clarification"]')));
 await page.click('button[aria-label="Stop"]');
 await page.waitForFunction(()=>document.querySelector('[data-actor-wait]')?.textContent.includes('closed'));
 check('stop_closes_reply_without_submit',await page.evaluate(()=>window.fixture.posts.length===2));
 await page.evaluate(()=>{window.fixture.data.status='pending';window.fixture.mode='get-error';window.probe.refresh()});
 await page.waitForSelector('[role="alert"]');
 check('failed_refresh_hides_cached_form',!(await page.$('textarea')));
 await page.evaluate(()=>{window.fixture.mode='late';window.probe.refresh()});
 await page.waitForFunction(()=>typeof window.fixture.release==='function');
 await page.evaluate(()=>{window.fixture.mode='get-error';window.probe.principal();window.fixture.release()});
 await page.waitForFunction(()=>!document.querySelector('textarea'));
 check('late_old_session_never_restores_form',!(await page.$('textarea')));
 await page.evaluate(()=>{window.fixture.mode='normal';window.probe.refresh()});
 await page.waitForSelector('textarea');
 await page.type('textarea','PRIVATE-DRAFT');
 await page.evaluate(()=>window.probe.principal());
 await page.waitForFunction(()=>document.querySelector('textarea')?.value==='');
 check('session_change_clears_draft_and_retry_state',await page.$eval('textarea',node=>node.value===''));
 await page.evaluate(id=>{
  window.fixture.data={...window.fixture.data,status:'pending',kind:'approval',decision:null,proposed_action:{
   version:'actor-action-approval:v1',tool:'create_study_artifact:v1',payload_hash:'a'.repeat(64),model:null,
   arguments:{artifact_type:'quiz',title:'Bài luyện tập cần duyệt từ học liệu đã chọn',instruction:'Tạo 5 câu hỏi; chưa tạo trước khi duyệt.',count:5},
   sources:[{id,title:'Nguồn kiểm thử được chọn',version_id:id}]}};
  window.probe.refresh();
 },id);
 await page.waitForSelector('[data-action-approve]');
 check('approval_has_explicit_review_without_text_reply',!(await page.$('textarea')));
 check('approval_auto_model_is_reviewable',await page.evaluate(()=>document.querySelector('[data-actor-wait]').textContent.includes('Auto')));
 for(const width of [1440,390,320]){
  await page.setViewport({width,height:850});
  check('approval_layout_'+width,await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth&&
   [...document.querySelectorAll('[data-actor-wait] button')].every(node=>node.getBoundingClientRect().right<=innerWidth)));
  await page.screenshot({path:path.join(out,'approval-'+width+'.png'),fullPage:true});
 }
 const beforeApproval=await page.evaluate(()=>window.fixture.posts.length);
 await page.evaluate(()=>window.fixture.mode='post-error');
 await page.click('[data-action-approve]');
 await page.waitForSelector('[role="alert"]');
 check('approval_failed_post_does_not_retry',await page.evaluate(n=>window.fixture.posts.length===n+1,beforeApproval));
 await page.evaluate(()=>window.fixture.mode='normal');
 await page.click('[data-action-approve]');
 await page.waitForFunction(()=>!document.querySelector('[data-action-approve]'));
 check('approval_retry_keeps_nonce_and_frozen_hash',await page.evaluate(()=>{
  const rows=window.fixture.posts.slice(-2);return rows[0].decision==='approve'&&
   rows[0].idempotency_key===rows[1].idempotency_key&&rows[0].expected_action_hash==='a'.repeat(64)&&
   Object.keys(rows[0]).sort().join(',')==='decision,expected_action_hash,expected_revision,idempotency_key';
 }));
 await page.evaluate(()=>{window.fixture.data.status='pending';window.fixture.data.decision=null;window.probe.language(false);window.probe.refresh()});
 await page.waitForSelector('[data-action-reject]');
 await page.click('[data-action-reject]');
 await page.waitForFunction(()=>!document.querySelector('[data-action-reject]'));
 check('approval_rejection_is_explicit_and_localized',await page.evaluate(()=>window.fixture.posts.at(-1).decision==='reject'&&document.querySelector('[data-actor-wait]').textContent.includes('Rejected')));
 check('no_browser_errors',receipt.errors.length===0);
 check('no_unexpected_network',receipt.unexpected.length===0);
} catch(error){receipt.failure=error.message;process.exitCode=1;}
finally{
 receipt.passed=!receipt.failure&&receipt.checks.every(row=>row.passed);
 await writeFile(path.join(out,'result.json'),JSON.stringify(receipt,null,2),{flag:'wx'});
 console.log(path.join(out,'result.json'));
 await browser.close();
}
