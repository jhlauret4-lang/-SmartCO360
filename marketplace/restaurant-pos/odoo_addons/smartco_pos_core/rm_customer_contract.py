"""Pure public portal contract; no prices, payment data or table identifiers."""
import re, secrets, hmac, hashlib
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import urlsplit


def color(value):
    return value.lower() if isinstance(value,str) and re.fullmatch(r'#[0-9a-fA-F]{6}',value) else '#ffdb45'


def publication_ids(value):
    if not isinstance(value,str) or not re.fullmatch(r'[1-9][0-9]*(?:,[1-9][0-9]*)*',value):raise ValueError('Explicit public product allowlist required')
    ids=list(dict.fromkeys(int(v) for v in value.split(',')))
    if len(ids)>500 or max(ids)>2147483647:raise ValueError('Catalog limit')
    return ids


def token(secret, scope, now):
    if len(secret)<32:raise ValueError('Secret too short')
    ref='web-'+secrets.token_hex(16); expiry=int(now.timestamp())+1800
    message=f'{ref}.{expiry}'; sig=hmac.new(secret.encode(),f'{scope}:{message}'.encode(),hashlib.sha256).hexdigest()
    return f'{message}.{sig}'


def verify_token(value,secret,scope,now):
    if len(secret)<32 or not isinstance(value,str) or not re.fullmatch(r'web-[a-f0-9]{32}\.[0-9]{1,12}\.[a-f0-9]{64}',value):raise ValueError('Invalid token')
    ref,expires,sig=value.split('.'); expiry=int(expires); ts=int(now.timestamp())
    if not ts<=expiry<=ts+1800:raise ValueError('Expired or invalid token')
    expected=hmac.new(secret.encode(),f'{scope}:{ref}.{expires}'.encode(),hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig,expected):raise ValueError('Invalid token')
    return ref


def valid_origin(value,configured):
    if not isinstance(value,str) or not isinstance(configured,str) or value!=configured:return False
    p=urlsplit(configured)
    return p.scheme=='https' and bool(p.hostname) and not p.username and not p.password and not p.path and not p.query and not p.fragment


def reservation(data,now,zone):
    if not isinstance(data,dict) or set(data)!={'day','time','covers','contact','confirmed'} or data['confirmed'] is not True:raise ValueError('Invalid request')
    if type(data['covers']) is not int or not 1<=data['covers']<=12:raise ValueError('Invalid covers')
    if not isinstance(data['day'],str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',data['day']) or not isinstance(data['time'],str) or not re.fullmatch(r'\d{2}:\d{2}',data['time']):raise ValueError('Invalid date')
    local=datetime.fromisoformat(data['day']+'T'+data['time']); tz=ZoneInfo(zone)
    a=local.replace(tzinfo=tz,fold=0); b=local.replace(tzinfo=tz,fold=1)
    if a.utcoffset()!=b.utcoffset():raise ValueError('Ambiguous/nonexistent local time')
    start=a.astimezone(timezone.utc)
    if not now<start<=now+timedelta(days=90):raise ValueError('Date outside window')
    contact=data['contact']
    if not isinstance(contact,str) or not 3<=len(contact.strip())<=120 or any(ord(c)<32 for c in contact):raise ValueError('Invalid contact')
    contact=contact.strip()
    if not (re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',contact) or (re.fullmatch(r'\+?[0-9 ()-]{7,24}',contact) and 7<=sum(ch.isdigit() for ch in contact)<=15)):raise ValueError('Email or phone required')
    return {'start':start.isoformat(),'local':local.isoformat(timespec='minutes'),'zone':zone,'covers':data['covers'],'contact':contact}


def public_native_link(mode,service,path,config_id,enabled):
    # Never publish a table/order identifier, kiosk access token or generic table-service token.
    if not enabled:return None
    if mode=='consultation' and path==f'/pos-self/{config_id}':return path
    if mode=='mobile' and service=='counter' and isinstance(path,str) and re.fullmatch(r'/pos-self/'+str(int(config_id))+r'\?access_token=[A-Za-z0-9_-]+',path):return path
    return None
