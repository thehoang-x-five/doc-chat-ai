"""Single-send, pinned-account availability probes; not a quality benchmark."""
import asyncio
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import logging
from pathlib import Path
import re
import sys
import time
from unittest.mock import patch
from uuid import UUID

sys.path.insert(0,'/app')
logging.disable(logging.CRITICAL)
ROOT=Path('/tmp/thedocai-cloudcode-smoke-20261203')
ROOT.mkdir(exist_ok=True)
CAP=17
MAX_TOKENS=2048
PROMPT='What is 1+1? Reply with only the digit 2.'


def safe_identifier(value):
    return value if isinstance(value,str) and re.fullmatch(r'[A-Za-z0-9_.-]{1,100}',value) else None


def inspect_body(payload):
    # Store visible text from this public arithmetic probe only. Never save thought blocks.
    wrapped=payload.get('response',payload) if isinstance(payload,dict) else {}
    parts=[p for c in wrapped.get('candidates',[]) if isinstance(c,dict)
        for p in c.get('content',{}).get('parts',[]) if isinstance(p,dict)]
    text=''.join(str(p.get('text','')) for p in parts if not p.get('thought')).strip()
    images=[p.get('inlineData',p.get('inline_data',{})) for p in parts if 'inlineData' in p or 'inline_data' in p]
    usage=wrapped.get('usageMetadata',{})
    return {'visible_text':text[:400], 'visible_text_sha256':hashlib.sha256(text.encode()).hexdigest(),
        'has_visible_text':bool(text),'exact_answer':text=='2',
        'returned_media_parts':len(images),
        'returned_mime_types':sorted({str(x.get('mimeType',x.get('mime_type','unknown'))) for x in images}),
        'finish_reasons':[safe_identifier(c.get('finishReason')) for c in wrapped.get('candidates',[]) if isinstance(c,dict)],
        'usage':{k:v for k,v in usage.items() if k in {'promptTokenCount','candidatesTokenCount','thoughtsTokenCount','totalTokenCount'} and isinstance(v,int)}}


