import { useState } from 'react'
import { ArrowDown, ArrowLeft, Calendar, Clock3, FileText, Plus, Search, ShoppingBag, Store, Users, Utensils } from 'lucide-react'
import { amount, channelClass, channels, euro, type Channel, type Product, type Table, type Ticket } from './data'
import { type Booking, type Metrics, type Pickup } from './odoo'

function TicketCard({title,ticket,table,onClick}:{title:string;ticket?:Ticket;table?:Table;onClick:()=>void}) {
  const order=table?.order
  return <button className={`table-card ${ticket?'ticket-card '+channelClass[ticket.channel]:'occupied'}`} onClick={onClick}>
    <span className="ticket-top"><span>{title}{ticket?.time&&<small>{ticket.time}</small>}</span><b>⋮</b></span>
    <span className="ticket-body"><em>{order?.employee??ticket?.status??(ticket?.channel===ticket?.name?'Laurent B.':ticket?.name)??'Commande Odoo'}</em>
      <span><Utensils size={13}/> {order?.covers||ticket?.covers||'—'} <FileText size={13}/> {order?.lines??ticket?.lines??'—'}</span>
      {table&&<span><Users size={13}/> {table.seats} places</span>}
    </span>
    <strong className="ticket-amount">{amount(order?.total??ticket?.total)}</strong>
  </button>
}
export function FloorView({tables,select}:{tables:Table[];select:(table:Table)=>void}) {
  const floors=[...new Set(tables.map(t=>t.floor))]
  const [picked,setPicked]=useState('')
  const [searching,setSearching]=useState(false)
  const [search,setSearch]=useState('')
  const floor=floors.includes(picked)?picked:floors[0]
  const visible=tables.filter(t=>(t.floor===floor)&&t.name.toLowerCase().includes(search.trim().toLowerCase()))
  return <div className="floor screen"><section className="floor-desk">
    <div className="floor-tabs"><button aria-label="Rechercher une table" onClick={()=>{setSearching(!searching);setSearch('')}}><Search size={21}/></button>{floors.map(f=><button className={floor===f?'active':''} key={f} onClick={()=>setPicked(f)}>{f}<small>{tables.filter(t=>t.floor===f).length} tables</small></button>)}</div>
    {searching&&<label className="floor-search">Table <input autoFocus value={search} onChange={e=>setSearch(e.target.value)}/></label>}
    {!visible.length&&<p className="note">Aucune table à afficher.</p>}
    <div className="table-grid">{visible.map(t=>t.order?<TicketCard key={t.id} title={`${t.name} ${t.order.name}`} table={t} onClick={()=>select(t)}/>:<button className="table-card free-table" key={t.id} onClick={()=>select(t)}><span className="disc"><Plus/></span><strong>{t.name}</strong><span><Users size={16}/> {t.seats}</span></button>)}</div>
  </section></div>
}
const stages=['received','accepted','preparing','ready','dispatched','delivered']
const statusLabel:Record<string,string>={received:'Reçu',accepted:'Accepté',preparing:'En préparation',ready:'Prêt',dispatched:'Remis / expédié',delivered:'Terminé'}
const sampleChannels:Partial<Record<Channel,string>>={'Uber Eats':'ubereats',Deliveroo:'deliveroo','Livraison resto':'other'}
export function CounterView({view,tickets,start,live,onFulfil}:{view:number;tickets:Ticket[];start:(channel:Channel,ticket?:Ticket)=>void;live:boolean;onFulfil:(channel:string,ident:string,status:string)=>Promise<void>}) {
  const [filter,setFilter]=useState<Channel|'Tous'>('Tous')
  const [reverse,setReverse]=useState(false)
  const [selectMode,setSelectMode]=useState(false)
  const [picked,setPicked]=useState<string[]>([])
  const [doing,setDoing]=useState(false)
  const [notice,setNotice]=useState('')
  async function fulfil(channel:string,ident:string,status:string) {
    if(doing)return
    setDoing(true);setNotice('')
    try{await onFulfil(channel,ident,status);setNotice(statusLabel[status])}
    catch(error){setNotice(error instanceof Error?error.message:'Action indisponible.')}
    finally{setDoing(false)}
  }
  function newTicket(channel:Channel) {
    const sample=sampleChannels[channel]
    if(live&&sample){void fulfil(sample,'smartco-test-'+crypto.randomUUID(),'received');return}
    start(channel)
  }
  const order:Channel[]=['Bar','Deliveroo','Uber Eats','À Emporter','Livraison resto']
  return <div className={`counter screen ${view===8?'counter-focus':''}`}>
    <aside className="counter-shortcuts">{channels.map(channel=><button key={channel} className={channelClass[channel]} onClick={()=>newTicket(channel)} disabled={doing} title={live&&sampleChannels[channel]?'Créer un ticket partenaire fictif':undefined}><Plus size={21}/><span>{channel}</span><small>{tickets.filter(t=>t.channel===channel).length}</small></button>)}
      <label>Filtre<select value={filter} onChange={e=>setFilter(e.target.value as Channel|'Tous')}><option>Tous</option>{channels.map(c=><option key={c}>{c}</option>)}</select></label>
    </aside>
    <section className="counter-desk"><header><h1>Commandes</h1><button aria-pressed={selectMode} onClick={()=>{setSelectMode(!selectMode);setPicked([])}}>{selectMode?`${picked.length} sélectionnés`:"Sélectionner"}</button><button onClick={()=>setReverse(!reverse)}>Par heure de préparation <ArrowDown size={15} className={reverse?'rotate':''}/></button></header>
      {live&&<p className="note">Les raccourcis de livraison créent des tickets fictifs de recette.</p>}{notice&&<p role="status" className="note">{notice}</p>}{order.filter(c=>filter==='Tous'||filter===c).map(c=>{
        const list=tickets.filter(t=>t.channel===c)
        const sorted=[...list].sort((a,b)=>reverse?b.time.localeCompare(a.time):a.time.localeCompare(b.time))
        return <section className="channel-section" key={c}><h2>{c}</h2>{!sorted.length&&<p className="muted note">Aucune commande</p>}<div className="channel-grid">{sorted.map(t=><div key={t.id} className={picked.includes(t.id)?'picked-ticket':''}>
          <TicketCard title={c} ticket={{...t,status:t.status?statusLabel[t.status]??t.status:undefined}} onClick={()=>selectMode?setPicked(current=>current.includes(t.id)?current.filter(id=>id!==t.id):[...current,t.id]):start(c,t)}/>
          {live&&t.fulfilment&&stages.includes(t.status??'')&&t.status!=='delivered'&&<button className="ticket-next" disabled={doing} onClick={()=>{
            const target=t.fulfilment!
            void fulfil(target.channel,target.id,stages[stages.indexOf(t.status!)+1])
          }}>{statusLabel[stages[stages.indexOf(t.status!)+1]]}</button>}
        </div>)}</div></section>
      })}
    </section></div>
}
type CustomerProps = {products:Product[];tables:Table[];bookings:Booking[];live:boolean;config:number;onBook:(id:number,covers:number,start:Date)=>Promise<string>}
export function ClickCollect({products,live,config,onCheckout,pickups}:Pick<CustomerProps,'products'|'live'|'config'>&{onCheckout:(cart:Record<number,number>)=>Promise<string>;pickups:Pickup[]}) {
  const [category,setCategory]=useState('')
  const [cart,setCart]=useState<Record<number,number>>({})
  const [receipt,setReceipt]=useState('')
  const [busy,setBusy]=useState(false)
  const sections=[...new Set(products.map(p=>p.category))]
  const shown=sections.includes(category)?category:sections.includes('Entrées')?'Entrées':sections[0]
  const itemCount=Object.values(cart).reduce((a,b)=>a+b,0)
  return <main className="client-screen"><header className="client-heading"><h1>Click &amp; Collect</h1><p>Commandez pour un retrait au restaurant.</p></header>
    <section className="phone"><header className="phone-title"><ArrowLeft size={17}/> <span>Carte du restaurant</span><ShoppingBag size={17}/></header>
      <nav className="phone-nav" aria-label="Catégories">{sections.map(c=><button className={c===shown?'active':''} onClick={()=>setCategory(c)} key={c}>{c}</button>)}</nav>
      <div className="phone-menu"><h2>{shown??'Carte'}</h2>{products.filter(p=>p.category===shown).map(p=><button className="menu-item" key={p.id} disabled={busy} onClick={()=>{setCart({...cart,[p.id]:(cart[p.id]??0)+1});setReceipt('')}}><span><strong>{p.name}</strong>{p.description&&<small>{p.description}</small>}<small>{euro(p.price)}</small></span>{p.photo?<img alt="" src={p.photo}/>:<Plus size={21}/>}</button>)}</div>
      {live&&<p className="note">Tarifs indicatifs, chiffrage définitif après prise en charge.</p>}
      {itemCount>0&&<div className="phone-basket"><span>{itemCount} article{itemCount===1?'':'s'}</span><button aria-label="Vider le panier" disabled={busy} onClick={()=>setCart({})}>Vider</button></div>}
      {receipt&&<p className="note" role="status">{receipt}</p>}
      <button className="phone-action" disabled={!itemCount||busy||(live&&!config)} onClick={async()=>{
        setBusy(true);setReceipt('')
        try {
          setReceipt(live?await onCheckout(cart):'Commande de retrait simulée.')
          setCart({})
        } catch(error) {setReceipt(error instanceof Error?error.message:'Impossible d’enregistrer le retrait.')}
        finally{setBusy(false)}
      }}>{live?'Enregistrer la demande de retrait':'Valider le retrait'}</button>
      {live&&pickups.length>0&&<div className="booking-queue"><h2>Suivi des retraits · équipe</h2>{pickups.map(item=><div key={item.id}>#{item.id} <strong>{statusLabel[item.status]??item.status}</strong></div>)}</div>}
    </section>
  </main>
}
export function Reservation({tables,bookings,live,onBook,onConfirm}:Omit<CustomerProps,'products'|'config'>&{onConfirm?:(id:number)=>Promise<string>}) {
  const [table,setTable]=useState(tables[0]?.id??0)
  const selected=tables.find(t=>t.id===table)??tables[0]
  const [result,setResult]=useState('')
  const [busy,setBusy]=useState(false)
  const [local,setLocal]=useState<{name:string;covers:number;start:Date}[]>([])
  return <main className="client-screen reservation"><header className="client-heading"><h1>Réservation en ligne</h1><p>Choisissez une table et un horaire.</p></header>
    <section className="phone"><div className="booking-banner">Réservez votre table</div><div className="booking-restaurant"><strong>SmartCo</strong><small>Restaurant pilote</small></div>
      <form className="reservation-form" onSubmit={async e=>{
        e.preventDefault(); if(!selected||busy)return
        const data=new FormData(e.currentTarget)
        const start=new Date(String(data.get('arrival'))),covers=Number(data.get('covers'))
        if(!Number.isFinite(start.getTime())||start<=new Date()) {setResult('Choisissez un horaire à venir.');return}
        setBusy(true);setResult('')
        try {
          if(live)setResult(await onBook(selected.id,covers,start))
          else {setLocal([...local,{name:selected.name,covers,start}]);setResult('Demande de réservation simulée.')}
        } catch(error) {setResult(error instanceof Error?error.message:'Impossible d’enregistrer la demande.')}
        finally{setBusy(false)}
      }}>
        <label><Calendar size={17}/> Date et heure<input type="datetime-local" name="arrival" required/></label>
        <label><Store size={17}/> Table<select value={selected?.id??0} onChange={e=>setTable(+e.target.value)}>{tables.map(t=><option key={t.id} value={t.id}>{t.name} · {t.seats} places</option>)}</select></label>
        <label><Users size={17}/> Couverts<input key={selected?.id} name="covers" type="number" min={1} max={selected?.seats??1} defaultValue={Math.min(2,selected?.seats??1)} required/></label>
        <button className="phone-action" disabled={busy||!selected}>Envoyer la demande</button>
      </form>
      {result&&<p className="note" role="status">{result}</p>}
      {(bookings.length>0||local.length>0)&&<div className="booking-queue"><h2>Demandes</h2>{bookings.map(b=><div key={b.id}>Table {tables.find(t=>t.id===b.table_id)?.name??b.table_id} · {b.covers} couverts<small>{new Date(b.start).toLocaleString('fr-FR')} · {b.status==='cancelled'?'Annulée':b.booking_id?'Confirmée':'En attente'}</small>{onConfirm&&!b.booking_id&&new Date(b.start)>new Date()&&<button disabled={busy} onClick={async()=>{setBusy(true);try{setResult(await onConfirm(b.id))}catch(error){setResult(error instanceof Error?error.message:'Confirmation indisponible.')}finally{setBusy(false)}}}>Confirmer dans Odoo</button>}</div>)}{local.map((b,i)=><div key={i}>Table {b.name} · {b.covers} couverts<small>{b.start.toLocaleString('fr-FR')} · Simulation</small></div>)}</div>}
    </section>
  </main>
}
const bars=[99,76,45,36,23,19,11,7]
export function Reporting({live,metrics}:{live:boolean;metrics:Metrics[]|null}) {
  const [visible,setVisible]=useState(true)
  return <div className="reporting screen"><section className="report-content">
    <header><strong>SmartCo</strong><h1>Pilotage</h1></header>
    <p className="report-period"><Clock3 size={15}/> Ventes des sept derniers jours {live?'· Odoo':'· Exemple de service'}</p>
    {live&&metrics===null?<p className="note">Les agrégats Odoo sont indisponibles ou partiels.</p>:
      live&&metrics?.length===0?<p className="note">Aucune vente clôturée sur la période.</p>:
      (live?metrics??[]:[{currency:'EUR',total:'86444.30',average:'26.20',count:1262}]).map(metric=><section className="report-stats" key={metric.currency}>
        <article><span>Chiffre d’affaires</span><strong>{amount(Math.round(Number(metric.total)*100))} {metric.currency}</strong></article>
        <article><span>Panier moyen</span><strong>{amount(Math.round(Number(metric.average)*100))} {metric.currency}</strong></article>
        <article><span>Commandes</span><strong>{metric.count.toLocaleString('fr-FR')}</strong></article>
      </section>)}
    {!live&&<section className="report-chart"><header><h2>Chiffre d’affaires des derniers services</h2><button aria-pressed={visible} onClick={()=>setVisible(!visible)}>{visible?'Masquer le graphique':'Afficher le graphique'}</button></header>{visible&&<div className="bar-plot" aria-label="Graphique de démonstration">{bars.map((v,i)=><span key={i} style={{height:v+'%',background:['#cfc956','#ce6cba','#366aaf','#56b7dd'][i%4]}}/>)}</div>}</section>}
  </section></div>
}
