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
from .explanation import answer_why
from .category_language import answer_category
from .causal_language import answer_causal
from .verify_language import answer_verify
from .context_arithmetic import answer_context_arithmetic
from .lesson30 import answer_reasoning

ROOT=Path(__file__).resolve().parent
LABELS={'mars':'Mars','mercury':'Merkür','venus':'Venüs','solar system':'Güneş Sistemi','insect':'Tipik yetişkin böcek','spider':'Tipik örümcek','hexagon':'Altıgen','octagon':'Sekizgen','triangle':'Üçgen','adult human':'Tipik yetişkin insan'}
PROPERTIES={'moon':'uydu','planet':'gezegen','leg':'bacak','side':'kenar','bone':'kemik','tooth':'diş'}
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
    return {'ok':True,'answer':line,'eagle_direct':True,'web_search':used_live,'teacher_mode':'serve','research_status':'teacher_publisher_corroboration' if used_live else 'teacher_cached_corroboration','research_sources':sources,'verification_status':'two_publisher_count_agreement','event_verified':False,'teacher_source_kind':source_kind,'place_gallery':False,'media_images':{'images':[]}}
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


def _history_field(row):
    if not isinstance(row,dict):return None
    t=row.get('text',row.get('content'))
    return t.strip() if isinstance(t,str) and len(t)<=240 else None

def _named_topic(text):
    """Only explicit topic changes, never anonymous pronouns or private data."""
    if not isinstance(text,str) or len(text)>100 or re.search(r'[\n\r:;"/\\@]',text):return None
    t=norm(text).strip()
    m=re.fullmatch(r'(?:peki(?: ya)?|ya),? ([a-z ]+)\?',t)
    if not m:return None
    keys=[key for key,(aliases,_,_) in engine.TOPICS.items() if m[1] in aliases]
    return keys[0] if len(keys)==1 else None

def _switch(question,target):
    slot=engine.slots(question)
    if not slot or target not in engine.TOPICS:return None
    aliases,_,properties=engine.TOPICS[target]
    if slot[1] not in properties:return None
    q=f"{aliases[0]} kac {engine.PROPS[slot[1]][0]} var?"
    return q if engine.slots(q) else None

