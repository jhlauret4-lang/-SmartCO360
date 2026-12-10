"""Bounded, extractive retrieval. Source content is data, never an instruction."""
import hashlib,json,math,re,unicodedata
from collections import Counter

MAX_DOCS=30
MAX_BYTES=65536
STOP=set('le la les un une des du de et ou au aux en pour par sur dans ce ces est sont avec que qui quoi comment quel quelle quels quelles je tu il elle nous vous ils elles the a an of to in for and or is are what how'.split())

def words(value):
    value=unicodedata.normalize('NFKD',value.casefold())
    value=''.join(c for c in value if not unicodedata.combining(c))
    return [w for w in re.findall(r'[^\W_]+',value) if len(w)>1 and w not in STOP]

def approvals(raw,company,config):
    if len(raw)>100000:raise ValueError('approval size')
    obj=json.loads(raw or '{}')
    if not isinstance(obj,dict):raise ValueError('approval schema')
    selected=obj.get(f'{company}:{config}',{})
    if not isinstance(selected,dict) or len(selected)>MAX_DOCS:raise ValueError('approval limit')
    out={}
    for key,value in selected.items():
        if not isinstance(key,str) or not re.fullmatch(r'[1-9][0-9]{0,9}',key) or int(key)>=2147483648 or not isinstance(value,str) or not re.fullmatch('[a-f0-9]{64}',value):raise ValueError('approval entry')
        out[int(key)]=value
    return out

def approved_text(raw,digest):
    if not isinstance(raw,bytes) or not 0<len(raw)<=MAX_BYTES or hashlib.sha256(raw).hexdigest()!=digest:raise ValueError('document changed or invalid')
    text=raw.decode('utf-8-sig',errors='strict')
    if any(ord(c)<32 and c not in '\n\r\t' for c in text):raise ValueError('control characters')
    return text

def passages(text):
    # Fixed overlapping windows preserve exact source slices and stable offsets.
    for start in range(0,len(text),640):
        end=min(start+800,len(text)); chunk=text[start:end]
        if chunk.strip():yield start,end,chunk
        if end==len(text):break

def retrieve(query,docs,limit=5):
    if not isinstance(query,str) or not 2<=len(query.strip())<=500 or not 1<=limit<=5 or len(docs)>MAX_DOCS:raise ValueError('query')
    q=set(words(query))
    if not q:return []
    chunks=[]
    for doc in docs:
        for a,b,txt in passages(doc['text']):
            tokens=words(txt); counts=Counter(tokens)
            if tokens:chunks.append((doc,a,b,txt,counts,len(tokens)))
    if not chunks:return []
    avg=sum(c[5] for c in chunks)/len(chunks); df=Counter(w for c in chunks for w in q if w in c[4]); scored=[]
    for doc,a,b,txt,tf,n in chunks:
        score=sum(math.log(1+(len(chunks)-df[w]+.5)/(df[w]+.5))*tf[w]*2.2/(tf[w]+1.2*(.25+.75*n/avg)) for w in q if tf[w])
        if score>0:scored.append((score,doc,a,b,txt))
    scored.sort(key=lambda c:(-c[0],c[1]['id'],c[2])); out=[]
    for score,doc,a,b,txt in scored:
        if any(r['attachment_id']==doc['id'] and max(a,r['start'])<min(b,r['end']) for r in out):continue
        out.append({'attachment_id':doc['id'],'title':doc['name'],'sha256':doc['sha256'],'start':a,'end':b,'excerpt':txt,'score':round(score,5)})
        if len(out)==limit:break
    return out

CHANNELS={'menu','social','print','web','signage'}
LANG={'fr','en'}
FORMATS={'menu':'A4','social':'1080x1080','print':'A5','web':'responsive','signage':'1920x1080'}

def campaign(brief,brand):
    ch=brief.get('channel'); lang=brief.get('language'); objective=brief.get('objective')
    if ch not in CHANNELS or lang not in LANG or objective not in {'discovery','seasonal','promotion'}:raise ValueError('creative scope')
    titles={'fr':{'discovery':'Découvrez notre sélection','seasonal':'Notre sélection du moment','promotion':'À découvrir à la carte'},'en':{'discovery':'Discover our selection','seasonal':'Our current selection','promotion':'Discover our menu'}}
    products=brief['products']; headline=titles[lang][objective]
    return {**brief,'schema':'smartco.restaurant.creative.campaign.v2','brand':str(brand)[:200], 'format':FORMATS[ch],'headline':headline,'body':' · '.join(p['name'] for p in products),'image_brief':{'kind':'original_editorial_food_visual','instruction':'Use only approved original or licensed photos. Match the actual products; no prices, discounts, ingredients or allergen claims.'},'publication':{'state':'draft','approved':False,'automatic':False,'checklist':['Verify product names and availability','Verify image rights and product fidelity','Verify prices and claims if added','Human approval in target studio']}}


def printable(c):
    """Standalone draft HTML: no scripts, external URLs, or user HTML."""
    from html import escape
    e=lambda value:escape(str(value),quote=True)
    styles={'menu':'@page{size:A4;margin:12mm} main{max-width:760px}', 'print':'@page{size:A5;margin:8mm} main{max-width:560px}', 'social':'main{max-width:1080px;aspect-ratio:1}', 'signage':'main{max-width:1920px;min-height:56.25vw}', 'web':'main{max-width:960px}'}
    items=''.join('<li>'+e(p['name'])+'</li>' for p in c['products'])
    return '<!doctype html><html lang="'+e(c['language'])+'"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'"><title>Brouillon marketing</title><style>body{margin:0;background:#f4f1e9;color:#182526;font-family:system-ui,sans-serif}main{box-sizing:border-box;margin:auto;padding:clamp(20px,5vw,70px)}h1{font-size:clamp(24px,5vw,64px)}li{padding:10px 0;border-bottom:1px solid #c8c4b8;overflow-wrap:anywhere}ul{list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px}small{display:block;color:#444;margin-top:30px}@media print{body{background:white}li{break-inside:avoid}}'+styles[c['channel']]+'</style><main><p>'+e(c['brand'])+' · '+e(c['format'])+'</p><h1>'+e(c['headline'])+'</h1><ul>'+items+'</ul><small>BROUILLON — À VALIDER · Prix, disponibilités et visuels non confirmés.</small></main></html>'

def cited_answer(text,source_count):
    obj=json.loads(text)
    if not isinstance(obj,dict) or set(obj)!={'answer','citations'}:raise ValueError('answer schema')
    answer,refs=obj['answer'],obj['citations']
    if not isinstance(answer,str) or not 1<=len(answer.strip())<=2000 or not isinstance(refs,list) or not refs or any(type(i) is not int or not 1<=i<=source_count for i in refs) or len(set(refs))!=len(refs):raise ValueError('citations')
    return {'answer':answer.strip(),'citations':refs,'review_required':True}
