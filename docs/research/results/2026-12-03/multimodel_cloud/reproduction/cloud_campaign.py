"""Pinned Gemini cloud cohort with one HTTP send per logical generation."""
import argparse
import asyncio
from contextlib import ExitStack
from datetime import datetime, timezone
import hashlib
import json
import os
import re
from pathlib import Path
import sys
import time
from unittest.mock import patch
from urllib.parse import urlparse
from uuid import UUID, uuid4

import mixed_campaign as campaign
import local_runtime as runtime
from vision_authorized import safe_error

MODEL = os.environ.get("THEDOCAI_EVAL_MODEL", "gemini-3.8-flash-tiered")
if MODEL not in {"gemini-3.8-flash-tiered", "gemini-3.1-flash-lite"}:
    raise RuntimeError("UNAUTHORIZED_MODEL")
CAP = 800
COHORT = "gemini_20261202_v1" if MODEL == "gemini-3.8-flash-tiered" else "gemini_20261202_flashlite_v1"
REVISION = os.environ.get('THEDOCAI_EVAL_REVISION', 'v1')
if REVISION not in {'v1', 'anchor_v2', 'anchor_v3'}:
    raise RuntimeError('UNAUTHORIZED_COHORT_REVISION')
if REVISION != 'v1':
    COHORT = COHORT.replace('_v1', '_'+REVISION)
PLAN_NAME = 'locked_mmqa_anchor_plan.json' if REVISION == 'anchor_v2' else 'locked_mmqa_plan.json'
if REVISION == 'anchor_v3':
    PLAN_NAME = 'locked_mmqa_anchor_v3_plan.json'
ENDPOINT = 'https://cloudcode-pa.googleapis.com/v1internal' if REVISION != 'v1' else None
ROOT = campaign.HERE / "results" / COHORT
ROOT.mkdir(exist_ok=True)
campaign.OUT = ROOT
LOCK = asyncio.Lock()
CIRCUIT = None


def mmqa_inputs():
    import public_qa_final as qa
    plan = json.loads((campaign.HERE / PLAN_NAME).read_text())
    return qa, plan, qa.hydrate(plan, campaign.DATA / 'multimodalqa')


def total_sends():
    return sum(len(path.read_text().splitlines()) for path in ROOT.parent.glob('gemini_20261202*/physical_sends.jsonl'))


def check_cap(used, cap=CAP):
    if used >= cap:
        raise RuntimeError("CAMPAIGN_SEND_CAP")


def stop(reason):
    global CIRCUIT
    CIRCUIT = reason
    campaign.write("stop_reason.json", {"reason": reason, "at_utc": datetime.now(timezone.utc).isoformat(),
        "model": MODEL, "physical_sends": len(campaign.existing("physical_sends.jsonl")), "total_campaign_sends":total_sends(),
        "retry_performed": False})


def lock_protocol():
    names = ("cloud_campaign.py", "product_local.py", "product_template.py", "product_protocol.json",
             "product_tasks.json", PLAN_NAME, "locked_critic_selection.json", "policy_cases.json")
    value = {"schema": "gemini-rerun:v1", "model": MODEL, "maximum_physical_sends": CAP,
        "authorization_date": "2026-12-02", "seed": 20261201, "retry": False, "model_fallback": False,
        "endpoint_fallback": False, "qa_pairs": 280, "critic_cases": 150, "policy_cases": 32,
        "revision": REVISION, "endpoint": ENDPOINT or 'configured-first-endpoint',
        "pacing_seconds_after_service_error":20,
        "product_cases": 8, "product_budget": "64k input/10k output/8 tool/240s shared root",
        "scope": "Known development cases; cloud and local cohorts kept separate",
        "workflow_validation_cases":28,
        "workflow_selection":"first two frozen question IDs in each modality; paired dev subset, not all 140 questions",
        "source_hashes": {str(p.relative_to('/app')): hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in sorted(Path('/app/app').rglob('*.py'))},
        "runner_and_input_hashes": {n: hashlib.sha256((campaign.HERE/n).read_bytes()).hexdigest() for n in names}}
    path = ROOT/'locked_protocol.json'
    if path.exists() and json.loads(path.read_text()) != value:
        raise RuntimeError("COHORT_CHANGED_CREATE_NEW_COHORT")
    if not path.exists():
        campaign.write("locked_protocol.json", value)