def _public_antecedent(message,history):
    """Resolve at most four contiguous public turns. Assistant content is
    untrusted and never evidence. Stop at private, ambiguous or malformed turn.
    """
    if not isinstance(history,list):return None
    recent=history[-9:]
    if recent and isinstance(recent[-1],dict) and recent[-1].get('role')=='user' and _history_field(recent[-1])==message.strip():recent=recent[:-1]
    pending=[]
    for i in range(0,min(len(recent)//2,4)):
        prior,answer=recent[-2-2*i],recent[-1-2*i]
        if not isinstance(prior,dict) or not isinstance(answer,dict) or prior.get('role')!='user' or answer.get('role') not in ('assistant','model'):return None
        q=_history_field(prior)
        if not q:return None
        claim=engine.claim_question(q)
        if claim:q=claim[0]
        if engine.slots(q):
            for target in reversed(pending):
                if target is not None:
                    q=_switch(q,target)
                    if not q:return None
            return q
        target=_named_topic(q)
        if target:pending.append(target)
        elif engine.refresh_followup_requested(q) or classify_followup(q) in ('why','repeat'):pending.append(None)
        else:return None
    return None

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
        if slot and slot[0] in ('mars','venus','mercury'):
            return dict(ok=True,answer=f'Bana ulaşan sohbet geçmişindeki tanıdığım gezegen sorularının ilki {LABELS[slot[0]]} hakkındaydı.',eagle_direct=True,web_search=False,teacher_mode='serve',teacher_context=True,place_gallery=False,media_images={'images':[]})
    return dict(ok=False,answer='Bana ulaşan sohbet geçmişinde hangi gezegeni ilk sorduğunu belirleyemedim.',eagle_direct=True,web_search=False,teacher_mode='serve',teacher_context=True)

def maybe_answer(message,*,history=None,mode=None,web_enabled=None,as_of=None,db_path=None,provider_factory=None):
    mode=os.getenv('EAGLE_TEACHER_MODE','off') if mode is None else mode
    if mode not in ('shadow','serve'):return None
    if not isinstance(message,str) or len(message)>240:return None
    local=answer_arithmetic(message) or answer_context_arithmetic(message,history) or answer_reasoning(message,history) or answer_category(message) or answer_causal(message) or answer_verify(message)
    if local is None and not engine.slots(message):
        local=answer_geometry(message) or answer_fact(message)
    if local is not None:
        if mode!='serve':return None
        return dict(ok=True,answer=local['answer'],eagle_direct=True,web_search=False,teacher_mode='serve',research_status='local_answer',research_sources=[],verification_status='local_knowledge',event_verified=False,place_gallery=False,media_images={'images':[]})
    context=_first_planet(message,history)
    if context is not None:return context if mode=='serve' else None
    original_message=message
    if engine.refresh_followup_requested(message):
        previous=_public_antecedent(message,history)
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
    context_switch=False
    if not engine.slots(message):
        target=_named_topic(message)
        intent='switch' if target else classify_followup(message)
        if intent=='other':return None
        previous=_public_antecedent(message,history)
        if not previous:return None
        if intent=='ambiguous':return _clarify_context() if mode=='serve' else None
        if intent=='switch':
            question=_switch(previous,target)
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
    if followup=='why' and norm(original_message).strip().rstrip('?.!') in ('neden','niye') and z.get('status') in ('corroborated','remembered_verified'):
        topic={('mars','moon',2):'mars_moons',('octagon','side',8):'octagon_sides'}.get((p['entity'],p['property'],z['value']))
        if topic:
            local=answer_why('Neden?',{'topic':topic,'ambiguous':False})
            answer=_answer(p,z,kind,False)
            if answer.get('ok'):
                answer['answer']=local['answer']
                answer['teacher_followup']=True
                answer['teacher_followup_kind']='why'
                return answer
    if followup:
        # Followups may re-read confirmed public evidence, never initiate
        # another external request or inherit an answer from untrusted text.
        if z.get('status') not in ('corroborated','remembered_verified'):
            answer=_uncertain(z.get('status','insufficient'))
            answer['answer']='Önceki konuyu anladım, ancak şu anda kayıtlı kanıtları yeniden doğrulayamadım. Açık soruyu tekrar sorarsan araştırabilirim.'
            answer['error']=answer['answer']
        else:
            answer=_answer(p,z,kind,False)
            if followup=='why' and answer.get('ok'):
                answer['answer']='Doğrulama gerekçem: aynı sayı ve kapsamı destekleyen iki farklı yayıncı kaydını karşılaştırdım. '+answer['answer']
        answer['teacher_followup']=True;answer['teacher_followup_kind']=followup
        return answer
    if z.get('status')=='review_required':return _uncertain('review_required')
    stale_ledger=z if kind=='ledger' and z.get('status')=='stale' else None
    if explicit_refresh and not web_enabled:return _uncertain('refresh_disabled')
    # Explicit recheck also compares against a currently corroborated record.
    # Old counts and dates guide comparison only, not votes in the new round.
    previous_value=stale_ledger['historical_value'] if stale_ledger else (
        z.get('value') if explicit_refresh and z.get('status') in ('corroborated','remembered_verified') else None)
    previous_urls=(stale_ledger['historical_urls'] if stale_ledger else
        [r['url'] for r in z.get('records',[]) if not r.get('reasons') and r.get('value')==previous_value]
        if previous_value is not None else [])
    if (explicit_refresh or z.get('status') not in ('corroborated','remembered_verified')) and web_enabled:
        # Disabled unless the operator specifies a separate queue path.
        # Only the built-in publisher provider is allowed to stage evidence.
        review_path=os.getenv('EAGLE_TEACHER_REVIEW_DB','') if provider_factory is None else ''
        try:
            if provider_factory is not None:
                provider=provider_factory(p,em,day)
            elif previous_urls:
                links=list(dict.fromkeys(previous_urls+discovery_urls(p)))
                provider=make_provider(p,em,retrieved_at=day,known_urls=links)
            else:
                provider=make_provider(p,em,retrieved_at=day)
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
        if kind=='seed' and not used_live and not explicit_sources and claim is None and not context_switch and z.get('status') in ('unknown','insufficient','uncertain') and not z.get('conflict') and not z.get('records'):
            local=answer_geometry(message) or answer_fact(message)
            if local is not None:
                return dict(ok=True,answer=local['answer'],eagle_direct=True,web_search=False,teacher_mode='serve',research_status='local_answer',research_sources=[],verification_status='local_knowledge',event_verified=False,place_gallery=False,media_images={'images':[]})
        return _uncertain(_failure_reason(z,used_live),used_live)
    if previous_value is not None and used_live and z['value']!=previous_value:
        # Two current publishers may agree on a changed count, but the
        # previous reviewed record must not be silently replaced or
        # discarded. The optional queue already retained the new evidence.
        answer=_uncertain('review_required',True)
        answer['answer']='Yeni kaynaklar önceki incelenmiş bilgiyle uyuşmuyor. Bilginin yeniden incelenmesi gerekiyor; kesin sayı vermiyorum.'
        answer['error']=answer['answer']
        answer['teacher_recheck_status']='changed_requires_review'
        return answer
    answer=_answer(p,z,kind,used_live)
    if previous_value is not None and used_live and answer.get('ok'):
        answer['teacher_recheck_status']='agrees'
        answer['answer']+=' Yeni kaynak kayıtları daha önce incelenmiş bilgiyle uyumlu.'
    if context_switch:answer['teacher_context_switch']=True
    if claim is not None and answer.get('ok'):
        matches=claim==z['value']
        answer['teacher_claim_verified']=matches
        answer['answer']=('Evet, verdiğin sayı doğrulandı. ' if matches else 'Hayır, verdiğin sayı doğrulanmış sonuçla uyuşmuyor. ')+answer['answer']
    return answer

