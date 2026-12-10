"""Pure ingress helpers. A message is not a confirmed order."""
import base64, hashlib, hmac, re


def valid_meta(raw, signature, secret):
    return bool(secret and isinstance(signature,str) and hmac.compare_digest(signature, 'sha256='+hmac.new(secret.encode(),raw,hashlib.sha256).hexdigest()))


def valid_basic(header,user,password):
    return bool(user and password and isinstance(header,str) and hmac.compare_digest(header,'Basic '+base64.b64encode(f'{user}:{password}'.encode()).decode()))


def reference(channel, external_id):
    if channel not in ('ivr','whatsapp') or not isinstance(external_id,str) or not 1<=len(external_id)<=512:
        raise ValueError('Invalid external reference')
    return channel+'-'+hashlib.sha256(external_id.encode()).hexdigest()


def clean_text(value):
    if not isinstance(value,str) or not 1<=len(value.strip())<=2000 or any(ord(c)<32 and c not in '\n\t\r' for c in value):
        raise ValueError('Invalid text')
    return value.strip()


def whatsapp_messages(payload, phone_id):
    if not phone_id or payload.get('object')!='whatsapp_business_account':raise ValueError('Wrong object')
    result=[]
    for entry in payload.get('entry',[]):
        for change in entry.get('changes',[]):
            if change.get('field')!='messages':continue
            v=change['value']
            if v.get('metadata',{}).get('phone_number_id')!=phone_id:raise ValueError('Wrong destination')
            for m in v.get('messages',[]):
                if m.get('type')!='text':continue
                result.append((reference('whatsapp',m['id']),clean_text(m['text']['body'])))
                if len(result)>50:raise ValueError('Batch too large')
    return result


def speech_message(payload, account_sid):
    if not account_sid or payload.get('account_sid')!=account_sid:raise ValueError('Wrong account')
    s=payload.get('speech',{})
    if payload.get('reason')!='speechDetected' or s.get('is_final') is not True:raise ValueError('Final speech required')
    a=s['alternatives'][0]
    conf=a.get('confidence')
    if type(conf) not in (int,float) or not .75<=conf<=1:raise ValueError('Low confidence')
    return reference('ivr',payload['call_sid']),clean_text(a['transcript'])


def native_route(path, config_id):
    if not isinstance(path,str) or not re.fullmatch(r'/pos-self/'+str(int(config_id))+r'(?:\?[^\s#<>]*)?',path):raise ValueError('Unexpected native route')
    return path
