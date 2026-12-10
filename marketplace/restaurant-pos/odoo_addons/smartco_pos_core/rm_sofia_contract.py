"""RM09: deterministic evidence-first recommendations; no ERP writes or tool calls."""
from collections import Counter, defaultdict
from decimal import Decimal
from urllib.parse import urlsplit
import json, math

AGENTS = {
    'director': ('Directeur de restaurant', 'Restaurant Management'),
    'food': ('Food Cost et Menu Engineering', 'Restaurant Management'),
    'buyer': ('Achats et fournisseurs', 'Achats'),
    'planning': ('Planning et fréquentation', 'Personnel'),
    'reception': ('Accueil IVR et WhatsApp', 'Restaurant Management'),
    'marketing': ('Marketing et Creative Studio', 'CRM'),
    'accounting': ('Comptabilité et clôtures', 'Sessions'),
}

def count(value):
    if type(value) is not int or value < 0: raise ValueError('Invalid count')
    return value

def metric(key, label, value, unit=''):
    if type(value) not in (int,float) or not math.isfinite(value): raise ValueError('Invalid metric')
    return dict(key=key,label=label,value=value,unit=unit)

def advice(title, explanation, refs, severity='info'):
    return dict(title=title,explanation=explanation,evidence=refs,severity=severity,requires_human=True)

def result(agent, metrics, details, recommendations, limitations):
    if agent not in AGENTS: raise ValueError('Unknown agent')
    keys={m['key'] for m in metrics}
    if len(keys)!=len(metrics) or any(not set(r['evidence'])<=keys for r in recommendations): raise ValueError('Invalid evidence')
    return dict(agent=agent,title=AGENTS[agent][0],destination=AGENTS[agent][1],metrics=metrics,details=details,recommendations=recommendations,limitations=limitations,mode='rules',execution_enabled=False)

def director(orders, stale, pending):
    n=count(len(orders)); stale=count(stale); pending=count(pending)
    totals=defaultdict(Decimal)
    for r in orders:
        d=Decimal(str(r['total']))
        if not d.is_finite():raise ValueError('Invalid total')
        totals[r['currency']]+=d
    ms=[metric('orders','Commandes POS validées (retours inclus)',n),metric('drafts','Brouillons anciens',stale),metric('pending','Demandes non liées',pending)]
    rec=[]
    if stale:rec.append(advice('Traiter les brouillons anciens','Contrôler leur état dans le POS avant toute correction.',['drafts'],'attention'))
    if pending:rec.append(advice('Examiner la file omnicanale','Vérifier les demandes et leur éventuelle commande native.',['pending'],'attention'))
    if not rec:rec.append(advice('Poursuivre la revue quotidienne','Aucune exception de ces deux types dans le périmètre lu.',['drafts','pending']))
    return result('director',ms,[{'label':k,'value':str(v),'note':'Montant TTC signé'} for k,v in sorted(totals.items())],rec,['Pas de résultat net ni de comparaison comptable.','Brouillons de plus de 30 minutes et demandes non liées : état courant.'])

def food(rows, excluded):
    pending=count(excluded); n=count(len(rows)); low=sum(r['segment']=='Poids mort' for r in rows); puzzles=sum(r['segment']=='Puzzle' for r in rows)
    # Native menu engineering labels are retained, see RM07.
    work=sum(r['segment']=='Cheval de trait' for r in rows)
    ms=[metric('classified','Produits/devise classés',n),metric('incomplete','Produits à coût incomplet',pending),metric('low','Poids morts',low),metric('work','Chevaux de trait',work),metric('puzzles','Puzzles',puzzles)]
    rec=[]
    if pending:rec.append(advice('Compléter les coûts POS','Attendre le calcul natif ou contrôler les recettes avant toute conclusion.',['incomplete'],'attention'))
    if work:rec.append(advice('Revoir les coûts des plats populaires','Comparer nomenclatures et achats, sans modifier automatiquement les tarifs.',['work']))
    if low or puzzles:rec.append(advice('Revoir le positionnement de la carte','Tester la présentation des puzzles et analyser les poids morts avant décision.',['low','puzzles']))
    if not rec:rec.append(advice('Examiner les données disponibles','Ne pas déduire une marge globale de ce classement.',['classified']))
    return result('food',ms,[{'label':str(r['name']),'value':str(r['segment']),'note':str(r['currency'])} for r in rows[:30]],rec,['Ventes positives simples entièrement chiffrées ; combos et remboursements exclus.','Coût POS enregistré, non coût comptable réel.'])