async def main():
    import httpx
    from app.db.models import User
    from app.db.session import AsyncSessionLocal
    from app.services.infrastructure.ai_providers import cloudcode_provider_service as cc
    from app.services.infrastructure.ai_providers.user_scope import user_ai_provider_scope

    receipts=[]
    results=[]
    state={'model':None,'auth_stop':False,'wait_until':0.0,'account_limit_stop':False}
    requested=set()
    original=httpx.AsyncClient.send
    if (ROOT/'protocol.json').exists():
        raise RuntimeError('FROZEN_SMOKE_ALREADY_EXISTS_NO_REPLAY')

    async def guard(client,request,**kwargs):
        host=request.url.host
        method=request.url.path.rsplit(':',1)[-1]
        generation=method in {'generateContent','streamGenerateContent'}
        allowed_cloud={'daily-cloudcode-pa.googleapis.com','daily-cloudcode-pa.sandbox.googleapis.com','cloudcode-pa.googleapis.com'}
        if host not in allowed_cloud and not (host=='oauth2.googleapis.com' and request.url.path=='/token'):
            raise RuntimeError('HOST_NOT_AUTHORIZED')
        if host in allowed_cloud and method not in {'generateContent','fetchAvailableModels','loadCodeAssist'}:
            raise RuntimeError('METHOD_NOT_AUTHORIZED')
        if not generation:
            return await original(client,request,**kwargs)
        body=json.loads(request.content)
        model=body.get('model')
        if model!=state['model'] or model in requested or len(requested)>=CAP:
            raise RuntimeError('MODEL_MISMATCH_OR_DUPLICATE_SEND')
        if host!='daily-cloudcode-pa.googleapis.com':
            raise RuntimeError('GENERATION_ENDPOINT_NOT_PINNED')
        if state['auth_stop'] or state['account_limit_stop']:
            raise RuntimeError('ACCOUNT_CIRCUIT_OPEN')
        requested.add(model)
        row={'model':model,'endpoint':'Daily','sent_at_utc':datetime.now(timezone.utc).isoformat(),
             'request_sha256':hashlib.sha256(request.content).hexdigest()}
        receipts.append(row)
        try:
            response=await original(client,request,**kwargs)
            row['http_status']=response.status_code
            retry_after=response.headers.get('retry-after','')
            if re.fullmatch(r'\d+(?:\.\d+)?',retry_after):
                row['retry_after_seconds']=float(retry_after)
                state['wait_until']=max(state['wait_until'],time.monotonic()+float(retry_after))
            try:
                payload=response.json()
            except ValueError:
                payload={}
            if response.status_code>=400:
                error=payload.get('error',{}) if isinstance(payload,dict) else {}
                row['upstream_status']=safe_identifier(error.get('status'))
                details=error.get('details',[]) if isinstance(error.get('details',[]),list) else []
                row['reason_codes']=[reason for d in details if isinstance(d,dict) and (reason:=safe_identifier(d.get('reason')))]
                row['message_categories']=[label for label,phrase in [
                    ('model_capacity','no capacity'),('model_capacity','model_capacity_exhausted'),
                    ('overloaded','overloaded'),('model_not_found','model not found'),
                    ('individual_quota','individual quota'),('quota_exceeded','quota exceeded'),
                    ('location','location'),('unsupported_parameter','unsupported'),
                    ('invalid_argument','invalid argument')] if phrase in str(error.get('message','')).casefold()]
                if response.status_code in (401,403):
                    state['auth_stop']=True
                if 'individual_quota' in row['message_categories']:
                    state['account_limit_stop']=True
                for d in details:
                    if isinstance(d,dict) and str(d.get('@type','')).endswith('RetryInfo'):
                        delay=d.get('retryDelay')
                        if isinstance(delay,str) and re.fullmatch(r'\d+(?:\.\d+)?s',delay):
                            seconds=float(delay[:-1])
                            row['retry_info_seconds']=seconds
                            state['wait_until']=max(state['wait_until'],time.monotonic()+seconds)
            elif isinstance(payload,dict):
                row.update(inspect_body(payload))
            return response
        except BaseException as exc:
            row['transport_error_type']=type(exc).__name__
            raise

    def save():
        snapshot={'checked_at_utc':datetime.now(timezone.utc).isoformat(),'evaluation_type':'single_request_model_availability_smoke_not_quality_benchmark',
            'maximum_generation_sends':CAP,'physical_generation_sends':len(receipts),
            'same_authorized_account':True,'model_fallback':False,'account_rotation':False,
            'http_retry':False,'generation_endpoint':'Daily','output_token_limit_per_model':MAX_TOKENS,
            'timeout_seconds_per_model':60,'results':results,'http_receipts':receipts}
        temp=ROOT/'results.tmp'
        temp.write_text(json.dumps(snapshot,indent=2,ensure_ascii=False),encoding='utf-8')
        temp.replace(ROOT/'results.json')

    with patch.object(httpx.AsyncClient,'send',guard),patch.object(cc,'CLOUDCODE_FALLBACK_URLS',cc.CLOUDCODE_FALLBACK_URLS[:1]):
        manager=await cc.init_cloudcode_manager()
        try:
            async with AsyncSessionLocal() as db:
                user=await db.get(User,UUID('01ddb1f6-3c93-49d9-9fc2-c21b152561fb'))
                if not user:
                    raise RuntimeError('AUTHORIZED_USER_MISSING')
                async with user_ai_provider_scope(db,user):
                    accounts=[a for a in manager._accounts_for_request() if a.is_available]
                    if not accounts:
                        raise RuntimeError('NO_AUTHORIZED_AVAILABLE_ACCOUNT')
                    # Pin one account selected before generation. Never rotate after a failure.
                    account=max(accounts,key=lambda a:sum(q.effective_percentage for q in a.quotas.values())/max(1,len(a.quotas)))
                    token=await asyncio.wait_for(manager._ensure_fresh_token(account),timeout=30)
                    payload={'project':account.token.project_id} if account.token.project_id else {}
                    catalog=await asyncio.wait_for(manager._client._post_auxiliary(token,'fetchAvailableModels',payload),timeout=30)
                    models=catalog.get('models',{})
                    if not isinstance(models,dict):
                        raise RuntimeError('INVALID_LIVE_CATALOG')
                    enabled=sorted(name for name,info in models.items() if isinstance(info,dict) and info.get('disabled') is not True)
                    if len(enabled)>CAP:
                        raise RuntimeError('LIVE_MODEL_COUNT_EXCEEDS_AUTHORIZED_CAP')
                    (ROOT/'protocol.json').write_text(json.dumps({'created_at_utc':datetime.now(timezone.utc).isoformat(),
                        'fresh_catalog_model_ids':sorted(models),'enabled_model_ids':enabled,
                        'generation_cap':CAP,'prompt':PROMPT,'max_output_tokens':MAX_TOKENS,
                        'account_identifier_not_exported':True,'strictly_no_retries':True,
                        'client_source_sha256':hashlib.sha256(Path(cc.__file__).read_bytes()).hexdigest()},indent=2),encoding='utf-8')
                    for name,info in sorted(models.items()):
                        if isinstance(info,dict) and info.get('disabled') is True:
                            results.append({'model':name,'status':'skipped_upstream_disabled','generation_sends':0})
                    save()
                    for name in enabled:
                        row={'model':name,'generation_sends':0,'status':'not_attempted'}
                        results.append(row)
                        if state['auth_stop'] or state['account_limit_stop']:
                            row['status']='not_attempted_account_circuit'
                            save()
                            continue
                        wait=state['wait_until']-time.monotonic()
                        if wait>60:
                            state['account_limit_stop']=True
                            row['status']='not_attempted_retry_after_exceeds_probe_wait'
                            save()
                            continue
                        if wait>0:
                            await asyncio.sleep(wait)
                        state['model']=name
                        started=time.monotonic()
                        try:
                            response=await asyncio.wait_for(manager._client.generate_content(
                                access_token=token,model=name,messages=[{'role':'user','content':PROMPT}],
                                system_prompt=None,max_tokens=MAX_TOKENS,temperature=0,project_id=account.token.project_id),timeout=60)
                            receipt=next((r for r in receipts if r['model']==name),{})
                            row.update({k:v for k,v in receipt.items() if k not in {'request_sha256','sent_at_utc'}})
                            if receipt.get('http_status')==200:
                                if cc.CloudCodeProviderManager._model_unavailable_response(response.content):
                                    row['status']='upstream_retirement_notice'
                                elif receipt.get('exact_answer'):
                                    row['status']='answered_exactly'
                                elif receipt.get('has_visible_text'):
                                    row['status']='responded_other_text'
                                elif receipt.get('returned_media_parts',0)>0:
                                    row['status']='returned_media_not_text'
                                else:
                                    row['status']='empty_visible_response'
                            else:
                                row['status']='http_error' if receipt.get('http_status') else 'client_or_transport_error'
                        except Exception as exc:
                            row.update(status='timeout' if isinstance(exc,asyncio.TimeoutError) else 'client_or_transport_error',error_type=type(exc).__name__)
                        row['generation_sends']=int(name in requested)
                        row['wall_seconds']=round(time.monotonic()-started,3)
                        save()
                        print('MODEL_SMOKE '+json.dumps({k:row[k] for k in ('model','status','generation_sends','wall_seconds')},ensure_ascii=True),flush=True)
                        await asyncio.sleep(2)
                    save()
                    print('SMOKE_FINAL '+json.dumps({'physical_sends':len(receipts),'statuses':dict(Counter(r['status'] for r in results))}),flush=True)
        finally:
            await manager.close()


asyncio.run(main())
