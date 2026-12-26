"""Feature-gated public count route. No runtime training or automatic writes."""
import json
import os
import re
import sqlite3
from datetime import datetime,timezone
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit
from . import research as engine
from .classifier import norm
from .knowledge import PublicKnowledge
from .provider import make_provider,discovery_urls
from .followup import classify_followup
from .local_arithmetic import answer_arithmetic
from .geometry import answer_geometry
from .facts import answer_fact
from .category_language import answer_category
from .causal_language import answer_causal
from .verify_language import answer_verify
from .context_arithmetic import answer_context_arithmetic
from .lesson30 import answer_reasoning
from .dialogue import transition,apply_transition,public_antecedent,source_requested,public_presentation,LABELS
from .public_explanation import present
from .research_topics import TOPICS as NEW_TOPICS
from . import comparison, composition, qualitative, open_research
from .evidence_report import annotate as explain_evidence

ROOT=Path(__file__).resolve().parent
PROPERTIES={'moon':'uydu','planet':'gezegen','leg':'bacak','side':'kenar','bone':'kemik','tooth':'diş','arm':'kol'}
@lru_cache(maxsize=1)
def models():
    return engine.train_planner(),engine.train()
@lru_cache(maxsize=1)
def seed_rows():
    data=json.loads((ROOT/'reviewed_seed.json').read_text(encoding='utf-8'))
    return {(r['entity'],r['property']):r['sources'] for r in data['cases']}

def current_day():
    # Retrieval dates are UTC calendar dates; caller may inject a test date.
    return datetime.now(timezone.utc).date().isoformat()

def _cached(question,p,as_of,pm,em,db_path):
    # Only the operator chooses this path. Reads use SQLite read-only mode;
    # a chat cannot create, edit, or delete a public knowledge record.
    path=Path(db_path)
    if path.is_file():
        db=PublicKnowledge(path,pm,em,read_only=True)
        try:r=db.recall(question,as_of=as_of)
        finally:db.close()
        if r['status']!='unknown':return r,'ledger'
    rows=seed_rows().get((p['entity'],p['property']),[])
    r=engine.reconcile(p,rows,em,as_of=as_of)
    return r,'seed'

def _answer(p,z,source_kind,used_live):
    val=z['value'];entity=LABELS[p['entity']];prop=PROPERTIES[p['property']]
    line=f"{entity}: {val} {prop}."
    if source_kind=='seed':
        line+=" Bu bilgi önceden incelenmiş kaynak kayıtlarından, kaynak kapsamı ve güncellik kontrolüyle getirildi."
    elif source_kind=='ledger':
        line+=" Bu bilgi onaylanmış bilgi hafızasındaki kayıtlı kanıtlar yeniden değerlendirilerek getirildi."
    else:
        line+=" İki farklı yayıncıdan alınan, aynı kapsamı destekleyen metinler karşılaştırıldı."
    sources=[];seen=set()
    for r in z.get('records',[]):
        if r.get('reasons') or r.get('value')!=val or r.get('url') in seen:continue
        if not engine.trusted_group(r.get('url')):continue
        seen.add(r['url']);sources.append({'id':len(sources)+1,'title':r['publisher'],'url':r['url'],'domain':urlsplit(r['url']).hostname,'source_type':'live_publisher_policy' if used_live else 'reviewed_capture','independently_verified':False,'retrieved_at':r.get('retrieved_at')})
    if len({x['title'] for x in sources})<2:return _uncertain('insufficient',used_live)
    line+='\nKaynaklar: '+', '.join(dict.fromkeys(x['title'] for x in sources))+'.'
    dates=sorted({x['retrieved_at'] for x in sources if x.get('retrieved_at')})
    if dates:line+='\nKaynak kayıtlarının alınma tarihi: '+(dates[0] if len(dates)==1 else dates[0]+' – '+dates[-1])+'.'
    return {'ok':True,'answer':line,'eagle_direct':True,'web_search':used_live,'teacher_mode':'serve','research_status':'teacher_publisher_corroboration' if used_live else 'teacher_cached_corroboration','research_sources':sources,'verification_status':'two_publisher_count_agreement','event_verified':False,'teacher_source_kind':source_kind,'teacher_count':{'entity':p['entity'],'property':p['property'],'value':val},'place_gallery':False,'media_images':{'images':[]}}
