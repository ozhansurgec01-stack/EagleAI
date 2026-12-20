"""Session-only prior user premises; ignore assistant answer bodies."""
def previous_questions(message, history, limit=4):
    if not isinstance(history,list):return
    rows=history[-(limit*2+1):]
    def field(row):
        if not isinstance(row,dict):return None
        q=row.get('text',row.get('content'))
        return q.strip() if isinstance(q,str) and 0<len(q)<=240 else None
    if rows and isinstance(rows[-1],dict) and rows[-1].get('role')=='user' and field(rows[-1])==message.strip():
        rows=rows[:-1]
    for i in range(0,min(len(rows)//2,limit)):
        u,a=rows[-2-2*i],rows[-1-2*i]
        if (not isinstance(u,dict) or not isinstance(a,dict)
            or u.get('role')!='user' or a.get('role') not in ('assistant','model')):
            return
        q=field(u)
        if not q:return
        yield q
