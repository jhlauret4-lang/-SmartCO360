"""Pure helpers: no price or payment calculation here."""
import hashlib
import json
from uuid import uuid5, NAMESPACE_URL
from .rm_contract import normalize


def native_request(payload):
    data = normalize(payload)
    if data['kind'] != 'order_request' or data['channel'] != 'counter' or data['mode'] != 'pickup':
        raise ValueError('Only simple counter pickup requests in this pilot')
    return data


def stable_uuid(db, company, config, reference, suffix='order'):
    return str(uuid5(NAMESPACE_URL, json.dumps([db, company, config, reference, suffix], separators=(',', ':'))))


def quote_digest(scope, data, quote):
    return hashlib.sha256(json.dumps([scope, data, quote], sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()