def _uncertain(reason,used_live=False):
    texts={
        'review_required':'Önceden öğrenilen bu bilgi yeniden inceleme gerektiriyor. Kesin bir sayı vermiyorum.',
        'pending_conflict':'Önceki bilgiyle uyuşmayan yeni bir kaynak kaydı inceleme bekliyor. İnceleme tamamlanana kadar eski kesin cevabı tekrar vermiyorum.',
        'review_unavailable':'İnceleme kayıtlarını güvenle kontrol edemedim. Önceki kesin cevabı şimdilik tekrar vermiyorum.',
        'conflicting_sources':'Uygun kaynaklar birbiriyle çelişiyor. Çelişki çözülmeden kesin bir sayı vermiyorum.',
        'not_fresh':'Yeni araştırmada bugünkü iki ayrı yayıncı kaydını doğrulayamadım. Eski kayıtları yeni araştırma sonucu olarak kullanmıyorum.',
        'refresh_disabled':'Yeni araştırma istedin; ancak canlı kaynak doğrulaması şu anda etkin değil. Önbellekteki bilgiyi yeni araştırma sonucu olarak sunmuyorum.',
        'stale':'Daha önce incelenmiş kaynak kayıtları güncel değil. Yeni doğrulama olmadan kesin bir sayı vermiyorum.',
        'duplicate_evidence':'Bulunan metinler yeterince farklı yayıncı kaydı sağlamıyor; tekrarlanan metinleri ayrı kanıt olarak saymıyorum.',
        'provider_error':'Kaynak sağlayıcısı araştırmayı tamamlayamadı. Kesin bir sayı vermiyorum.'
    }
    text=texts.get(reason,'Bu soruyu iki farklı, uygun yayıncıdan doğrulayamadım. Kesin bir sayı vermiyorum.')
    return {'ok':False,'answer':text,'error':text,'eagle_direct':True,'web_search':used_live,'teacher_mode':'serve','research_status':'teacher_uncertain','research_sources':[],'verification_status':'unverified','event_verified':False,'place_gallery':False,'media_images':{'images':[]},'teacher_failure_reason':reason}

def _failure_reason(z,used_live=False):
    if z.get('conflict'):return 'conflicting_sources'
    reasons={reason for row in z.get('records',[]) for reason in row.get('reasons',[])}
    if 'not_fresh_capture' in reasons:return 'not_fresh'
    if not used_live and ('stale_retrieval' in reasons or z.get('status')=='stale'):return 'stale'
    if 'duplicate_excerpt' in reasons:return 'duplicate_evidence'
    if z.get('provider_errors') and not z.get('groups'):return 'provider_error'
    return z.get('status','insufficient')


def _with_attempt_report(answer,z,used_live,alternative=False,excluded=()):
    if not used_live:return answer
    raw=z.get('provider_report')
    if isinstance(raw,dict):
        keys=('pages_attempted','unavailable_pages','pages_without_exact_evidence',
              'pages_with_exact_evidence','search_calls','page_budget')
        report={k:raw[k] for k in keys if type(raw.get(k)) is int and raw[k]>=0}
        groups=raw.get('publisher_groups_attempted',[])
        report['publisher_groups_attempted']=sorted({g for g in groups if g in engine.HOSTS.values()})
        report['groups_with_exact_evidence']=sorted({g for g in raw.get('groups_with_exact_evidence',[]) if g in engine.HOSTS.values()})
        report['budget_exhausted']=raw.get('budget_exhausted') is True
        answer['teacher_research_attempts']=report
        if not answer.get('ok') and report.get('pages_attempted',0)>0:
            answer['answer']+=f" Bu turda {len(report['publisher_groups_attempted'])} yayıncıdan {report['pages_attempted']} sayfa denendi; {report.get('unavailable_pages',0)} sayfaya erişilemedi, {report.get('pages_without_exact_evidence',0)} sayfada kapsamı uygun kesin ifade bulunamadı."
    if alternative:
        answer['teacher_alternative_excluded_publishers']=sorted(excluded)
        if excluded:
            answer['answer']+=' Önceden doğrulanmış kayıtlardaki yayıncılar bu turda kullanılmadı.'
        else:
            answer['answer']+=' Önceki yayıncıları onaylı kayıtlardan belirleyemedim; bu turda yeni bir araştırma yaptım, ancak önceki yayıncıların tekrar kullanılmadığını garanti edemiyorum.'
    if not answer.get('ok'):answer['error']=answer['answer']
    return answer


