import re
from .arithmetic import calculate

def answer_arithmetic(message):
    if not isinstance(message,str) or len(message)>160:
        return None
    s=message.replace('İ','i').lower().strip().replace('ı','i').replace('ş','s').replace('ç','c').replace('ğ','g').replace('ü','u').replace('ö','o')
    m=re.fullmatch(r'(\d{1,12})\s*tl(?: borctan| borcum var,?)\s+(\d{1,12})\s*tl\s*(?:odersem|odeme yaparsam)\s+(?:ne kadar|kac tl)\s+kalir\??',s)
    if not m:
        m=re.fullmatch(r'([0-9]{1,12}) tl borcum vardi, ([0-9]{1,12}) tl odesem kac tl kalir\? bu sadece bir ornektir, borc kaydetme\.?',s)
    if not m:
        m=re.fullmatch(r"([0-9]{1,12}) tl borcumun ([0-9]{1,12}) tl['’]sini odesem geriye ne kalir\??",s)
    if not m:
        m=re.fullmatch(r'([0-9]{1,12}) lira borcum var,? ([0-9]{1,12}) lira odersem kalan kac lira\??',s)
    if not m:
        return None
    initial,paid=map(int,m.groups())
    if paid>initial:
        return None
    result,_=calculate(initial,[('subtract',paid)])
    return {'answer':f'{initial} - {paid} = {result} TL kalır. Bu yalnızca hesaplamadır; kayıt oluşturulmadı.','web_search':False,'writes':False,'value':int(result),'principal':initial,'payment':paid}
