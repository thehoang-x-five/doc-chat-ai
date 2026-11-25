// Actual floating Chat component and transport; explicit API doubles, no live AI.
import assert from 'node:assert/strict';
import { mkdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
const fe=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const origin=process.env.FE_TEST_ORIGIN||'http://127.0.0.1:5174';
const out=path.join(fe,'test-results','chat-stop-'+new Date().toISOString().replaceAll(':','-'));
const source=await fetch(origin+'/src/components/agents/ActorWaitReply.tsx').then(r=>r.text());
const react=source.match(/from\s+"([^"]*\/react\.js[^"]*)"/)?.[1];
const query=source.match(/from\s+"([^"]*react-query[^"]*)"/)?.[1];
assert.ok(react&&query);
const {puppeteer}=await import(pathToFileURL(process.env.PUPPETEER_MODULE||path.join(process.env.LOCALAPPDATA,'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js')).href);
const browser=await puppeteer.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--disable-background-networking','--no-first-run','--disable-sync']});
const receipt={scope:'Actual floating Chat + shared Stop with API doubles; no serving writes or model calls.',checks:[],errors:[],unexpected:[]};
const check=(name,value)=>{receipt.checks.push({name,passed:Boolean(value)});console.log((value?'PASS ':'FAIL ')+name);assert.ok(value,name)};
const id='12345678-1234-1234-1234-123456789abc';
let page;
const harness=`
import React from ${JSON.stringify(react)};
import ReactDOM from '/node_modules/.vite/deps/react-dom_client.js';
import { QueryClient, QueryClientProvider } from ${JSON.stringify(query)};
import { AuthProvider } from '/src/lib/auth.tsx';
import { I18nProvider } from '/src/lib/i18n/index.tsx';
import { useAuthStore } from '/src/lib/authStore.ts';
import { useBubbleStore } from '/src/stores/bubbleStore.ts';
import { useChatStore, globalAbortControllers } from '/src/stores/chatStore.ts';
import { FloatingChatBubble } from '/src/components/chat/FloatingChatBubble.tsx';
import { beginChatTurn } from '/src/lib/chatTurnControl.ts';
import { queryClient as client } from '/src/lib/queryClient.ts';
import '/src/index.css';
const id=${JSON.stringify(id)};
useAuthStore.setState({user:{id:'fixture',role:'user',name:'Fixture',email:'fixture@example.invalid'},bootstrapped:true,loading:false});
useBubbleStore.setState({conversationId:id,workspaceId:id,conversationTitle:'QA Stop',isOpen:true,isMinimized:false,model:'auto'});
window.probe={restart(){const controller=new AbortController();controller.signal.addEventListener('abort',()=>window.fixture.aborts++);globalAbortControllers.set(id,controller);useChatStore.getState().setSending(id,true)},owned(){return globalAbortControllers.has(id)}};
window.probe.restart();
window.probe.ready=()=>{globalAbortControllers.delete(id);useChatStore.getState().clearSending(id);client.setQueryData(['agent-run-control','fixture:'+id,id],[{id,conversation_id:id,status:'completed'}]);};
window.probe.hold=()=>{window.heldTurn=beginChatTurn({conversationId:id,workspaceId:id,current:()=>true,transports:globalAbortControllers});};
window.probe.release=()=>window.heldTurn.finish();
ReactDOM.createRoot(document.getElementById('root')).render(React.createElement(QueryClientProvider,{client},React.createElement(AuthProvider,null,React.createElement(I18nProvider,null,React.createElement(FloatingChatBubble)))));
`;
try{
 await mkdir(out,{recursive:true});
 page=await browser.newPage();
 page.on('pageerror',e=>receipt.errors.push(e.message));
 await page.setRequestInterception(true);
 page.on('request',request=>{
  const url=new URL(request.url());
  if(url.pathname==='/src/main.tsx')return void request.respond({status:200,contentType:'application/javascript',body:harness});
  if(url.pathname.startsWith('/api/')||url.origin!==origin&&!['data:','blob:'].includes(url.protocol)){receipt.unexpected.push(request.url());return void request.abort();}
  void request.continue();
 });
 await page.evaluateOnNewDocument(id=>{
  localStorage.setItem('accessToken','fixture-only');
  document.addEventListener('DOMContentLoaded',()=>document.documentElement.classList.add('dark'),{once:true});
  const f=window.fixture={aborts:0,posts:0,sends:0,nonces:[],cursors:[],snapshots:0,mode:'hold',status:'running'};
  const original=window.fetch.bind(window);
  const json=(body,status=200)=>new Response(JSON.stringify(body),{status,headers:{'Content-Type':'application/json'}});
  window.fetch=async(input,options={})=>{
   const url=new URL(typeof input==='string'?input:input.url||input,location.origin);
   if(!url.pathname.startsWith('/api/'))return original(input,options);
   if(url.pathname==='/api/v1/agent-runs'){f.snapshots++;return json([{id,conversation_id:id,status:f.status,event_sequence:1,state_version:1}]);}
   if(url.pathname==='/api/v1/chat/stream'){
    f.sends++;f.nonces.push(JSON.parse(options.body).idempotency_key);
    return new Response('event: token\ndata: '+JSON.stringify({content:'Fixture answer',index:0})+'\n\nevent: saved\ndata: '+JSON.stringify({message_id:id,conversation_id:id})+'\n\nevent: done\ndata: '+JSON.stringify({total_time_ms:1})+'\n\n',{headers:{'Content-Type':'text/event-stream'}});
   }
   if(url.pathname.endsWith('/events')){
    const after=Number(url.searchParams.get('after_sequence')||0);f.cursors.push(after);
    return json({items:after?[]:[{event_id:id,run_id:id,sequence:1,schema_version:'v1',event_type:'run_started',occurred_at:'2026-11-24T00:00:00Z',payload:{}}],next_sequence:1});
   }
   if(url.pathname.endsWith('/stop')){
    f.posts++;
    if(f.mode==='error')return json({detail:'Unavailable'},503);
    if(f.mode==='hold')await new Promise(resolve=>{f.release=resolve});
    return json({event_type:'failed',payload:{status:'cancelled'}});
   }
   if(url.pathname.endsWith('/messages'))return json({conversation_id:id,items:f.sends?[{id,role:'assistant',content:'Fixture answer',created_at:'2026-11-24T12:00:00Z',citations:[]}]:[]});
   if(url.pathname==='/api/v1/auth/me')return json({id:'fixture',email:'fixture@example.invalid',full_name:'Fixture',role_global:'USER'});
   if(url.pathname==='/api/v1/workspaces')return json([]);
   throw new Error('Unexpected API '+url.pathname);
  };
 },id);
 await page.goto(origin,{waitUntil:'networkidle0'});
 await page.waitForSelector('[data-floating-stop]');
 await page.waitForFunction(()=>window.fixture.cursors.includes(0));
 await page.waitForFunction(()=>window.fixture.cursors.includes(1));
 check('snapshot_replay_advances_the_real_event_cursor',await page.evaluate(()=>window.fixture.cursors[0]===0&&window.fixture.cursors.slice(1).every(value=>value===1)));
 check('reconnect_reads_do_not_submit_or_stop_a_turn',await page.evaluate(()=>window.fixture.posts===0&&window.fixture.aborts===0&&window.fixture.snapshots>=2));
 await page.click('[data-floating-stop]');
 await page.waitForFunction(()=>typeof window.fixture.release==='function');
 check('bubble_does_not_abort_before_server_ack',await page.evaluate(()=>window.fixture.aborts===0&&window.probe.owned()));
 check('stop_is_disabled_while_ack_pending',await page.$eval('[data-floating-stop]',node=>node.disabled));
 await page.evaluate(()=>window.fixture.release());
 await page.waitForFunction(()=>window.fixture.aborts===1);
 check('ack_releases_only_the_owned_transport',await page.evaluate(()=>!window.probe.owned()&&window.fixture.posts===1));
 await page.evaluate(()=>{window.fixture.mode='error';window.probe.restart()});
 await page.waitForSelector('[data-floating-stop]');
 await page.click('[data-floating-stop]');
 await page.waitForSelector('[role="alert"]');
 check('failed_ack_preserves_stop_and_transport',await page.evaluate(()=>window.fixture.aborts===1&&window.probe.owned()));
 await page.evaluate(()=>{window.fixture.mode='normal';window.fixture.status='waiting_human'});
 await page.click('[data-floating-stop]');
 await page.waitForFunction(()=>window.fixture.aborts===2);
 check('explicit_retry_can_stop_a_human_wait',await page.evaluate(()=>window.fixture.posts===3&&!window.probe.owned()));
 await page.evaluate(()=>{window.fixture.status='completed';window.probe.ready();});
 await page.waitForFunction(()=>!document.querySelector('[data-floating-stop]'));
 await page.type('textarea','A bounded request');
 await page.evaluate(()=>window.probe.hold());
 await page.keyboard.press('Enter');
 check('competing_surface_admission_keeps_the_draft',await page.$eval('textarea',node=>node.value==='A bounded request'));
 check('competing_surface_does_not_submit_a_second_turn',await page.evaluate(()=>window.fixture.sends===0));
 await page.evaluate(()=>window.probe.release());
 await page.keyboard.press('Enter');
 await page.waitForFunction(()=>window.fixture.sends===1);
 check('actual_bubble_send_has_a_server_idempotency_nonce',await page.evaluate(()=>/^[a-f0-9-]{36}$/i.test(window.fixture.nonces[0])));
 await page.waitForFunction(()=>document.body.textContent.includes('Fixture answer'));
 for(const width of [1440,390,320]){
  await page.setViewport({width,height:850});
  check('bubble_layout_'+width,await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  await page.screenshot({path:path.join(out,'stopped-'+width+'.png'),fullPage:true});
 }
 check('no_browser_errors',receipt.errors.length===0);
 check('no_unexpected_network',receipt.unexpected.length===0);
}catch(error){receipt.failure=error.message;receipt.diagnostic=await page?.evaluate(()=>({text:document.body.innerText,fixture:window.fixture,owned:window.probe?.owned()})).catch(()=>null);process.exitCode=1}
finally{receipt.passed=!receipt.failure&&receipt.checks.every(row=>row.passed);await writeFile(path.join(out,'result.json'),JSON.stringify(receipt,null,2),{flag:'wx'});console.log(path.join(out,'result.json'));await browser.close()}