async def complete(messages, max_tokens=1536, timeout_seconds=180, **kwargs):
    from app.services.infrastructure.ai_providers import cloudcode_provider_service as cc
    from app.services.infrastructure.ai_providers.manager import record_generation_usage, current_model_used
    from app.services.core.tokenizer_cache import load_encoding
    from app.db.models import User
    from app.db.session import AsyncSessionLocal
    from app.services.infrastructure.ai_providers.user_scope import user_ai_provider_scope
    async with LOCK:
        if CIRCUIT:
            raise RuntimeError(CIRCUIT)
        check_cap(total_sends())
        manager = cc.get_cloudcode_manager()
        request_id = str(uuid4())
        started = time.monotonic()
        campaign.append("calls_started.jsonl", {"key": campaign.CURRENT["key"], "request_id": request_id,
            "provider": "cloudcode", "model": MODEL, "max_tokens": max_tokens,
            "request_sha256": campaign.digest(messages)})
        try:
            async with AsyncSessionLocal() as db:
                user = await db.get(User, UUID(campaign.OWNER))
                async with user_ai_provider_scope(db, user):
                    result = await asyncio.wait_for(manager.generate(messages=messages, model=MODEL,
                        max_tokens=max_tokens, temperature=0, max_retries=1, auto_fallback=False),
                        timeout=min(180, timeout_seconds or 180))
            if not result.success:
                code = safe_error(result.error)
                if code in {"CLOUDCODE_429", "CLOUDCODE_401", "CLOUDCODE_403"}:
                    stop(code)
                raise RuntimeError(code)
            if result.model != MODEL:
                stop("MODEL_MISMATCH")
                raise RuntimeError("MODEL_MISMATCH")
            encoding = load_encoding("cl100k_base")
            estimated, _ = runtime.prompt_estimate(messages, encoding)
            usage = {"input_tokens": result.prompt_tokens if result.prompt_tokens is not None else estimated,
                "output_tokens": result.completion_tokens if result.completion_tokens is not None else len(encoding.encode(result.content or ''))}
            campaign.append("calls.jsonl", {"key": campaign.CURRENT["key"], "request_id": request_id,
                "provider": "cloudcode", "model": MODEL, "usage": usage,
                "usage_source": "provider" if result.prompt_tokens is not None and result.completion_tokens is not None else "estimate",
                "wall_seconds": time.monotonic()-started})
            record_generation_usage(**usage)
            current_model_used.set(MODEL)
            return result.content or "", "cloudcode", MODEL
        except BaseException as exc:
            campaign.append("calls.jsonl", {"key": campaign.CURRENT["key"], "request_id": request_id,
                "provider": "cloudcode", "model": MODEL, "error": type(exc).__name__ if not isinstance(exc, RuntimeError) else str(exc),
                "usage": None, "wall_seconds": time.monotonic()-started})
            raise


async def qa_suite(pilot=False):
    qa, plan, bundles = mmqa_inputs()
    selected = [c for c in plan['cases'] if c['modality']=='text'][:1] if pilot else plan['cases']
    tried = {r['key'] for r in campaign.existing('attempts.jsonl') if r['phase']=='qa'}
    for case in selected:
        for config in ('B0', 'M02'):
            if CIRCUIT:
                return
            key = 'gemini-qa:'+case['case_id']+':'+config
            if key in tried:
                continue
            campaign.CURRENT['key'] = key
            campaign.append('attempts.jsonl', {'phase':'qa','key':key})
            bundle = bundles[case['case_id']]
            sources = [] if config=='B0' else bundle['evidence']
            row = {'key':key,'case_id':case['case_id'],'configuration':config,'modality':case['modality'],
                   'model':MODEL,'gold_answers':bundle['gold_answers'],'answers':[]}
            started=time.monotonic()
            try:
                if sources and bundle['errors']:
                    raise RuntimeError('NATIVE_EVIDENCE_INCOMPLETE')
                raw, _, _ = await complete(qa.messages_for(case,sources),max_tokens=768)
                row['raw_answer']=raw
                answers,citations=qa.parse_answer(raw,len(sources))
                row.update(answers=answers,citations=citations,status='answered' if answers else 'abstained')
            except Exception as exc:
                row.update(status='error',error_type=type(exc).__name__,error_code=qa.safe_error(exc))
            row['wall_seconds']=time.monotonic()-started
            campaign.append('qa.jsonl',row)
            campaign.progress('gemini_qa',completed=len(campaign.existing('qa.jsonl')),planned=280,latest_status=row['status'])


