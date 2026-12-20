import re

SIDES={'ucgen':3,'dortgen':4,'besgen':5,'altigen':6,'yedigen':7,'sekizgen':8,'dokuzgen':9,'ongen':10}
def answer_geometry(message):
    if not isinstance(message,str) or len(message)>160:
        return None
    s=message.strip().replace('İ','i').lower().translate(str.maketrans('ıçğöşü','icgosu'))
    # Compose a count from a known polygon definition and a new quantity.
    numbers={'iki':2,'uc':3,'dort':4,'bes':5,'alti':6,'yedi':7,'sekiz':8,'dokuz':9,'on':10}
    # Mixed groups: parse each term independently and sum its contribution.
    mixed=re.fullmatch(r'(.+) toplam kac kenari var\??',s)
    if mixed and ' ve ' in mixed[1]:
        terms=mixed[1].split(' ve ')
        if 2<=len(terms)<=6:
            values=[]
            for term in terms:
                m=re.fullmatch(r'(\d{1,6}|bir|iki|uc|dort|bes|alti|yedi|sekiz|dokuz|on) (?:tane )?([a-z]+)',term)
                if not m:
                    break
                shape=next((k for k in SIDES if m[2] in (k,k+'in',k+'un')),None)
                if shape is None:
                    break
                n=int(m[1]) if m[1].isdigit() else 1 if m[1]=='bir' else numbers[m[1]]
                values.append((n,SIDES[shape]))
            if len(values)==len(terms):
                trace=' + '.join(f'{n} × {k}' for n,k in values)
                return {'answer':f'{trace} = {sum(n*k for n,k in values)} kenar eder (kenarlar ayrı ayrı sayıldığında).','web_search':False,'writes':False}
    group=re.fullmatch(r'(\d{1,6}|iki|uc|dort|bes|alti|yedi|sekiz|dokuz|on) (?:tane )?([a-z]+)(?:in|un)? toplam kac kenari var\??',s)
    if group:
        shape=group[2]
        if shape not in SIDES:
            shape=next((k for k in SIDES if shape in (k+'in',k+'un')),None)
        if shape in SIDES:
            n=int(group[1]) if group[1].isdigit() else numbers[group[1]]
            sides=SIDES[shape]
            return {'answer':f'Her şeklin {sides} kenarı vardır. {n} × {sides} = {n*sides} kenar eder (kenarlar ayrı ayrı sayıldığında).','web_search':False,'writes':False}
    m=re.fullmatch(r'(?:bir )?([a-z]+)in kac kenari var\??',s)
    if not m or m[1] not in SIDES:
        return None
    return {'answer':f'{SIDES[m[1]]} kenarı vardır.','web_search':False,'writes':False}
