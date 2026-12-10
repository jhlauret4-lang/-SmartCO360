"""Replay technical events only. Inject a qualified authenticated transport; never replay payments."""
import json
ALLOWED=frozenset({'device.health','edge.diagnostic'})
def replay_technical(outbox,send):
    report={'acknowledged':0,'pending':0,'blocked':0}
    for key,body in outbox.pending():
        data=json.loads(body)
        if not isinstance(data,dict) or data.get('type') not in ALLOWED:
            report['blocked']+=1;continue
        try:
            ack=send(key,data)
            if not isinstance(ack,dict) or ack.get('id')!=key or ack.get('committed') is not True:
                report['pending']+=1;continue
            outbox.acknowledge(key);report['acknowledged']+=1
        except (OSError,TimeoutError):report['pending']+=1
    return report