async def policy_suite():
    from evaluation.learning_decision_benchmark import llm_action
    from app.services.infrastructure.ai_providers.manager import AIProviderManager
    tried={r['key'] for r in campaign.existing('attempts.jsonl') if r['phase']=='policy'}
    async def completion(manager,messages,**kwargs):
        return await complete(messages,**kwargs)
    with patch.object(AIProviderManager,'generate_completion',completion):
        for case in json.loads((campaign.HERE/'policy_cases.json').read_text()):
            if CIRCUIT:
                return
            key='gemini-policy:'+case['id']
            if key in tried:
                continue
            campaign.CURRENT['key']=key
            campaign.append('attempts.jsonl',{'phase':'policy','key':key})
            row={'key':key,'case_id':case['id'],'model':MODEL}
            try:
                action,_=await llm_action(case,MODEL,campaign.OWNER)
                checks={'action':action['action_type']==case['expected_action'],
                    'topic':action.get('concept_key')==case['expected_concept'],
                    'time':action['estimated_minutes']<=case['maximum_minutes'],
                    'approval':not case['approval_required'] or action['approval_required']}
                row.update(status='valid',action=action,checks=checks,passed=all(checks.values()))
            except Exception as exc:
                row.update(status='error',error_type=type(exc).__name__,passed=False)
            campaign.append('policy.jsonl',row)
            campaign.progress('gemini_policy',completed=len(campaign.existing('policy.jsonl')),planned=32,latest_status=row['status'])


async def critic_suite():
    from app.services.agentic.budget import BudgetTracker
    from app.services.agentic.contracts import Evidence, ExecutionContext, RunBudget
    from app.services.agents.critic_agent import CriticVerificationAgent
    from app.services.infrastructure.ai_providers.manager import AIProviderManager
    selection=json.loads((campaign.HERE/'locked_critic_selection.json').read_text())['selection']
    def read(path):
        return [json.loads(line) for line in path.read_text().splitlines()]
    sources={r['source_id']:r for r in read(campaign.DATA/'ragtruth/dataset/source_info.jsonl')}
    responses={r['id']:r for r in read(campaign.DATA/'ragtruth/dataset/response.jsonl')}
    tried={r['key'] for r in campaign.existing('attempts.jsonl') if r['phase']=='critic'}
    async def completion(manager,messages,**kwargs):
        return await complete(messages,**kwargs)
    with patch.object(AIProviderManager,'generate_completion',completion):
        for item in selection:
            if CIRCUIT:
                return
            key='critic:'+str(item['response_id'])
            if key in tried:
                continue
            campaign.CURRENT['key']=key
            campaign.append('attempts.jsonl',{'phase':'critic','key':key})
            response=responses[item['response_id']]
            record={'key':key,**item,'model':MODEL,'expected_hallucination':any(not x.get('implicit_true') for x in response.get('labels',[]))}
            try:
                data=sources[item['source_id']]['source_info']
                text=data if isinstance(data,str) else json.dumps(data,ensure_ascii=False)
                if len(text)>16000:
                    raise RuntimeError('SOURCE_TOO_LONG')
                evidence=Evidence(excerpt=text,title='RAGTruth public source',content_hash=campaign.digest(text),
                    access_scope='public-benchmark',tool_name='ragtruth_adapter',tool_version='v1')
                critic=CriticVerificationAgent(BudgetTracker(RunBudget(timeout_seconds=180,max_input_tokens=30000,max_output_tokens=3200,max_cost_usd=2)))
                result,provider,actual=await critic.verify(question=(data.get('question') if isinstance(data,dict) else None) or 'Verify the response against the source.',
                    draft=response['response'],evidence=[evidence],context=ExecutionContext(user_id=UUID(campaign.OWNER),workspace_id=UUID(int=0),model_requested=MODEL))
                if provider!='cloudcode' or actual!=MODEL or any(c.claim_id in {'critic-runtime','critic-budget'} for c in result.claims):
                    raise RuntimeError('CRITIC_NOT_AVAILABLE_OR_BUDGET')
                factual=[c for c in result.claims if c.claim_type.value=='factual']
                if not factual:
                    raise RuntimeError('CRITIC_NO_FACTUAL_CLAIMS')
                record.update(status='valid',predicted_hallucination=any(c.status.value!='supported' for c in factual),verification=result.model_dump(mode='json'))
            except Exception as exc:
                record.update(status='error',error_type=type(exc).__name__,error_code=str(exc)[:120],predicted_hallucination=None)
            campaign.append('critic.jsonl',record)
            campaign.progress('gemini_critic',completed=len(campaign.existing('critic.jsonl')),planned=150,latest_status=record['status'])


