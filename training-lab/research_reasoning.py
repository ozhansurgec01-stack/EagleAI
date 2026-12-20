"""Derive a comparison from two independently corroborated results.
Not a general arithmetic or fact engine. Refuse conflicting, stale or
mismatched property/scope; no private memory reads or writes.
"""
from datetime import date
def compare(left,right,*,left_date,right_date):
    def good(z):
        return isinstance(z,dict) and z.get('status')=='corroborated' and type(z.get('value')) is int and z['value']>=0 and not z.get('conflict') and len(z.get('groups',{}).get(str(z['value']),[]))>=2
    if not good(left) or not good(right):return dict(status='uncertain',reason='not_corroborated')
    try:
        if date.fromisoformat(left_date)!=date.fromisoformat(right_date):return dict(status='uncertain',reason='date_mismatch')
    except (ValueError,TypeError):return dict(status='uncertain',reason='invalid_date')
    a=left['plan'];b=right['plan']
    if a['property']!=b['property'] or left.get('qualifier')!=right.get('qualifier'):return dict(status='uncertain',reason='different_property_or_scope')
    if a['entity']==b['entity'] and left['value']!=right['value']:return dict(status='uncertain',reason='entity_conflict')
    x=left['value'];y=right['value']
    return dict(status='derived',left=a['entity'],right=b['entity'],property=a['property'],relation='greater' if x>y else 'less' if x<y else 'equal',difference=abs(x-y),evidence=[left['groups'],right['groups']])
