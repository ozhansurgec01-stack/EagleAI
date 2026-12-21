"""Bounded NASA image archive fallback for identified public astronomy topics."""
import json
import re
import unicodedata
from urllib.parse import quote, unquote, urlencode, urlsplit
from urllib.request import build_opener, Request, HTTPRedirectHandler

API = 'https://images-api.nasa.gov/search'
MAX_BYTES = 750_000
# Language aliases only, not memorized image IDs, URLs, or answers.
NAMES = {
    'merkur': 'Mercury', 'venus': 'Venus', 'dunya': 'Earth', 'mars': 'Mars',
    'jupiter': 'Jupiter', 'saturn': 'Saturn', 'uranus': 'Uranus',
    'neptun': 'Neptune', 'pluton': 'Pluto', 'ay': 'Moon', 'gunes': 'Sun',
    'ceres': 'Ceres', 'eris': 'Eris', 'haumea': 'Haumea', 'makemake': 'Makemake',
    'andromeda galaksisi': 'Andromeda galaxy', 'samanyolu': 'Milky Way',
    'halley kuyruklu yildizi': 'Halley comet',
}

def norm(s):
    n = unicodedata.normalize('NFKD', str(s or '').casefold())
    n = ''.join(c for c in n if not unicodedata.combining(c)).replace('ı', 'i')
    return ' '.join(re.findall(r'[a-z0-9]+', n))

def public_alias(topic, verified_english=''):
    """Use an exact bilingual name, or a separately established public entity label."""
    key = norm(topic)
    if key in NAMES:
        return NAMES[key]
    for name in NAMES.values():
        if norm(name) == key:
            return name
    if isinstance(verified_english, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 .'-]{1,79}", verified_english):
        return verified_english
    return ''

_ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9_. -]{0,99}')
_PHOTO = re.compile(r'\b(?:image|images|photo|photograph|photographs|imaging|captured|observed|view|views|mosaic|telescope|spacecraft|surface|portrait|pictured|picture)\b')
_NON_PHOTO = re.compile(r'\b(?:artist|artwork|illustration|concept|rendering|animation|simulation|diagram|chart|infographic|poster|map|model|cartoon|logo|team|briefing|conference|launch|meeting|engineer|scientist|classroom|event|exhibition|stamp|toy)\b')

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def preview_url(value, nasa_id):
    if not isinstance(value, str) or not isinstance(nasa_id, str) or not _ID.fullmatch(nasa_id):
        return ''
    try:
        u = urlsplit(value)
        if u.scheme != 'https' or u.netloc != 'images-assets.nasa.gov' or u.query or u.fragment:
            return ''
        if not re.fullmatch(r'/image/'+re.escape(nasa_id)+'/'+re.escape(nasa_id)+r'(?i:~(?:thumb|small)\.(?:jpg|jpeg|png))', unquote(u.path)):
            return ''
        return value
    except (TypeError, ValueError):
        return ''

def candidates(payload, name):
    """Keep exact title matches, reject artwork/events and unsafe asset links."""
    if not isinstance(name, str) or not name.strip():
        return []
    if not isinstance(payload, dict):
        return []
    collection = payload.get('collection')
    if not isinstance(collection, dict) or not isinstance(collection.get('items'), list):
        return []
    target = norm(name)
    if not target:
        return []
    match = re.compile(r'(?<![a-z0-9])'+re.escape(target)+r'(?![a-z0-9])')
    result, ids = [], set()
    for item in collection['items'][:24]:
        if not isinstance(item, dict):
            continue
        data = item.get('data')
        links = item.get('links')
        if not isinstance(data, list) or not data or not isinstance(data[0], dict) or not isinstance(links, list):
            continue
        row = data[0]
        title, nasa_id = row.get('title'), row.get('nasa_id')
        if not isinstance(title, str) or not 2 <= len(title) <= 180 or not isinstance(nasa_id, str) or not _ID.fullmatch(nasa_id):
            continue
        if row.get('media_type') != 'image' or nasa_id in ids or not match.search(norm(title)):
            continue
        desc = row.get('description')
        desc = desc[:2400] if isinstance(desc, str) else ''
        title_norm, desc_norm = norm(title), norm(desc)
        if _NON_PHOTO.search(title_norm) or re.search(r'\b(?:artist.s (?:concept|impression)|illustration|computer.generated|simulated image)\b', desc_norm):
            continue
        if not _PHOTO.search(title_norm+' '+desc_norm):
            continue
        for link in links[:8]:
            if not isinstance(link, dict) or link.get('rel') != 'preview' or link.get('render') != 'image':
                continue
            url = preview_url(link.get('href'), nasa_id)
            if not url:
                continue
            ids.add(nasa_id)
            result.append({'url':url, 'name':title, 'source':'https://images.nasa.gov/details/'+quote(nasa_id,safe=''),
                           'provider':'NASA Image and Video Library', 'description':desc})
            break
    return result

def fetch_archive(name):
    url = API+'?'+urlencode({'title':name,'media_type':'image','page_size':24})
    req = Request(url, headers={'User-Agent':'EagleAI/1.0 (astronomy image research)','Accept':'application/json'})
    with build_opener(NoRedirect()).open(req, timeout=3.5) as r:
        if r.status != 200 or r.geturl() != url or r.headers.get_content_type() not in ('application/json','application/vnd.collection+json'):
            return None
        raw = r.read(MAX_BYTES+1)
        return json.loads(raw) if len(raw) <= MAX_BYTES else None

def verify_preview(url):
    # Only called for URL already tied to an official archive record.
    try:
        parts=unquote(urlsplit(url).path).split('/')
        if len(parts)!=4 or not preview_url(url,parts[2]):return False
    except (ValueError,TypeError):return False
    req = Request(url, headers={'User-Agent':'EagleAI/1.0 (astronomy preview)','Range':'bytes=0-31'})
    with build_opener(NoRedirect()).open(req, timeout=1.8) as r:
        if r.status not in (200,206) or r.geturl() != url:
            return False
        mime = r.headers.get_content_type()
        head = r.read(16)
        return ((mime == 'image/jpeg' and head.startswith(b'\xff\xd8\xff'))
                or (mime == 'image/png' and head.startswith(b'\x89PNG\r\n\x1a\n')))

def research(name, *, fetch=fetch_archive, verify=verify_preview, limit=2):
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 .'-]{1,79}",name):
        return []
    try:
        rows = candidates(fetch(name),name)
    except Exception:
        return []
    found = []
    # Keep the added network cost bounded even if all previews are broken.
    for row in rows[:3]:
        try:
            if verify(row['url']):
                found.append(row)
        except Exception:
            continue
        if len(found) >= max(1,min(2,int(limit))):
            break
    return found