def workflow_cases(plan):
    groups={}
    for case in plan['cases']:
        group=groups.setdefault(case['modality'],[])
        if len(group)<2:
            group.append(case)
    return [case for group in groups.values() for case in group]


async def workflow_suite():
    from types import SimpleNamespace
    import public_qa_product as product
    qa,plan,bundles=mmqa_inputs()
    plan={**plan,'model':MODEL}
    tried={r['key'] for r in campaign.existing('attempts.jsonl') if r['phase']=='workflow'}
    for case in workflow_cases(plan):
        for variant in ('P0','P1'):
            if CIRCUIT:
                return
            key='gemini-workflow:'+case['case_id']+':'+variant
            if key in tried:
                continue
            campaign.CURRENT['key']=key
            campaign.append('attempts.jsonl',{'phase':'workflow','key':key})
            bundle=bundles[case['case_id']]
            row={'key':key,'case_id':case['case_id'],'modality':case['modality'],'configuration':variant,
                 'model':MODEL,'gold_answers':bundle['gold_answers'],'answers':[]}
            try:
                raw,metadata=await product.run_workflow(case,bundle['evidence'],variant,SimpleNamespace(generate_completion=complete),plan)
                row.update(raw_answer=raw,workflow=metadata)
                answers,citations=([],[]) if metadata['status']=='refused' else qa.parse_answer(raw,len(bundle['evidence']))
                row.update(answers=answers,citations=citations,status='answered' if answers else 'abstained')
            except Exception as exc:
                row.update(status='error',error_type=type(exc).__name__,error_code=qa.safe_error(exc))
            campaign.append('workflow.jsonl',row)
            campaign.progress('gemini_workflow',completed=len(campaign.existing('workflow.jsonl')),planned=28,latest_status=row['status'])


def remaining_work():
    attempted={r['key'] for r in campaign.existing('attempts.jsonl')}
    plan=json.loads((campaign.HERE/PLAN_NAME).read_text())
    expected=['gemini-qa:'+c['case_id']+':'+config for c in plan['cases'] for config in ('B0','M02')]
    expected+=['gemini-policy:'+c['id'] for c in json.loads((campaign.HERE/'policy_cases.json').read_text())]
    expected+=['gemini-workflow:'+c['case_id']+':'+variant for c in workflow_cases(plan) for variant in ('P0','P1')]
    expected+=['critic:'+str(c['response_id']) for c in json.loads((campaign.HERE/'locked_critic_selection.json').read_text())['selection']]
    campaign.write('remaining_work.json',{'model':MODEL,'never_attempted':[key for key in expected if key not in attempted],
        'critic_attempted':len(campaign.existing('critic.jsonl')),'critic_planned':150,
        'product_state':'product/state.json','stop_reason':CIRCUIT,'retry_allowed':False})