def _clarify_context():
    return dict(ok=False,answer='Hangi konuyu veya özelliği kastettiğini açıkça yazar mısın? Tahmin etmek istemiyorum.',eagle_direct=True,web_search=False,teacher_mode='serve',teacher_context=True,teacher_followup_kind='ambiguous')

def _first_planet(message,history):
    phrase=norm(message).strip().rstrip('?.!').strip()
    if phrase not in {'ilk sordugum gezegen hangisiydi','ilk hangi gezegeni sordum'}:return None
    # APK sends only the last 20 messages. Never claim to recall all history.
    if not isinstance(history,list):history=[]
    for row in history[-20:]:
        if not isinstance(row,dict) or row.get('role')!='user':continue
        q=row.get('text',row.get('content'))
        if not isinstance(q,str) or len(q)>240:continue
        slot=engine.slots(q)
        if slot and slot[0] in ('mars','venus','mercury','earth'):
            return dict(ok=True,answer=f'Bana ulaşan sohbet geçmişindeki tanıdığım gezegen sorularının ilki {LABELS[slot[0]]} hakkındaydı.',eagle_direct=True,web_search=False,teacher_mode='serve',teacher_context=True,place_gallery=False,media_images={'images':[]})
    return dict(ok=False,answer='Bana ulaşan sohbet geçmişinde hangi gezegeni ilk sorduğunu belirleyemedim.',eagle_direct=True,web_search=False,teacher_mode='serve',teacher_context=True)

