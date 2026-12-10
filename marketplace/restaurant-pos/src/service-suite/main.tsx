import { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { ArrowDownToLine, ArrowLeft, ArrowUpRight, CalendarDays, ChefHat, ChevronRight, CircleHelp, LayoutGrid, Link2, Monitor, QrCode, Smartphone, UtensilsCrossed } from 'lucide-react'
import QRCode from 'qrcode'
import Floor from './Floor'
import Kitchen from './Kitchen'
import Order from './Order'
import { load, save, tables, unique, type Service, type Ticket } from './model'
import './service.css'

const views = [
  { id: 'salle', label: 'Plan de salle', code: 'UX46', icon: LayoutGrid },
  { id: 'cuisine', label: 'Cuisine', code: 'UX47', icon: ChefHat },
  { id: 'serveur', label: 'Serveur mobile', code: 'UX48', icon: Smartphone },
  { id: 'borne', label: 'Borne de commande', code: 'UX49', icon: Monitor },
  { id: 'qr', label: 'Commande à table', code: 'UX50', icon: QrCode },
] as const
type View = typeof views[number]['id']
const currentView = (): View => views.find(v=>v.id===window.location.hash.slice(1))?.id??'salle'
const params = new URLSearchParams(location.search)
const qrTable = tables.find(t=>t.id===Number(params.get('table')))?.id
const roomKey = 'smartco-service-room-v1'
const requestedRoom = params.get('room') ?? ''
const ownRoom = () => {
  const saved = localStorage.getItem(roomKey)
  if (saved && /^[a-f0-9]{32}$/.test(saved)) return saved
  const room = unique().replaceAll('-', '')
  localStorage.setItem(roomKey, room)
  return room
}
const customer = params.get('client')==='1' && qrTable!==undefined

function QrSetup({room}: {room: string}) {
  const [table,setTable]=useState(1)
  const [code,setCode]=useState('')
  const [copied,setCopied]=useState(false)
  const url = new URL('/service.html',location.origin)
  url.searchParams.set('client','1')
  url.searchParams.set('table',String(table))
  url.searchParams.set('room',room)
  const link=url.href
  useEffect(()=>{
    let active=true
    QRCode.toDataURL(link,{width:440,margin:2,color:{dark:'#17392d',light:'#ffffff'}}).then(data=>{if(active)setCode(data)}).catch(()=>{if(active)setCode('')})
    return ()=>{active=false}
  },[link])
  return <>
    <div className="page-heading"><div><h1>Commande à table</h1><p>Un QR code par table pour ouvrir la carte depuis un smartphone.</p></div></div>
    <div className="qr-layout">
      <section className="panel qr-settings"><div className="panel-head"><div className="row"><QrCode size={18}/><h2>QR code de la table</h2></div></div>
        <div className="qr-settings-content"><label>Table<select aria-label="Table" value={table} onChange={event=>{setTable(+event.target.value); setCopied(false)}}>{tables.map(t=><option key={t.id} value={t.id}>Table {t.id} · {t.zone}</option>)}</select></label>
          <p>Le client choisit sa langue, compose sa commande et peut simuler le paiement. Les tickets de démonstration sont transmis à la cuisine de cet aperçu, même depuis un autre navigateur autorisé.</p>
          <div className="row actions"><a className="primary-button" href={link} target="_blank" rel="noreferrer">Ouvrir la carte client <ArrowUpRight size={17}/></a><button type="button" className="secondary-button" onClick={async()=>{try{await navigator.clipboard.writeText(link);setCopied(true)}catch{setCopied(false)}}}><Link2 size={16}/> {copied?'Lien copié':'Copier le lien'}</button></div>
          <input className="qr-link" aria-label="Lien de la table" value={link} readOnly onFocus={e=>e.target.select()}/>
        </div>
      </section>
      <section className="panel qr-print"><div className="qr-brand"><UtensilsCrossed size={21}/><strong>Le service</strong></div><h2>Table {table}</h2>{code&&<img src={code} alt={`QR code pour commander à la table ${table}`}/>}<p>Scannez pour commander</p>
        {code&&<a className="secondary-button" href={code} download={`smartco-table-${table}.png`}><ArrowDownToLine size={17}/> Télécharger le QR code</a>}
      </section>
    </div>
  </>
}

function App() {
  const [service,setService]=useState(load)
  const [room]=useState(()=>customer ? requestedRoom : ownRoom())
  const [view,setView]=useState(currentView)
  const [now,setNow]=useState(Date.now)
  const [orderTable,setOrderTable]=useState<number>()
  const [help,setHelp]=useState(false)
  useEffect(()=>{
    const onHash=()=>setView(currentView())
    const onStore=()=>setService(load())
    const timer=window.setInterval(()=>setNow(Date.now()),15_000)
    addEventListener('hashchange',onHash)
    addEventListener('storage',onStore)
    return ()=>{removeEventListener('hashchange',onHash);removeEventListener('storage',onStore);clearInterval(timer)}
  },[])
  useEffect(()=>{
    if (customer) return
    const controller = new AbortController()
    async function receive() {
      try {
        const response = await fetch(`/demo/qr/${room}`,{signal:controller.signal})
        if (!response.ok) return
        const remote = await response.json() as Ticket[]
        const current = load()
        const incoming = remote.filter(ticket=>!current.tickets.some(local=>local.id===ticket.id))
        if (incoming.length) {
          const revised = {...current,tickets:[...current.tickets,...incoming]}
          save(revised)
          setService(revised)
        }
      } catch { /* the next poll can recover */ }
    }
    void receive()
    const timer=window.setInterval(receive,2000)
    return ()=>{clearInterval(timer);controller.abort()}
  },[room])
  function update(change:(state:Service)=>Service) {
    const next=change(load())
    save(next)
    setService(next)
  }
  async function submit(ticket:Ticket) {
    if (customer) {
      if (!/^[a-f0-9]{32}$/.test(room)) throw new Error('Invalid QR room')
      const response=await fetch(`/demo/qr/${room}`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(ticket)})
      if (!response.ok) throw new Error('Ticket not accepted')
      return
    }
    update(current=>({...current,tickets:[...current.tickets,ticket]}))
  }
  function switchView(next:View) {setView(next);location.hash=next;window.scrollTo(0,0)}
  if (customer) return <div className="service-app customer-shell"><header className="customer-bar"><div className="logo-mark"><UtensilsCrossed size={19}/></div><strong>Le service</strong><span className="demo-badge"><i/> Démonstration</span></header><main className="workspace"><Order channel="QR" table={qrTable} onSubmit={submit}/></main></div>
  return <div className="service-app">
    <aside className="sidebar">
      <a className="brand" href="#salle" onClick={()=>switchView('salle')}><span className="logo-mark"><UtensilsCrossed size={19}/></span><span><strong>Le service</strong><small>SmartCo Restaurant OS</small></span></a>
      <nav aria-label="Navigation du service"><div className="nav-label">OPÉRATIONS</div>{views.map(({id,label,icon:Icon},i)=><div key={id}>{i===3&&<div className="nav-label customer-label">CÔTÉ CLIENT</div>}<a href={`#${id}`} aria-current={view===id?'page':undefined} className={view===id?'nav-link is-active':'nav-link'} onClick={e=>{e.preventDefault();switchView(id)}}><Icon size={18}/><span>{label}</span>{view===id&&<ChevronRight className="nav-arrow" size={14}/>}</a></div>)}</nav>
      <div className="sidebar-footer"><button className="nav-link" onClick={()=>setHelp(!help)} aria-expanded={help}><CircleHelp size={18}/><span>À propos de la démo</span></button><a className="nav-link" href="/"><ArrowLeft size={17}/><span>Retour à SmartCo</span></a></div>
    </aside>
    <div className="service-main"><header className="topbar"><div className="breadcrumb">Exploitation <ChevronRight size={14}/> <strong>{views.find(v=>v.id===view)?.label}</strong></div><div className="top-right"><span className="date"><CalendarDays size={16}/>{new Date(now).toLocaleDateString('fr-FR',{day:'numeric',month:'long'})}</span><span className="demo-badge"><i/> Démonstration</span></div></header>
      <main className="workspace">
        {help&&<div className="simulation-note help" role="status">Données de démonstration conservées dans ce navigateur. Les commandes QR sont relayées par le serveur de démonstration. Odoo et les paiements réels sont désactivés.</div>}
        {view==='salle'&&<Floor service={service} now={now} onUpdate={update} openOrder={id=>{setOrderTable(id);switchView('serveur')}}/>}
        {view==='cuisine'&&<Kitchen service={service} now={now} onUpdate={update}/>}
        {view==='serveur'&&<Order key="serveur" channel="Serveur" table={orderTable} onSubmit={submit}/>}
        {view==='borne'&&<Order key="borne" channel="Borne" onSubmit={submit}/>}
        {view==='qr'&&<QrSetup room={room}/>}
      </main>
    </div>
  </div>
}

createRoot(document.getElementById('root')!).render(<App/>)
