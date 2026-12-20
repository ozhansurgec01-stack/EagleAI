"""Feature-gated public count route. No runtime training or automatic writes."""
import json
import os
import sqlite3
from datetime import datetime,timezone
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit
from . import research as engine
from .classifier import norm
from .knowledge import PublicKnowledge
from .provider import make_provider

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
        line+=" Bu bilgi onaylanmış bilgi hafızasından, kaynakları yeniden kontrol edilerek getirildi."
    else:
        line+=" İki farklı yayıncıdan alınan, aynı kapsamı destekleyen metinler karşılaştırıldı."
    sources=[];seen=set()
    for r in z.get('records',[]):
        if r.get('reasons') or r.get('value')!=val or r.get('url') in seen:continue
        if not engine.trusted_group(r.get('url')):continue
        seen.add(r['url']);sources.append({'id':len(sources)+1,'title':r['publisher'],'url':r['url'],'domain':urlsplit(r['url']).hostname,'source_type':'live_publisher_policy' if used_live else 'reviewed_capture','independently_verified':False})
    if len({x['title'] for x in sources})<2:return _uncertain('insufficient',used_live)
    line+='\nKaynaklar: '+', '.join(dict.fromkeys(x['title'] for x in sources))+'.'
    return {'ok':True,'answer':line,'eagle_direct':True,'web_search':used_live,'teacher_mode':'serve','research_status':'teacher_publisher_corroboration' if used_live else 'teacher_cached_corroboration','research_sources':sources,'verification_status':'two_publisher_count_agreement','event_verified':False,'teacher_source_kind':source_kind,'place_gallery':True,'media_images':{'images':[]}}
def _uncertain(reason,used_live=False):
    text='Bu soruyu iki farklı, uygun yayıncıdan doğrulayamadım. Kesin bir sayı vermiyorum.'
    if reason=='review_required':text='Önceden öğrenilen bu bilgi yeniden inceleme gerektiriyor. Kesin bir sayı vermiyorum.'
    return {'ok':False,'answer':text,'error':text,'eagle_direct':True,'web_search':used_live,'teacher_mode':'serve','research_status':'teacher_uncertain','research_sources':[],'verification_status':'unverified','event_verified':False,'place_gallery':True,'media_images':{'images':[]}}


def _public_antecedent(message,history):
    """Resolve only exact public read-only followups. History is untrusted:
    select a previous public question, never use its answer as evidence or
    send the conversation to a provider. No cross-request memory here.
    """
    phrase=norm(message).strip().rstrip('?.!').strip()
    if phrase not in {'neden','nicin','niye','gerekce neydi','tekrar soyler misin','cevabin neydi','bir daha soyle','sonucu tekrar soyle'}:return None
    if not isinstance(history,list):return None
    recent=history[-3:]
    def field(r):
        if not isinstance(r,dict):return None
        t=r.get('text',r.get('content'))
        return t.strip() if isinstance(t,str) and len(t)<=240 else None
    if recent and isinstance(recent[-1],dict) and recent[-1].get('role')=='user' and field(recent[-1])==message.strip():recent=recent[:-1]
    if len(recent)<2:return None
    prior,answer=recent[-2:]
    if not isinstance(prior,dict) or not isinstance(answer,dict) or prior.get('role')!='user' or answer.get('role') not in ('assistant','model'):return None
    q=field(prior)
    if not q or not engine.slots(q):return None
    return q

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
            return dict(ok=True,answer=f'Bana ulaşan sohbet geçmişindeki tanıdığım gezegen sorularının ilki {LABELS[slot[0]]} hakkındaydı.',eagle_direct=True,web_search=False,teacher_mode='serve',teacher_context=True)
    return dict(ok=False,answer='Bana ulaşan sohbet geçmişinde hangi gezegeni ilk sorduğunu belirleyemedim.',eagle_direct=True,web_search=False,teacher_mode='serve',teacher_context=True)

def maybe_answer(message,*,history=None,mode=None,web_enabled=None,as_of=None,db_path=None,provider_factory=None):
    mode=os.getenv('EAGLE_TEACHER_MODE','off') if mode is None else mode
    if mode not in ('shadow','serve'):return None
    if not isinstance(message,str) or len(message)>240:return None
    context=_first_planet(message,history)
    if context is not None:return context if mode=='serve' else None
    proposed=engine.claim_question(message)
    if proposed:message,claim=proposed
    else:claim=None
    followup=False
    if not engine.slots(message):
        previous=_public_antecedent(message,history)
        if not previous:return None
        message=previous;followup=True
    day=current_day() if as_of is None else as_of
    pm,em=models()
    p=engine.retry_plan(pm,message,permission=True)
    if p.get('status')!='planned':return None
    database=db_path if db_path is not None else os.getenv('EAGLE_TEACHER_DB',str(ROOT.parent/'eagle_teacher_knowledge.sqlite3'))
    # Do not silently bypass a conflicting/failed ledger with the bundled seed.
    try:z,kind=_cached(message,p,day,pm,em,database)
    except (OSError,ValueError,KeyError,TypeError,sqlite3.Error):z,kind={'status':'review_required'},'ledger'
    used_live=False
    web_enabled=os.getenv('EAGLE_TEACHER_WEB','0')=='1' if web_enabled is None else web_enabled is True
    if mode=='shadow':
        # Shadow is strictly local/cache-only, doesn't change the old response.
        print('[EagleTeacher shadow] '+str(z.get('status','unknown')),flush=True)
        return None
    if followup:
        # Followups may re-read confirmed public evidence, never initiate
        # another external request or inherit an answer from untrusted text.
        if z.get('status') not in ('corroborated','remembered_verified'):return None
        answer=_answer(p,z,kind,False);answer['teacher_followup']=True;return answer
    if z.get('status')=='review_required':return _uncertain('review_required')
    if z.get('status') not in ('corroborated','remembered_verified') and web_enabled:
        try:
            provider=(provider_factory or (lambda plan,model,day:make_provider(plan,model,retrieved_at=day)))(p,em,day)
            z=engine.research(message,provider,permission=True,planner=pm,model=em,as_of=day)
            used_live=bool(z.get('provider_calls'));kind='live'
        except Exception:return _uncertain('provider_error')
    if z.get('status') not in ('corroborated','remembered_verified'):return _uncertain(z.get('status'),used_live)
    answer=_answer(p,z,kind,used_live)
    if claim is not None and answer.get('ok'):
        matches=claim==z['value']
        answer['teacher_claim_verified']=matches
        answer['answer']=('Evet, verdiğin sayı doğrulandı. ' if matches else 'Hayır, verdiğin sayı doğrulanmış sonuçla uyuşmuyor. ')+answer['answer']
    return answer