def maybe_answer(message,*,history=None,mode=None,web_enabled=None,as_of=None,db_path=None,provider_factory=None,allow_review=True):
    mode=os.getenv('EAGLE_TEACHER_MODE','off') if mode is None else mode
    if mode not in ('shadow','serve'):return None
    if not isinstance(message,str) or len(message)>240:return None
    # Preserve arithmetic specialist routing.
    if re.fullmatch(r"[0-9\s.,()+*/%−×÷-]+", message.strip()) and re.search(r"[0-9]", message):
        return None

    # Clarify ambiguous public numeric requests.
    if mode == 'serve':
        from .current_research import resolve_request, clarify_request
        numeric_day = current_day() if as_of is None else as_of
        numeric_plan = resolve_request(message, as_of=numeric_day)

        if numeric_plan is None:
            from .research_context import resolve_numeric_followup
            numeric_plan = resolve_numeric_followup(
                message, history, as_of=numeric_day
            )


        if numeric_plan is not None:
            clarification = clarify_request(numeric_plan)
            if clarification:
                return dict(
                    ok=True,
                    answer=clarification,
                    eagle_direct=True,
                    web_search=False,
                    teacher_mode='serve',
                    research_status='clarification_required',
                    research_sources=[],
                    verification_status='not_applicable',
                    event_verified=False,
                    place_gallery=False,
                    media_images={'images': []}
                )

        if numeric_plan is not None:
            from .current_research import answer_request
            enabled = (
                os.getenv("EAGLE_TEACHER_WEB", "0") == "1"
                if web_enabled is None
                else web_enabled is True
            )
            return answer_request(
                numeric_plan, web_enabled=enabled
            )

    mechanism=qualitative.resolve(message,history)
    if mechanism is not None:
        if mode!='serve':return None
        day=current_day() if as_of is None else as_of
        enabled=os.getenv('EAGLE_TEACHER_WEB','0')=='1' if web_enabled is None else web_enabled is True
        return qualitative.answer(mechanism,as_of=day,web_enabled=enabled)
    composed=composition.resolve(message,history)
    if composed is not None:
        if mode!='serve':return None
        day=current_day() if as_of is None else as_of
        enabled=os.getenv('EAGLE_TEACHER_WEB','0')=='1' if web_enabled is None else web_enabled is True
        return composition.answer(composed,lambda q,live:maybe_answer(
            q,mode='serve',web_enabled=live,as_of=day,db_path=db_path,
            provider_factory=provider_factory,allow_review=False),as_of=day,web_enabled=enabled)
    request=comparison.parse(message) or comparison.source_followup(message,history)
    if request is not None:
        if mode!='serve':return None
        pair,public_context=comparison.resolve(message,history,request)
        if public_context:
            day=current_day() if as_of is None else as_of
            return comparison.answer(request,pair,lambda q:maybe_answer(
                q,mode='serve',web_enabled=False,as_of=day,db_path=db_path))
    local=answer_arithmetic(message) or answer_context_arithmetic(message,history) or answer_reasoning(message,history) or answer_category(message) or answer_causal(message) or answer_verify(message)
    if local is None and not engine.slots(message):
        local=answer_geometry(message) or answer_fact(message)
    if local is not None:
        if mode!='serve':return None
        return dict(ok=True,answer=local['answer'],eagle_direct=True,web_search=False,teacher_mode='serve',research_status='local_answer',research_sources=[],verification_status=local.get('evidence_status','local_knowledge'),event_verified=False,place_gallery=False,media_images={'images':[]}, **({k:local[k] for k in ('reasoning_version','reasoning_status','conversation_presentation_version','presentation_version','presentation_style','calculation_version','calculation_status','calculation_value','missing_information','calculation_approximate','calculation_steps','calculation_verification') if k in local}))
    # Open-topic research is a separate, explicit-consent route. Never
    # override the existing verified count/claim or local solver.
    if mode=='serve' and not engine.slots(message) and not engine.claim_question(message):
        public=open_research.parse(message)
        if public is None:
            auto_web = (
                os.getenv('EAGLE_TEACHER_WEB','0')=='1'
                if web_enabled is None
                else web_enabled is True
            )
            if auto_web:
                public=open_research.parse_natural_research(message)
        if public is not None:
            day=current_day() if as_of is None else as_of
            enabled=os.getenv('EAGLE_TEACHER_WEB','0')=='1' if web_enabled is None else web_enabled is True
            resolver=None
            if enabled and public.kind in ('definition','mechanism'):
                from .research_presentation import public_discovery_hint
                resolver=lambda:public_discovery_hint(public.label or public.subject)
            return open_research.run(public,as_of=day,web_enabled=enabled,resolve_alias=resolver)
    context=_first_planet(message,history)
    if context is not None:return context if mode=='serve' else None
    original_message=message
    _,direct_style=engine.question_style_parts(message)
    alternative=engine.alternative_requested(message)
    if engine.refresh_followup_requested(message):
        previous=public_antecedent(message,history)
        slot=engine.slots(previous) if previous else None
        if not slot:return None
        entity,prop,_=slot
        message=f'{engine.TOPICS[entity][0][0]} kac {engine.PROPS[prop][0]} var? Yeniden araştır.'
    _,explicit_sources=engine.public_question_parts(message)
    explicit_refresh=engine.refresh_requested(message)
    proposed=engine.claim_question(message)
    if proposed:message,claim=proposed
    else:claim=None
    followup=None
    style=None
    context_switch=False
    if not engine.slots(message):
        edit=transition(message)
        # Preserve prior explicit source/why/repeat intent contracts. A new
        # presentation request must still resolve an immediately relevant
        # public antecedent before re-reading its confirmed evidence.
        style=public_presentation(message)
        old_intent=classify_followup(message)
        bare_why=norm(message).strip().rstrip('?.!') in ('neden','niye','nicin')
        intent=('switch' if edit else 'sources' if source_requested(message)
                else 'presentation' if style and not bare_why else old_intent)
        if intent=='other':return None
        previous=public_antecedent(message,history)
        if not previous:return None
        if intent=='ambiguous':return _clarify_context() if mode=='serve' else None
        if intent=='switch':
            question=apply_transition(previous,edit)
            if not question:return _clarify_context() if mode=='serve' else None
            message=question;context_switch=True
        else:
            message=previous;followup=intent
    day=current_day() if as_of is None else as_of
    pm,em=models()
    p=engine.retry_plan(pm,message,permission=True)
    if p.get('status')!='planned':return None
    database=db_path if db_path is not None else os.getenv('EAGLE_TEACHER_DB',str(ROOT.parent/'eagle_teacher_knowledge.sqlite3'))
    # Do not silently bypass a conflicting/failed ledger with the bundled seed.
    try:z,kind=_cached(message,p,day,pm,em,database)
    except (OSError,ValueError,KeyError,TypeError,sqlite3.Error):z,kind={'status':'review_required'},'ledger'
    # Stable anatomy is local knowledge, not a claim of publisher verification.
    # Only use it for an ordinary question with no reviewed evidence or conflict.
    if mode=='serve' and kind=='seed' and not followup and not explicit_sources and claim is None and not context_switch and (p['entity'],p['property'])==('adult human','bone') and z.get('status')=='uncertain' and not z.get('records') and not z.get('conflict'):
        local=answer_fact('Bir yetişkinin kaç kemiği var?')
        if local is not None:
            return dict(ok=True,answer=local['answer'],eagle_direct=True,web_search=False,teacher_mode='serve',research_status='local_answer',research_sources=[],verification_status='local_knowledge',event_verified=False,place_gallery=False,media_images={'images':[]})
    used_live=False
    web_enabled=os.getenv('EAGLE_TEACHER_WEB','0')=='1' if web_enabled is None else web_enabled is True
    if mode=='shadow':
        # Shadow is strictly local/cache-only, doesn't change the old response.
        print('[EagleTeacher shadow] '+str(z.get('status','unknown')),flush=True)
        return None
    # A pending, independently corroborated contrary candidate is not learned
    # knowledge. It *does* suspend recall of the older number until an operator
    # reviews it, but never mutates the approved ledger during a chat.
    baseline=z.get('value') if z.get('status') in ('corroborated','remembered_verified') else z.get('historical_value') if z.get('status')=='stale' else None
    if baseline is not None:
        # A later approval date alone does not make old captured evidence
        # newer than a pending candidate. Require all accepted captures newer
        # (or an explicit dismissal/replacement) before removing the hold.
        baseline_at=z.get('historical_oldest_retrieved_at') or min((r['retrieved_at'] for r in z.get('records',[]) if not r.get('reasons') and r.get('retrieved_at')),default=None)
        review_path=os.getenv('EAGLE_TEACHER_REVIEW_DB','')
        if baseline_at and review_path:
            from .review import pending_conflict
            guard=pending_conflict(review_path,database,p,baseline,baseline_at=baseline_at,as_of=day,model=em)
            if guard in ('held','unavailable'):
                reply=_uncertain('pending_conflict' if guard=='held' else 'review_unavailable')
                if followup:reply.update(teacher_followup=True,teacher_followup_kind=followup)
                return reply
    if followup:
        # Followups may re-read confirmed public evidence, never initiate
        # another external request or inherit an answer from untrusted text.
        if z.get('status') not in ('corroborated','remembered_verified'):
            answer=_uncertain(_failure_reason(z))
            answer['answer']+=' Önceki konuyu anladım; açık soruyu tekrar sorarsan yeni kaynaklarla araştırabilirim.'
            answer['error']=answer['answer']
        else:
            answer=_answer(p,z,kind,False)
            if followup=='sources' and answer.get('ok'):
                answer['answer']+='\nKullandığım kaynak kayıtları:\n'+ '\n'.join(f"• {r['title']}: {r['url']}" for r in answer['research_sources'])+'\nBu kayıtlar aynı sayı ve kapsamı destekliyor; yeni web araştırması yapılmadı.'
            elif followup=='presentation' and style:
                answer=present(p,z,answer,style)
            elif followup=='why' and answer.get('ok'):
                if norm(original_message).strip().rstrip('?.!') in ('neden','niye','nicin'):
                    answer=present(p,z,answer,'explain')
                else:
                    # Older source-verification wording retains its count
                    # label, while still giving an evidence-specific reason.
                    original=answer['answer']
                    answer=present(p,z,answer,'explain')
                    answer['answer']=original.split('\n',1)[0].split(' Bu bilgi',1)[0]+' '+answer['answer']
        answer['teacher_followup']=True;answer['teacher_followup_kind']=followup
        return explain_evidence(answer,p,z)
    if z.get('status')=='review_required':return _uncertain('review_required')
    stale_ledger=z if kind=='ledger' and z.get('status')=='stale' else None
    previous_date=z.get('historical_oldest_retrieved_at') or min((r['retrieved_at'] for r in z.get('records',[]) if not r.get('reasons') and r.get('retrieved_at')),default=None)
    if explicit_refresh and not web_enabled:return _uncertain('refresh_disabled')
    # Explicit recheck also compares against a currently corroborated record.
    # Old counts and dates guide comparison only, not votes in the new round.
    previous_value=stale_ledger['historical_value'] if stale_ledger else (
        z.get('value') if explicit_refresh and z.get('status') in ('corroborated','remembered_verified') else None)
    previous_urls=(stale_ledger['historical_urls'] if stale_ledger else
        [r['url'] for r in z.get('records',[]) if not r.get('reasons') and r.get('value')==previous_value]
        if previous_value is not None else [])
    excluded=tuple(sorted({engine.trusted_group(u) for u in previous_urls if engine.trusted_group(u)})) if alternative else ()
    if (explicit_refresh or z.get('status') not in ('corroborated','remembered_verified')) and web_enabled:
        # Disabled unless the operator specifies a separate queue path.
        # Only the built-in publisher provider is allowed to stage evidence.
        review_path=os.getenv('EAGLE_TEACHER_REVIEW_DB','') if provider_factory is None and allow_review else ''
        try:
            if provider_factory is not None:
                provider=provider_factory(p,em,day)
            elif alternative:
                links=list(dict.fromkeys(discovery_urls(p)+previous_urls))
                provider=make_provider(p,em,retrieved_at=day,known_urls=links,excluded_groups=excluded)
            elif previous_urls:
                links=list(dict.fromkeys(previous_urls+discovery_urls(p)))
                provider=make_provider(p,em,retrieved_at=day,known_urls=links)
            else:
                provider=make_provider(p,em,retrieved_at=day)
            if alternative and excluded and provider_factory is not None:
                upstream=provider
                def provider(q):
                    got=upstream(q)
                    return [r for r in got if isinstance(r,dict) and engine.trusted_group(r.get('url')) not in excluded] if isinstance(got,list) else got
            z=engine.research(message,provider,permission=True,planner=pm,model=em,as_of=day,capture_review=bool(review_path),fresh_only=True)
            used_live=bool(z.get('provider_calls'));kind='live'
        except Exception:return _uncertain('provider_error')
        if review_path and z.get('review_rows'):
            try:
                from .review import stage_live_candidate
                staged=stage_live_candidate(review_path,database,p,z['review_rows'],captured_at=day,model=em)
                if staged and staged['status']=='queue_full':
                    print('[EagleTeacher review queue] full',flush=True)
            except (OSError,ValueError,TypeError,sqlite3.Error) as exc:
                # Queue failures cannot erase an otherwise corroborated answer.
                print('[EagleTeacher review queue]',type(exc).__name__,flush=True)
    if z.get('status') not in ('corroborated','remembered_verified'):
        # Only stable local knowledge, never override conflicting or stale evidence,
        # explicit verification requests, or a ledger decision.
        if p['entity'] not in NEW_TOPICS and kind=='seed' and not used_live and not explicit_sources and claim is None and not context_switch and z.get('status') in ('unknown','insufficient','uncertain') and not z.get('conflict') and not z.get('records'):
            local=answer_geometry(message) or answer_fact(message)
            if local is not None:
                return dict(ok=True,answer=local['answer'],eagle_direct=True,web_search=False,teacher_mode='serve',research_status='local_answer',research_sources=[],verification_status='local_knowledge',event_verified=False,place_gallery=False,media_images={'images':[]})
        reply=explain_evidence(_uncertain(_failure_reason(z,used_live),used_live),p,z)
        return _with_attempt_report(reply,z,used_live,alternative,excluded)
    if previous_value is not None and used_live and z['value']!=previous_value:
        # Two current publishers may agree on a changed count, but the
        # previous reviewed record must not be silently replaced or
        # discarded. The optional queue already retained the new evidence.
        answer=_uncertain('review_required',True)
        answer['answer']='Yeni kaynaklar önceki incelenmiş bilgiyle uyuşmuyor. Bilginin yeniden incelenmesi gerekiyor; kesin sayı vermiyorum.'
        answer['error']=answer['answer']
        answer['teacher_recheck_status']='changed_requires_review'
        answer=explain_evidence(answer,p,z,previous_value=previous_value,previous_date=previous_date)
        return _with_attempt_report(answer,z,used_live,alternative,excluded)
    answer=_answer(p,z,kind,used_live)
    if direct_style:answer=present(p,z,answer,direct_style)
    if previous_value is not None and used_live and answer.get('ok'):
        answer['teacher_recheck_status']='agrees'
        answer['answer']+=' Yeni kaynak kayıtları daha önce incelenmiş bilgiyle uyumlu.'
    if context_switch:answer['teacher_context_switch']=True
    if claim is not None and answer.get('ok'):
        matches=claim==z['value']
        answer['teacher_claim_verified']=matches
        answer['answer']=('Evet, verdiğin sayı doğrulandı. ' if matches else 'Hayır, verdiğin sayı doğrulanmış sonuçla uyuşmuyor. ')+answer['answer']
    return _with_attempt_report(explain_evidence(answer,p,z),z,used_live,alternative,excluded)
