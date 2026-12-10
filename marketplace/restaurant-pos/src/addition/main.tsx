import { useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { ChevronLeft, ChevronRight, Database, ExternalLink, Plus, RefreshCw } from 'lucide-react'
import { amount, demoLines, demoProducts, demoTables, demoTickets, models, references, type Channel, type Line, type Product, type Table, type Ticket } from './data'
import { configs, fetchLive, submitBooking, submitOrder, readDeskOrder, saveDesk, quoteDesk, kitchenDesk, payDesk, checkBooking, confirmBooking, stepFulfilment, type Config, type LiveData, type NativeOrder, type KitchenTicket, type Quote } from './odoo'
import { OrderDesk, PaymentDesk } from './OrderDesk'
import { ClickCollect, CounterView, FloorView, Reporting, Reservation } from './Views'
import { Operations, ServiceReport } from './Operations'
import { NavigationRail } from './NavigationRail'
import { Kitchen } from './Kitchen'
import './addition.css'

const empty:LiveData={products:[],tables:[],tickets:[],orders:[],bookings:[],metrics:null,prep:null,bookingEnabled:false,pickups:[],unavailable:[]}
const getView=()=>Math.min(19,Math.max(1,Math.trunc(Number(location.hash.slice(1)))||1))
const key = ()=>globalThis.crypto?.randomUUID?.()??Math.random().toString(36).slice(2)
const login='/web/login?redirect=%2Faddition.html%3Fmode%3Dodoo'
const errorText=(error:unknown)=>error instanceof Error?error.message:'La demande a échoué.'
const orderViews=[1,9,11,12,13,19]
const workspaceViews=[...references.map((label,index)=>index===9?'Mes commandes':label),'Intendance','Réglages','Comptabilité','Cuisine','Réglages cuisine','Commande par suites (capture 10)']

function App() {
  const [view,setView]=useState(getView)
  const [live,setLive]=useState(new URLSearchParams(location.search).get('mode')==='odoo')
  const [available,setAvailable]=useState<Config[]>([])
  const [config,setConfig]=useState(0)
  const [data,setData]=useState(empty)
  const [reload,setReload]=useState(0)
  const [loading,setLoading]=useState(false)
  const [busy,setBusy]=useState(false)
  const [message,setMessage]=useState('')
  const [native,setNative]=useState<NativeOrder>()
  const [quote,setQuote]=useState<Quote>()
  const [kitchenTicket,setKitchenTicket]=useState<KitchenTicket>()
  const [covers,setCovers]=useState(1)
  const [locked,setLocked]=useState(false)
  const [lines,setLines]=useState<Line[]>(()=>live?[]:demoLines(view))
  const [table,setTable]=useState<Table>()
  const [counter,setCounter]=useState<Channel>()
  const [fromOrders,setFromOrders]=useState(false)
  const [course,setCourse]=useState(0)
  const [fired,setFired]=useState<number[]>([])
  const request=useRef<{fingerprint:string;reference:string}|undefined>(undefined)

  const products=live?data.products:demoProducts
  const tables=live?data.tables:demoTables
  const tickets=live?data.tickets:demoTickets
  const title=native?.name??(table?`Table ${table.name} · ${table.floor}`:counter??(view===9?'Bar #56':view===1||view===3?'COMMANDE n°1':'Étage 202'))
  const actor=live?(native?.operator??'Session Odoo'):'Jean-Seb I.'
  const dirty=Boolean(native&&(covers!==native.covers||lines.length!==native.lines.length||
    lines.some(line=>!native.lines.some(saved=>saved.id===line.key&&saved.product===line.product.id
      &&saved.qty===line.quantity&&saved.note===(line.detail??'')&&saved.course===line.course
      &&saved.discount===(line.discount??0)))))


  function reset(next:number,demo:boolean,preset=true) {
    request.current=undefined
    setNative(undefined);setQuote(undefined);setKitchenTicket(undefined);setCovers(1)
    setLines(demo&&preset?demoLines(next):[])
    setTable(undefined);setCounter(undefined);setFromOrders(false);setCourse(0);setFired([])
  }
  function navigate(next:number) {
    if(busy)return
    location.hash=String(next)
    setView(next);setMessage('')
    window.scrollTo(0,0)
  }
  function reference(next:number) {
    if(busy)return
    reset(next,!live)
    navigate(next)
  }
  useEffect(()=>{
    function changed(){setView(getView())}
    addEventListener('hashchange',changed)
    return ()=>removeEventListener('hashchange',changed)
  },[])
  useEffect(()=>{
    if(!live)return
    const controller=new AbortController()
    setLoading(true)
    configs(controller.signal).then(result=>{
      if(controller.signal.aborted)return
      setAvailable(result.rows)
      if(result.truncated)setMessage('Liste des établissements partielle.')
      else if(!result.rows.length)setMessage('Aucun établissement Odoo accessible.')
      setConfig(current=>result.rows.some(c=>c.id===current)?current:result.rows[0]?.id??0)
    }).catch(error=>{if(!controller.signal.aborted){setConfig(0);setAvailable([]);setMessage(errorText(error))}})
      .finally(()=>{if(!controller.signal.aborted)setLoading(false)})
    return ()=>controller.abort()
  },[live,reload])
  useEffect(()=>{
    if(!live||!config)return
    const controller=new AbortController()
    setLoading(true)
    fetchLive(config,controller.signal).then(result=>{
      if(controller.signal.aborted)return
      setData(result)
    }).finally(()=>{if(!controller.signal.aborted)setLoading(false)})
    return ()=>controller.abort()
  },[live,config,reload])

  function setMode(next:boolean) {
    if(next===live||busy)return
    const url=new URL(location.href)
    if(next)url.searchParams.set('mode','odoo')
    else url.searchParams.delete('mode')
    history.replaceState(null,'',url)
    reset(view,!next);setMessage('');setData(empty);setLive(next)
  }
  function add(product:Product) {
    if(busy||locked||(native&&(native.paid>0||native.state!=='draft')))return
    setQuote(undefined)
    setLines(current=>{
      const match=current.find(l=>l.product.id===product.id&&l.course===course&&!l.sent)
      return match?current.map(l=>l.key===match.key?{...l,quantity:l.quantity+1,total:undefined}:l):[...current,{key:key(),product,quantity:1,course}]
    })
  }
  function remove(id:string) {
    if(!busy&&!locked&&(!native||(native.state==='draft'&&!native.paid))) {setQuote(undefined);setLines(current=>current.flatMap(l=>l.key!==id?[l]:l.quantity>1?[{...l,quantity:l.quantity-1,total:undefined}]:[]))}
  }
  function applyOrder(order:NativeOrder) {
    setNative(order)
    setCovers(order.covers||1)
    setQuote({currency:order.currency,total:order.total,tax:order.tax})
    setLines(order.lines.map(line=>({
      key:line.id, product:{id:line.product,name:line.name,category:'Commande Odoo',color:'#8fc2b0',price:Math.round(line.unit*100)},
      quantity:line.qty, course:line.course, sent:line.sent, detail:line.note, discount:line.discount,total:Math.round(line.total*100),
    })))
  }
  async function openOrder(id:number) {
    setBusy(true)
    try {applyOrder(await readDeskOrder(config,id))}
    catch(error) {setMessage(errorText(error))}
    finally {setBusy(false)}
  }
  function orderFromList(id?:number, selected?:Table) {
    if(busy||locked)return
    reset(1,!live,Boolean(selected?.order))
    setTable(selected)
    setFromOrders(true)
    navigate(1)
    if(live&&id!==undefined)void openOrder(id)
  }
  function orderForTable(selected:Table) {
    if(busy||locked)return
    reset(1,!live,Boolean(selected.order))
    setTable(selected)
    navigate(1)
    if(live&&selected.order?.id)void openOrder(selected.order.id)
    if(live&&selected.order&&!selected.order.id)setMessage('Plusieurs commandes ouvertes. Sélectionnez le ticket dans Odoo.')
  }
  function orderForChannel(channel:Channel,ticket?:Ticket) {
    if(busy||locked)return
    const next=channel==='Bar'?9:1
    if(live&&ticket&&!ticket.orderId) {
      setMessage(`Ticket Odoo · ${ticket.name} · ${ticket.status??'Lecture seule'}.`)
      return
    }
    reset(next,!live,Boolean(ticket));setCounter(channel);navigate(next)
    if(live&&ticket?.orderId)void openOrder(ticket.orderId)
  }
  async function runDesk(action:'quote'|'save'|'send'|'fire'|'duplicate') {
    if(busy||locked||!config)return
    if(!lines.length&&action!=='duplicate')return
    setBusy(true);setMessage('')
    try {
      if(action==='quote'){setQuote(await quoteDesk(config,lines));return}
      if(action==='save'||(action==='send'&&!native)) {
        const fingerprint=JSON.stringify(['pos',config,table?.id,covers,lines])
        if(request.current?.fingerprint!==fingerprint)request.current={fingerprint,reference:key()}
        const saved=await saveDesk(config,lines,request.current.reference,table?.id??native?.table??undefined,covers,native)
        request.current=undefined
        applyOrder(saved);setReload(r=>r+1)
        if(action==='save'){setMessage(`Brouillon Odoo ${saved.name} enregistré.`);return}
        const result=await kitchenDesk(config,saved,'send',0,key())
        applyOrder(result.order);setKitchenTicket(result.ticket);setMessage('Commande transmise en cuisine dans Odoo.')
        return
      }
      if(!native)throw new Error('Ouvrez une commande Odoo depuis le plan ou le comptoir.')
      if(action==='send'&&dirty)throw new Error('Enregistrez le brouillon avant l’envoi.')
      const result=await kitchenDesk(config,native,action,action==='fire'?Math.max(1,course):0,key())
      applyOrder(result.order);setKitchenTicket(result.ticket);setReload(r=>r+1)
      if(action==='fire')setFired(values=>values.includes(result.ticket.course)?values:[...values,result.ticket.course])
      setMessage(action==='duplicate'?'Duplicata journalisé dans Odoo.':action==='fire'?'Suite lancée dans Odoo.':'Commande transmise en cuisine dans Odoo.')
    }catch(error){setMessage(errorText(error))}
    finally{setBusy(false)}
  }
  async function send() {
    if(live){await runDesk('send');return}
    if(!lines.some(line=>!line.sent)||busy)return
    setLines(lines.map(line=>({...line,sent:true})))
    setMessage('Ticket envoyé en simulation.')
  }
  async function pay(amount:number) {
    if(!native||busy||locked||!config)return
    if(dirty){setMessage('Enregistrez le brouillon avant le règlement.');return}
    setBusy(true)
    try {
      const fingerprint=JSON.stringify(['pay',native.id,native.revision,amount])
      if(request.current?.fingerprint!==fingerprint)request.current={fingerprint,reference:key()}
      const result=await payDesk(config,native,amount,request.current.reference)
      request.current=undefined
      applyOrder(result);setReload(r=>r+1)
      setMessage(result.state==='paid'?'Commande soldée en recette Odoo.':'Règlement de test enregistré dans Odoo.')
    }catch(error){setMessage(errorText(error))}
    finally{setBusy(false)}
  }
  async function collect(cart:Record<number, number>) {
    if(!config)throw new Error('Sélectionnez un établissement Odoo.')
    const fingerprint=JSON.stringify(['collect',config,cart])
    if(request.current?.fingerprint!==fingerprint)request.current={fingerprint,reference:'ref-'+key()}
    const pending=products.flatMap(product=>cart[product.id]?[{product,quantity:cart[product.id],course:0,key:String(product.id)}]:[])
    const result=await submitOrder(config,pending,request.current.reference,undefined,'web')
    request.current=undefined
    setReload(r=>r+1)
    return `Demande de retrait Odoo #${result.request_id} enregistrée pour revue.`
  }
  async function fulfil(channel:string,ident:string,status:string) {
    if(!config||busy||locked)throw new Error('Choisissez un établissement disponible.')
    setBusy(true)
    try{
      await stepFulfilment(config,channel,ident,status,key())
      setReload(r=>r+1)
    }finally{setBusy(false)}
  }
  async function book(tableId:number,covers:number,start:Date) {
    if(!config)throw new Error('Sélectionnez un établissement Odoo.')
    const fingerprint=JSON.stringify([tableId,covers,start.toISOString(),config])
    if(request.current?.fingerprint!==fingerprint)request.current={fingerprint,reference:'ref-'+key()}
    if(data.bookingEnabled){
      const available=await checkBooking(config,tableId,covers,start)
      if(!available.capacity_ok||available.calendar_conflict)throw new Error('Table indisponible sur ce créneau.')
    }
    const result=await submitBooking(config,request.current.reference,tableId,covers,start)
    setReload(r=>r+1)
    return `Demande Odoo #${result.request_id} reçue. Confirmation en attente.`
  }
  return <div className="addition-app">
    <header className="replica-toolbar">
      <a className="replica-brand" href="/">SmartCo</a>
      <div className="reference-picker"><button disabled={view===1||busy} aria-label="Capture précédente" onClick={()=>reference(view-1)}><ChevronLeft size={18}/></button>
        <select aria-label="Capture" value={view} disabled={busy} onChange={event=>reference(Number(event.target.value))}>{workspaceViews.map((r,i)=><option value={i+1} key={r}>{String(i+1).padStart(2,'0')} · {r}</option>)}</select>
        <button disabled={view===workspaceViews.length||busy} aria-label="Capture suivante" onClick={()=>reference(view+1)}><ChevronRight size={18}/></button>
      </div>
      <div className="mode-tools"><button aria-pressed={!live} disabled={busy} onClick={()=>setMode(false)}>Démonstration</button><button aria-pressed={live} disabled={busy} onClick={()=>setMode(true)}><Database size={15}/> Odoo 20</button></div>
      {live&&<div className="odoo-tools">
        {available.length>0&&<select aria-label="Établissement Odoo" value={config} disabled={busy} onChange={e=>{reset(view,false);setData(empty);setConfig(+e.target.value)}}>{available.map(c=><option key={c.id} value={c.id}>{c.name}</option>)}</select>}
        <button aria-label="Rafraîchir Odoo" disabled={loading||busy} onClick={()=>{setMessage('');setReload(r=>r+1)}}><RefreshCw size={16}/></button>
        <button disabled={busy||locked} onClick={()=>setLocked(true)}>Verrouiller</button>
        <a href={login} target="_blank" rel="noopener">Connexion Odoo <ExternalLink size={14}/></a>
      </div>}
    </header>
    {(message||loading||(live&&data.unavailable.length>0))&&<div className="replica-status" role="status">{message|| (loading?'Chargement Odoo…':`Indisponible : ${data.unavailable.join(', ')}.`)}</div>}
    <div className="replica-layout">
    <NavigationRail view={view===1&&fromOrders?10:view} go={navigate} live={live} disabled={busy||locked}/>
    <div className="replica-content">
    {locked?<main className="replica-stage"><section className="client-screen"><h1>Caisse verrouillée</h1><p className="note">Reconnectez-vous au compte de service pour reprendre.</p><a className="call-native" href={'/web/session/logout?redirect='+encodeURIComponent(login)} target="_blank" rel="noopener">Changer d’opérateur dans Odoo</a></section></main>:<main className="replica-stage">
      {view===2&&<FloorView tables={tables} select={orderForTable}/>}
      {view===3&&<PaymentDesk key={String(live)+config} title={title} actor={actor} lines={lines} live={live} config={config} selectView={navigate} native={native} busy={busy} onPay={amount=>void pay(amount)}/>}
      {view===4&&<ClickCollect key={String(live)+config} products={products} live={live} config={config} onCheckout={collect} pickups={data.pickups}/>}
      {view===5&&<Reservation key={String(live)+config} tables={tables} bookings={data.bookings} live={live} onBook={book} onConfirm={data.bookingEnabled?async id=>{
        const result=await confirmBooking(config,id)
        setReload(r=>r+1)
        return `Réservation confirmée dans Odoo (#${result.booking_id}).`
      }:undefined}/>}
      {view===6&&(live?<ServiceReport config={config} sites={available}/>:<Reporting live={false} metrics={null}/>)}
      {view>=14&&view<=16&&<Operations view={view} config={config} live={live} go={navigate}/>}
      {(view===7||view===8)&&<CounterView key={view} view={view} tickets={tickets} start={orderForChannel} live={live} onFulfil={fulfil}/>}
      {(view===17||view===18)&&<Kitchen key={view+'-'+live+'-'+config} settings={view===18} live={live} config={config} products={products} go={navigate}/>}
      {view===10&&<section className="my-orders">
        <header><h1>Mes commandes</h1><button type="button" disabled={busy||(live&&!config)} onClick={()=>orderFromList()}><Plus size={19}/> Nouvelle commande</button></header>
        {live ? (
          data.unavailable.includes('Commandes natives') ? <p>Les commandes Odoo sont indisponibles.</p> :
          data.orders.length ? <ul>{data.orders.map(order=>{
            const assigned=tables.find(table=>table.id===order.table)
            return <li key={order.id}><button type="button" disabled={busy} onClick={()=>orderFromList(order.id,assigned)}>
              <span><strong>{order.name}</strong><small>{assigned?`Table ${assigned.name} · ${assigned.floor}`:order.table?'En salle':'Sans table'}</small></span>
              <strong>{amount(Math.round(order.total*100))} {order.currency}</strong>
            </button></li>
          })}</ul> : <p>{loading?'Chargement des commandes…':'Aucune commande.'}</p>
        ) : <ul>{tables.filter(table=>table.order).map(table=><li key={table.id}><button type="button" onClick={()=>orderFromList(undefined,table)}>
          <span><strong>Commande {table.order?.name}</strong><small>Table {table.name} · {table.floor}</small></span>
          <strong>{amount(table.order?.total)}</strong>
        </button></li>)}</ul>}
      </section>}
      {orderViews.includes(view)&&<OrderDesk backView={fromOrders?10:2} key={view+'-'+live+'-'+config} view={view===19?10:view} title={title} actor={actor} products={products} lines={lines} course={course} setCourse={setCourse} add={add} remove={remove} selectView={navigate} onSend={()=>void send()} busy={busy} live={live} config={config} prep={data.prep} fired={fired} native={native} quote={quote} covers={covers} setCovers={value=>{setCovers(value);setQuote(undefined)}} maxCovers={table?.seats??99}
        kitchenTicket={kitchenTicket} onQuote={()=>void runDesk('quote')} onSave={()=>void runDesk('save')} onDuplicate={()=>void runDesk('duplicate')}
        edit={(key,detail,discount)=>{if(!busy&&(!native||(!native.paid&&native.state==='draft'))){setQuote(undefined);setLines(current=>current.map(line=>line.key===key&&!line.sent?{...line,detail,discount,total:undefined}:line))}}}
        onFire={()=>{
        if(live){void runDesk('fire');return}
        const target=Math.max(1,course)
        setFired(values=>values.includes(target)?values:[...values,target])
        setMessage(`Suite ${target} réclamée en simulation.`)
      }}/>}
    </main>}
    <footer className="mapping-foot"><Database size={15}/><span>{models[view===19?9:view-1]??(view>=17?'Préparation POS Odoo':undefined)??(view===14?"Inventaire et préparation Odoo":view===15?"Configuration et opérateurs Odoo":"Journaux et ventes Odoo")}</span>{live&&<small>Recette Odoo · aucun paiement externe</small>}</footer>
    </div>
    </div>
  </div>
}
createRoot(document.getElementById('root')!).render(<App/>)
