"""Recall only the caller's bounded conversation, without network or writes."""
import re
from .classifier import norm
from .reasoning_history import previous_questions
from . import research_context as context

FIRST = re.compile(r'(?:sana )?(?:sordugum |bu sohbetteki )?ilk sorum? (?:neydi|ne idi|ne)')
# 'ilk soru' and 'ilk sorum' both occur naturally.
TOPIC = re.compile(r'(?:biraz once |az once |en son |onceki sohbette )?(?:hangi (?:konu|hayvan|gezegen|yer|sehir|nesne|canli|kavram) hakkinda konusuyorduk|ne hakkinda konusuyorduk|konumuz neydi|hangi konuyu konusuyorduk)')

def intent(message):
    if not isinstance(message,str) or len(message)>120 or '\n' in message:return None
    t=norm(message).strip().rstrip('?.!').strip()
    if FIRST.fullmatch(t) or t in ('sana sordugum ilk soru neydi','bu sohbette ilk ne sordum'):return 'first'
    if TOPIC.fullmatch(t):return 'topic'
    return None

def answer(message,history):
    kind=intent(message)
    if not kind:return None
    qs=list(previous_questions(message,history,limit=10))
    if not qs:
        line='Bu sohbetin önceki sorularını göremiyorum. Hatırlıyormuş gibi yapmak istemem.'
    elif kind=='topic':
        line='Son konuyu güvenle belirleyemiyorum. Hangi konuyu kastettiğini hatırlatır mısın?'
        for q in qs:
            if intent(q) or context.edit(q):continue
            plan=context._anchor(q)
            if plan:line=f'Biraz önce “{q}” sorusu üzerinde konuşuyorduk.'
            break
    elif kind=='first':
        # Do not echo raw private/action messages or arbitrary instructions.
        first=qs[-1]
        from . import dialogue
        if context._anchor(first) or dialogue.engine.slots(first):
            line=f'Bana ulaşan sohbet geçmişindeki ilk sorun şuydu: “{first}”'
        else:
            line='Bana ulaşan ilk mesajın içeriğini güvenli bir soru olarak belirleyemedim.'
        if len(qs)==10:line+=' Daha eski sorular bu hafıza penceresinin dışında olabilir.'
    return dict(ok=True,answer=line,eagle_direct=True,web_search=False,
                reasoning_version='lesson66',conversation_recall=kind,
                media_images={'images':[]},place_gallery=False)
