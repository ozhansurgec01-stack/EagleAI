def answer_why(message,context):
    if not isinstance(message,str) or message.strip().replace('İ','i').lower().rstrip('?') not in ('neden','niye'):
        return None
    if not isinstance(context,dict) or context.get('ambiguous') is not False:
        return {'status':'clarify','web_search':False,'writes':False}
    explanations={
        'mars_moons':'Mars\'ın iki doğal uydusu Phobos ve Deimos gözlemlenmiştir. Nasıl oluştukları kesin olarak bilinmiyor; yakalanma ve çarpışma kökenli oluşum gibi hipotezler araştırılıyor.',
        'octagon_sides':'Sekizgen, tanımı gereği sekiz kenarlı bir çokgendir.'
    }
    answer=explanations.get(context.get('topic')) if isinstance(context.get('topic'),str) else None
    if answer is None:
        return {'status':'clarify','web_search':False,'writes':False}
    return {'status':'answered','answer':answer,'web_search':False,'writes':False,'evidence_status':'local_knowledge'}
