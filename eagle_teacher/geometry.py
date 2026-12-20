import re

SIDES={'ucgen':3,'dortgen':4,'besgen':5,'altigen':6,'yedigen':7,'sekizgen':8,'dokuzgen':9,'ongen':10}
def answer_geometry(message):
    if not isinstance(message,str) or len(message)>160:
        return None
    s=message.strip().replace('İ','i').lower().translate(str.maketrans('ıçğöşü','icgosu'))
    m=re.fullmatch(r'(?:bir )?([a-z]+)in kac kenari var\??',s)
    if not m or m[1] not in SIDES:
        return None
    return {'answer':f'{SIDES[m[1]]} kenarı vardır.','web_search':False,'writes':False}