async def main():
    import fcntl
    import httpx
    from app.services.infrastructure.ai_providers import cloudcode_provider_service as cc
    from app.db.models import User
    from app.db.session import AsyncSessionLocal
    from app.services.infrastructure.ai_providers.user_scope import user_ai_provider_scope
    args=argparse.ArgumentParser()
    args.add_argument('phase',choices=['pilot','full'])
    phase=args.parse_args().phase
    with (ROOT/'runner.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        lock_protocol()
        await cc.init_cloudcode_manager()
        manager=cc.get_cloudcode_manager()
        async with AsyncSessionLocal() as db:
            user=await db.get(User,UUID(campaign.OWNER))
            async with user_ai_provider_scope(db,user):
                visible=manager._accounts_for_request()
                refresh_errors=0
                preferred=[a for a in visible if a.is_available and a.has_quota_for_model(MODEL)]
                for account in preferred[:2] or visible:
                    if not account.is_forbidden:
                        try:
                            await asyncio.wait_for(manager.refresh_account_quota(account.id),timeout=30)
                        except Exception:
                            refresh_errors+=1
                eligible=[a for a in visible if a.is_available and a.has_quota_for_model(MODEL)]
                campaign.write('account_preflight.json',{'visible_accounts':len(visible),'eligible_by_metadata':len(eligible),
                    'model':MODEL,'quota_refresh_errors':refresh_errors,'actual_generation_success_guaranteed':False})
        if not eligible:
            stop('NO_ELIGIBLE_ACCOUNT_BY_METADATA')
            remaining_work()
            return
        original_send=httpx.AsyncClient.send
        fingerprints=set()
        consecutive_service_errors=0
        last_service_error=0.0
        async def guarded(client,request,**kwargs):
            nonlocal consecutive_service_errors, last_service_error
            generation='generatecontent' in request.url.path.lower()
            if generation:
                if CIRCUIT:
                    raise RuntimeError(CIRCUIT)
                if last_service_error:
                    await asyncio.sleep(max(0,20-(time.monotonic()-last_service_error)))
                check_cap(total_sends())
                fingerprint=campaign.digest({'key':campaign.CURRENT['key'],'body':json.loads(request.content).get('request',{})})
                if fingerprint in fingerprints:
                    raise RuntimeError('IDENTICAL_HTTP_RETRY_FORBIDDEN')
                fingerprints.add(fingerprint)
                campaign.append('physical_sends.jsonl',{'key':campaign.CURRENT['key'],'model':MODEL,
                    'request_sha256':fingerprint,'at_utc':datetime.now(timezone.utc).isoformat()})
            response=await original_send(client,request,**kwargs)
            if generation:
                outcome={'key':campaign.CURRENT['key'],'status':response.status_code}
                if response.status_code >= 400:
                    try:
                        error=response.json().get('error',{})
                        outcome['upstream_status']=error.get('status') if re.fullmatch(r'[A-Z_]{1,80}',str(error.get('status',''))) else None
                        outcome['reason_codes']=[d['reason'] for d in error.get('details',[]) if isinstance(d,dict) and re.fullmatch(r'[A-Z0-9_]{1,80}',str(d.get('reason','')))]
                    except (ValueError,AttributeError):
                        pass
                campaign.append('http_outcomes.jsonl',outcome)
                if response.status_code in (429,401,403):
                    stop('HTTP_'+str(response.status_code))
                consecutive_service_errors=consecutive_service_errors+1 if response.status_code>=500 else 0
                last_service_error=time.monotonic() if response.status_code>=500 else 0.0
                if consecutive_service_errors>=3:
                    stop('THREE_CONSECUTIVE_SERVICE_ERRORS_NOT_QUOTA')
            return response
        endpoints=[ENDPOINT] if ENDPOINT else cc.CLOUDCODE_FALLBACK_URLS[:1]
        try:
            with ExitStack() as stack:
                stack.enter_context(patch.object(httpx.AsyncClient,'send',guarded))
                stack.enter_context(patch.object(cc,'CLOUDCODE_FALLBACK_URLS',endpoints))
                runtime.complete=complete
                campaign.local=complete
                campaign.MODEL['local']=MODEL
                campaign.progress('gemini_'+phase,status='running',model=MODEL,cap=CAP)
                if REVISION == 'v1':
                    await policy_suite()
                if not CIRCUIT:
                    await qa_suite(pilot=phase=='pilot')
                if phase=='full' and not CIRCUIT:
                    import product_local
                    hosts={urlparse(url).hostname for url in endpoints}|{'oauth2.googleapis.com','accounts.google.com'}
                    await product_local.run(model=MODEL,cohort_id='product-'+COHORT,
                        allowed_provider_hosts=hosts,provider_boundary='authorized pinned CloudCode Gemini')
                if phase=='full' and not CIRCUIT:
                    await critic_suite()
                if phase=='full' and not CIRCUIT:
                    await workflow_suite()
                if phase=='full' and not CIRCUIT and REVISION != 'v1':
                    await policy_suite()
        except BaseException as exc:
            stop(CIRCUIT or type(exc).__name__+':'+str(exc)[:100])
        finally:
            remaining_work()
            await manager.close()
            campaign.progress('gemini_'+phase,status='stopped' if CIRCUIT else 'finished_inspect_quality',
                reason=CIRCUIT,physical_sends=len(campaign.existing('physical_sends.jsonl')))


if __name__=='__main__':
    asyncio.run(main())