def buyer(rows):
    need=[r for r in rows if Decimal(str(r['to_order']))>0]
    ms=[metric('rules','Règles de réapprovisionnement lues',len(rows)),metric('needs','Propositions positives',len(need))]
    rec=[advice('Contrôler les propositions Odoo','Vérifier unités, fournisseurs, délais, commandes existantes et quantités avant achat.',['needs'],'attention' if need else 'info')]
    return result('buyer',ms,[{'label':str(r['name']),'value':str(r['to_order'])+' '+str(r['uom']),'note':'Quantité proposée par Odoo'} for r in need[:30]],rec,['Emplacement source POS et descendants internes ; peut être partagé.','Aucun comparatif de prix fournisseur ni commande d’achat générée.'])

def planning(hours, days):
    days=count(days)
    if days==0:raise ValueError('Empty period')
    if any(type(h) is not int or not 0<=h<=23 for h in hours):raise ValueError('Invalid hour')
    c=Counter(hours); peak=max(c.values(),default=0)
    ms=[metric('orders','Commandes positives observées',len(hours)),metric('peak','Commandes sur l’heure UTC la plus chargée (cumul)',peak),metric('days','Jours UTC complets',days)]
    details=[{'label':f'{h:02d}:00 UTC','value':str(c[h]),'note':'Cumul historique'} for h in sorted(c,key=lambda h:(-c[h],h))[:8]]
    return result('planning',ms,details,[advice('Préparer la revue du planning','Comparer les heures chargées aux horaires locaux, aux couverts et au personnel avant modification du planning.',['peak','days'])],['Commandes ≠ clients ou couverts.','Historique UTC, non prévision et non prescription d’effectifs.'])

def reception(channels):
    ms=[metric(k,label,count(channels.get(k,0))) for k,label in [('ivr','Appels/demandes IVR à revoir'),('whatsapp','Messages WhatsApp à revoir'),('web','Demandes web à revoir')]]
    total=sum(m['value'] for m in ms)
    return result('reception',ms,[],[advice('Revoir la boîte de réception','Relire le message source dans Restaurant Management, vérifier catalogue et disponibilité, confirmer avec le client avant toute commande.',['ivr','whatsapp','web'],'attention' if total else 'info')],['Messages non revus sur la période ; aucun contenu client transmis à un LLM.','Pas de réponse, réservation ou commande automatique.'])

def marketing(products):
    n=len(products); ms=[metric('products','Produits positifs observés',n)]
    return result('marketing',ms,[{'label':str(r['name']),'value':str(r['qty']),'note':'Quantité vendue simple positive'} for r in products[:10]],[advice('Préparer un brief Creative Studio','Choisir les produits à mettre en avant après contrôle des marges, de la disponibilité et des droits visuels.',['products'])],['Pas de segmentation nominative ni d’envoi de campagne.','Export de brief uniquement ; connexion Creative Studio à qualifier.'])

def accounting(closed, without_move, closing):
    closed,without_move,closing=map(count,(closed,without_move,closing))
    if without_move>closed:raise ValueError('Invalid session count')
    ms=[metric('closed','Sessions clôturées observées',closed),metric('without_move','Sessions clôturées sans référence d’écriture',without_move),metric('closing','Sessions en contrôle de clôture',closing)]
    rec=[advice('Contrôler les clôtures dans Odoo','Examiner les écritures, journaux et rapprochements natifs ; une référence absente n’établit pas à elle seule une anomalie fiscale.',['without_move','closing'],'attention' if without_move or closing else 'info')]
    return result('accounting',ms,[],rec,['Lecture de références uniquement ; aucune preuve de conformité ni rapprochement bancaire.','Période basée sur date de clôture native ; contrôle de clôture : état courant.'])

def llm_payload(snapshot):
    """Only fixed agent title, fixed metric keys/labels and numbers. No names, IDs, free text, details or records."""
    agent=snapshot['agent']
    if agent not in AGENTS:raise ValueError('Unknown agent')
    # Build from the trusted snapshot server-side, never accept client-supplied metrics.
    metrics=[metric(m['key'],m['label'],m['value'],m['unit']) for m in snapshot['metrics']]
    return {'agent':AGENTS[agent][0],'metrics':metrics,'limits':snapshot['limitations']}

def endpoint(url):
    p=urlsplit(url)
    if p.scheme!='https' or not p.hostname or p.username or p.password or p.query or p.fragment or p.path.rstrip('/') not in ('','/v1'):
        raise ValueError('HTTPS LiteLLM base URL required (root or /v1)')
    return url.rstrip('/')+('/chat/completions' if p.path.rstrip('/')=='/v1' else '/v1/chat/completions')

def parse_completion(raw):
    if len(raw)>65536:raise ValueError('Response too large')
    obj=json.loads(raw); choice=obj['choices'][0]; msg=choice['message']; text=msg.get('content')
    if choice.get('finish_reason')!='stop' or msg.get('tool_calls') or msg.get('function_call') or not isinstance(text,str) or not text.strip() or len(text)>4000:
        raise ValueError('Unexpected completion')
    return text.strip()
