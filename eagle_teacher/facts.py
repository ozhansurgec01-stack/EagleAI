import re

def answer_fact(message):
    if not isinstance(message,str) or len(message)>160:
        return None
    s=message.strip().replace('İ','i').lower().translate(str.maketrans('ıçğöşü','icgosu'))
    if re.fullmatch(r'(?:bir )?yetiskinin kac kemigi var\??',s):
        answer='Bir yetişkinin iskeletinde genellikle 206 kemik bulunur. Sayı kişiden kişiye değişebilir.'
    elif re.fullmatch(r'(?:bir )?orumcegin kac bacagi var\??',s):
        answer='Örümceklerin normalde 8 bacağı vardır.'
    elif re.fullmatch(r"(?:peki )?(?:venus|merkur)['’]un kac uydusu var\??",s):
        answer='Doğal uydusu yoktur (0).'
    else:
        return None
    return {'answer':answer,'web_search':False,'writes':False,'evidence_status':'local_knowledge'}
