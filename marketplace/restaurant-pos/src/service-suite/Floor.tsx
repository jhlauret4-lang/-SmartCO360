import { useState } from 'react'
import { AlertTriangle, ArrowDownRight, ArrowUpRight, CalendarDays, ChevronDown, Clock3, LayoutGrid, Plus, RotateCw, Users, X } from 'lucide-react'
import { bookingOverlaps, minutes, tables, time, unique, type Booking, type Service, type Zone } from './model'

const statuses = ['Libre', 'Occupée', 'Réservée', 'À libérer'] as const
const classFor = ['free', 'busy', 'reserved', 'late']
const positions = [[17, 26], [50, 26], [83, 26], [17, 72], [50, 72], [83, 72]]
type Props = { service: Service; now: number; onUpdate: (update: (state: Service) => Service) => void; openOrder: (id: number) => void }

export default function Floor({service, now, onUpdate, openOrder}: Props) {
  const [zone, setZone] = useState<Zone>('Salle principale')
  const [offset, setOffset] = useState(0)
  const [selected, setSelected] = useState<number>()
  const [form, setForm] = useState(false)
  const [error, setError] = useState('')
  const [tableValue, setTableValue] = useState(1)
  const at = now + offset * 60_000
  const bookings = service.bookings.filter(b => !b.seated && b.start + b.duration * 60_000 > now).sort((a,b) => a.start-b.start)
  const stateAt = (id: number) => {
    const seatedAt = service.seated[id]
    if (seatedAt && (!offset || at < seatedAt + 75 * 60_000)) return minutes(at - seatedAt) >= 60 ? 3 : 1
    return bookings.some(b => b.table === id && bookingOverlaps(b, at, at + (offset ? 1 : 30 * 60_000))) ? 2 : 0
  }
  const alertCount = Object.values(service.seated).filter(seated => minutes(now - seated) >= 60).length
  const selectedTable = tables.find(t => t.id === selected)
  const activeBooking = bookings.find(b => b.table === selected)
  const list = tables.filter(table => table.zone === zone)
  const forecast = tables.filter(t => stateAt(t.id) !== 0).length
  const turns = Object.values(service.turns).reduce((a,b) => a+b, 0)
  const formTable = tables.find(t => t.id === tableValue)!
  function newBooking(table?: number) {
    setTableValue(table ?? 1)
    setError('')
    setForm(true)
  }
  function seat(id: number, booking?: Booking) {
    onUpdate(s => ({
      ...s, seated: {...s.seated, [id]: now},
      bookings: booking ? s.bookings.map(b => b.id === booking.id ? {...b, seated:true} : b) : s.bookings,
    }))
  }
  function release(id: number) {
    onUpdate(s => {
      const seated = {...s.seated}
      delete seated[id]
      return {...s, seated, turns: {...s.turns, [id]:(s.turns[id] ?? 0)+1}}
    })
  }
  const stats = [
    { label: 'Tables occupées', value: Object.keys(service.seated).length, detail: '/ 9 tables', icon: Users, tint:'green' },
    { label: 'Réservations à venir', value: bookings.length, detail: `${bookings.reduce((n,b)=>n+b.size,0)} couverts attendus`, icon: CalendarDays, tint:'purple' },
    { label: 'Rotations terminées', value: turns, detail: 'Depuis le début du service', icon: RotateCw, tint:'blue' },
    { label: 'Alertes de service', value: alertCount, detail: 'Occupation de 60 min ou plus', icon: AlertTriangle, tint:'orange' },
  ]
  return <>
    <div className="page-heading"><div><h1>Plan de salle intelligent</h1><p>Suivez l’occupation et préparez les prochaines arrivées.</p></div><button className="primary-button" onClick={()=>newBooking()}><Plus size={17}/> Nouvelle réservation</button></div>
    <div className="stats-grid">{stats.map(({label,value,detail,icon:Icon,tint}) => <article className="stat" key={label}>
      <div className={'stat-icon '+tint}><Icon size={18}/></div><p>{label}</p><div className="stat-value">{value}<span>{detail}</span></div>
    </article>)}</div>
    <div className="floor-columns">
      <section className="panel map-panel">
        <header className="panel-head"><div className="row"><LayoutGrid size={18}/><h2>Plan du restaurant</h2></div><span className="small-quiet">{list.length} tables · {list.reduce((n,t)=>n+t.size,0)} places</span></header>
        <div className="map-tools"><div className="segments" aria-label="Zone">{(['Salle principale','Terrasse'] as const).map(item=><button type="button" aria-pressed={item===zone} className={item===zone?'active':''} key={item} onClick={()=>{setZone(item);setSelected(undefined)}}>{item}</button>)}</div>
          <label className="select-time"><Clock3 size={15}/><select aria-label="Horizon de prévision" value={offset} onChange={e=>{setOffset(+e.target.value); setSelected(undefined)}}><option value="0">Maintenant</option><option value="30">Dans 30 min</option><option value="60">Dans 1 h</option><option value="90">Dans 1 h 30</option></select><ChevronDown size={14}/></label>
        </div>
        {offset > 0 && <p className="forecast-note">Prévision à {time(at)} · {forecast}/9 tables attendues. Durée estimée de 75 min pour les tables déjà occupées.</p>}
        <div className={`floor-plan ${zone==='Terrasse'?'terrace':''}`}>
          <div className="floor-caption">{zone.toUpperCase()}</div><div className="wall-south">ENTRÉE</div>
          <div className="floor-path" aria-hidden="true"/>
          {list.map((table,index)=>{
            const state = stateAt(table.id)
            const [left,top] = positions[index]
            return <button aria-pressed={selected===table.id} aria-label={`Table ${table.id}, ${statuses[state]}, ${table.size} places`} key={table.id} onClick={()=>setSelected(selected===table.id?undefined:table.id)} className={`table-node ${classFor[state]} ${table.size===2?'round':''}`} style={{left:`${left}%`,top:`${top}%`}}>
              <span className="chair c1"/><span className="chair c2"/>{table.size>2&&<><span className="chair c3"/><span className="chair c4"/></>}
              <strong>T{String(table.id).padStart(2,'0')}</strong><span>{table.size} places</span>
            </button>
          })}
        </div>
        <div className="legend">{statuses.map((status,i)=><span key={status}><i className={classFor[i]}/>{status}</span>)}</div>
        {selectedTable && <div className="table-details"><div><strong>Table {selectedTable.id}</strong><p>{statuses[stateAt(selectedTable.id)]} · {selectedTable.size} places{service.seated[selectedTable.id]&&!offset?` · ${minutes(now-service.seated[selectedTable.id])} min`:''}</p></div>
          {!offset && <div className="row actions">{service.seated[selectedTable.id] ? <><button onClick={()=>openOrder(selectedTable.id)}>Commander</button><button onClick={()=>release(selectedTable.id)}>Libérer</button></> : <><button onClick={()=>newBooking(selectedTable.id)}>Réserver</button><button onClick={()=>seat(selectedTable.id,activeBooking && activeBooking.start<=now+30*60_000?activeBooking:undefined)}>Installer</button></>}</div>}
        </div>}
      </section>
      <section className="panel bookings">
        <header className="panel-head"><div className="row"><CalendarDays size={18}/><h2>Réservations</h2></div><span className="count-pill">{bookings.length}</span></header>
        <div className="booking-list">{!bookings.length && <p className="empty">Aucune arrivée prévue.</p>}{bookings.map(b=><button className="booking" key={b.id} onClick={()=>{setZone(tables.find(t=>t.id===b.table)!.zone);setOffset(0);setSelected(b.table)}}>
          <span className="booking-time">{time(b.start)}</span><span className="booking-person"><strong>{b.name}</strong><small>{b.size} couverts · Table {b.table}</small></span><ArrowUpRight size={15}/></button>)}</div>
        <button className="subtle-button" onClick={()=>newBooking()}><Plus size={15}/> Ajouter une réservation</button>
        <div className="service-alert"><AlertTriangle size={17}/><div><strong>{alertCount ? `${alertCount} table${alertCount>1?'s':''} à surveiller` : 'Service dans les temps'}</strong><p>{alertCount ? 'Vérifiez où en sont les tables occupées depuis 60 min.' : 'Aucune table ne dépasse la durée de suivi.'}</p></div></div>
      </section>
    </div>
    <section className="panel rotation"><header className="panel-head"><div className="row"><RotateCw size={18}/><h2>Rotation des tables</h2></div><span className="small-quiet">Service en cours</span></header>
      <div className="rotation-items">{tables.filter(t=>service.seated[t.id]||service.turns[t.id]).map(t=><div key={t.id}><span>Table {t.id}</span><strong>{service.turns[t.id]??0} rotation{service.turns[t.id]===1?'':'s'}</strong><small>{service.seated[t.id]?`Occupée depuis ${minutes(now-service.seated[t.id])} min`:'Disponible selon réservations'}</small><ArrowDownRight size={16}/></div>)}</div>
    </section>
    {form && <div className="dialog-backdrop" onClick={()=>setForm(false)}><section role="dialog" aria-modal="true" aria-labelledby="book-title" className="dialog" onClick={e=>e.stopPropagation()}>
      <header className="panel-head"><h2 id="book-title">Nouvelle réservation</h2><button className="icon-btn" aria-label="Fermer" onClick={()=>setForm(false)}><X size={20}/></button></header>
      <form className="booking-form" onSubmit={e=>{
        e.preventDefault()
        const data = new FormData(e.currentTarget)
        const start = Date.parse(String(data.get('start')))
        const duration = Number(data.get('duration'))
        const name = String(data.get('name')).trim()
        if (!name || !Number.isFinite(start) || start < now - 60_000) {setError('Indiquez un nom et un horaire à venir.'); return}
        if (service.bookings.some(b=>b.table===tableValue && bookingOverlaps(b,start,start+duration*60_000))) {setError('Cette table est déjà réservée sur ce créneau.'); return}
        onUpdate(s=>({...s,bookings:[...s.bookings,{id:unique(),name,table:tableValue,start,duration,size:Number(data.get('size'))}]}))
        setForm(false)
      }}>
        <label>Nom<input name="name" required maxLength={70} autoFocus placeholder="Nom de la réservation"/></label>
        <label>Table<select value={tableValue} onChange={e=>setTableValue(+e.target.value)}>{tables.map(t=><option key={t.id} value={t.id}>Table {t.id} · {t.size} places</option>)}</select></label>
        <label>Couverts<input type="number" key={tableValue} name="size" min={1} max={formTable.size} defaultValue={Math.min(2,formTable.size)} required/></label>
        <label>Arrivée<input type="datetime-local" name="start" defaultValue={new Date(now+30*60_000-new Date(now).getTimezoneOffset()*60_000).toISOString().slice(0,16)} required/></label>
        <label>Durée<select name="duration" defaultValue={75}>{[30,60,75,90,120].map(d=><option key={d} value={d}>{d} min</option>)}</select></label>
        {error && <p className="error" role="alert">{error}</p>}
        <button className="primary-button" type="submit">Enregistrer la réservation</button>
      </form>
    </section></div>}
  </>
}
