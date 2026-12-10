import { Check, ChefHat, Clock3, Utensils } from 'lucide-react'
import { useState } from 'react'
import { minutes, product, time, type Service, type Stage } from './model'
const stations = ['Tous les postes', 'Chaud', 'Froid', 'Desserts', 'Bar'] as const
const next: Partial<Record<Stage, Stage>> = { 'À préparer':'En préparation', 'En préparation':'Prêt' }

export default function Kitchen({service, now, onUpdate}: {service: Service; now:number; onUpdate:(update:(s:Service)=>Service)=>void}) {
  const [station,setStation] = useState<(typeof stations)[number]>('Tous les postes')
  const [history,setHistory] = useState(false)
  const tickets = service.tickets.filter(t=>!t.served).sort((a,b)=>a.at-b.at)
  const groups = new Map<string, typeof tickets>()
  for (const ticket of tickets) {
    const key = ticket.table ? `Table ${ticket.table}` : `Retrait · ${ticket.id}`
    groups.set(key,[...(groups.get(key)??[]),ticket])
  }
  const visible = [...groups].filter(([,group])=>station==='Tous les postes'||group.some(t=>t.lines.some(l=>product(l.product).station===station)))
  const targets = tickets.flatMap(t=>t.lines.filter(l=>l.stage!=='Prêt').map(l=>({l, t})))
  const late = targets.filter(({l,t})=>minutes(now-t.at)>=product(l.product).minutes)
  return <>
    <div className="page-heading"><div><h1>Cuisine intelligente</h1><p>Coordonnez les postes et envoyez chaque table au bon moment.</p></div><button className="secondary-button" onClick={()=>setHistory(!history)}>{history?'Voir la production':'Voir les commandes servies'}</button></div>
    <div className="kitchen-summary"><span><ChefHat size={17}/> {tickets.length} tickets ouverts</span><span className={late.length?'warning':''}><Clock3 size={17}/> {late.length} lignes en retard</span></div>
    {!history && <div className="segments kitchen-filters">{stations.map(s=><button key={s} aria-pressed={station===s} className={station===s?'active':''} onClick={()=>setStation(s)}>{s}</button>)}</div>}
    {history ? <section className="panel history">{service.tickets.filter(t=>t.served).length ? service.tickets.filter(t=>t.served).map(t=><div className="row" key={t.id}><Check size={18}/><strong>{t.table?`Table ${t.table}`:'Retrait'}</strong><span>Commande {t.id} · {time(t.at)} · {t.channel}</span></div>) : <p>Aucune commande servie.</p>}</section> :
      <div className="kitchen-grid">{visible.length===0&&<p className="empty panel">Aucun plat à ce poste.</p>}{visible.map(([label,group])=>{
        const lines=group.flatMap(ticket=>ticket.lines.map(line=>({ticket,line})))
        const ready=lines.filter(({line})=>line.stage==='Prêt').length
        const eta=Math.max(0,...lines.filter(({line})=>line.stage!=='Prêt').map(({line,ticket})=>product(line.product).minutes-minutes(now-ticket.at)))
        return <article className="panel kitchen-ticket" key={label}>
          <header className="panel-head"><div className="row"><Utensils size={17}/><h2>{label}</h2></div><span className="count-pill">{ready}/{lines.length} prêts</span></header>
          <div className="ticket-meta">{group.map(t=>t.channel).filter((value,i,all)=>all.indexOf(value)===i).join(' · ')} · {minutes(now-group[0].at)} min d’attente</div>
          <div className="ticket-lines">{lines.filter(({line})=>station==='Tous les postes'||product(line.product).station===station).map(({ticket,line})=>{
            const item=product(line.product)
            const elapsed=minutes(now-ticket.at)
            const target=next[line.stage]
            return <div className="ticket-line" key={line.id}><div><strong>{line.quantity} × {item.fr}</strong><small>{item.station} · {line.option||`objectif ${item.minutes} min`}</small></div>
            {target?<button className={elapsed>=item.minutes?'warning':'secondary-button'} onClick={()=>onUpdate(s=>({...s,tickets:s.tickets.map(t=>t.id===ticket.id?{...t,lines:t.lines.map(l=>l.id===line.id?{...l,stage:target}:l)}:t)}))}>{target==='Prêt'?'Marquer prêt':'Démarrer'}{elapsed>=item.minutes?' · Retard':''}</button>:<span className="ready-line"><Check size={15}/> Prêt</span>}</div>
          })}</div>
          <div className="ticket-footer"><span>{ready===lines.length?'Tous les postes sont prêts':eta>0?`Envoi groupé estimé dans ${eta} min`:'Envoi groupé en attente'}</span><button className="primary-button" disabled={ready!==lines.length} onClick={()=>onUpdate(s=>({...s,tickets:s.tickets.map(t=>group.some(g=>g.id===t.id)?{...t,served:true}:t)}))}>Servir {group[0].table?'la table':'la commande'}</button></div>
        </article>
      })}</div>}
  </>
}
