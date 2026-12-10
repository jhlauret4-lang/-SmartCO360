import { useState } from 'react'
import { Banknote, Calculator, ChefHat, CirclePlus, Coffee, CreditCard, Gift, LayoutGrid, Martini, Package, Pizza, Printer, Search, Send, Soup, Timer, Utensils, Wine, X } from 'lucide-react'
import { amount, euro, sum, type Line, type Product } from './data'
import { nativeUrl, queueDeskPrint, type LiveData, type NativeOrder, type Quote, type KitchenTicket } from './odoo'

const iconFor:Record<string,typeof Soup> = {Salades:Utensils,'Street food':ChefHat,Plats:Soup,Entrées:Utensils,Desserts:Pizza,Boissons:Coffee,Alcools:Martini,Vins:Wine}
export const courseLabel = (index:number)=>index===0?'Direct':'Suite '+index
type DeskProps = {
  view:number; backView?:2|10; title:string; actor:string; products:Product[]; lines:Line[]; course:number; setCourse:(index:number)=>void;
  add:(product:Product)=>void; remove:(key:string)=>void; selectView:(index:number)=>void;
  onSend:()=>void; busy:boolean; live:boolean; config:number; fired:number[]; onFire:()=>void;
  prep:LiveData['prep']; native?:NativeOrder; quote?:Quote; covers:number; maxCovers:number;
  setCovers:(value:number)=>void; kitchenTicket?:KitchenTicket; onQuote:()=>void; onSave:()=>void; onDuplicate:()=>void;
  edit:(key:string,detail:string,discount:number)=>void
}
export function Sidebar({title,actor,view,selectView,onActions,backView=2}:Pick<DeskProps,'title'|'actor'|'view'|'selectView'|'backView'> & {onActions:()=>void}) {
  return <aside className={`desk-sidebar ${view===3||view===9?'mint':'gold'}`}>
    <button className="disc close-disc" aria-label={backView===10?'Retour à Mes commandes':'Retour au plan de salle'} onClick={()=>selectView(backView)}><X/></button>
    <div className="desk-user"><small>Administrateur</small><span>{actor}</span></div>
    <strong>{title}</strong><div className="desk-pills"><span>Service</span><span>POS</span></div>
    <button className="desk-tool" onClick={onActions}>⚙ Action</button>
    <button className={`desk-tool ${view!==3&&view!==9?'selected':''}`} onClick={()=>selectView(1)}><ChefHat/>Commande</button>
    {view===9&&<button className="desk-tool selected" onClick={()=>selectView(9)}><Timer/>Express</button>}
    <button className={`desk-tool ${view===3?'selected':''}`} onClick={()=>selectView(3)}><Calculator/>Encaissement</button>
  </aside>
}

export function OrderDesk(props:DeskProps) {
  const {view,title,actor,products,lines,course,setCourse,add,remove,selectView,onSend,busy,live,config,fired,onFire,prep}=props
  const [searchOpen,setSearchOpen]=useState(false)
  const [search,setSearch]=useState('')
  const [category,setCategory]=useState('')
  const [actions,setActions]=useState(view===12)
  const [ticket,setTicket]=useState(view===11||view===13)
  const [sent,setSent]=useState(false)
  const [editing,setEditing]=useState<string>()
  const canEdit=!busy&&(!props.native||(!props.native.paid&&props.native.state==='draft'))
  const sections=[...new Set(products.map(p=>p.category))]
  const order=view===9?['Boissons','Alcools','Vins']:view===1?['Street food','Plats','Entrées','Salades']:['Salades','Street food','Plats','Entrées']
  const ordered=[...order.filter(x=>sections.includes(x)),...sections.filter(x=>!order.includes(x))]
  const display=products.filter(p=>p.name.toLowerCase().includes(search.trim().toLowerCase()))
  function actionSend() { onSend(); if(!live)setSent(true); setActions(false) }
  return <div className={`desk screen ${view===9?'express':''}`}>
    <Sidebar backView={props.backView} title={title} actor={actor} view={view} selectView={selectView} onActions={()=>setActions(!actions)}/>
    <section className="order-paper">
      <h1>{title}</h1>
      {live&&<div className="desk-inline"><label>Couverts <input aria-label="Couverts de la commande" type="number" min={1} max={props.maxCovers} value={props.covers} disabled={!canEdit} onChange={e=>props.setCovers(Number(e.target.value))}/></label>
        {props.quote&&<strong>{props.quote.total.toFixed(2)} {props.quote.currency} · TVA {props.quote.tax.toFixed(2)}</strong>}</div>}
      {view===9?<h2>Produits commandés</h2>:null}
      {!lines.length&&<p className="muted note">Touchez un produit pour l’ajouter.</p>}
      {(view===9?[0]:[0,1,2,...Array.from({length:Math.max(0,course-2,...lines.map(line=>line.course-2))},(_,i)=>i+3)]).map(no=><div className="course" key={no}>
        {view!==9&&<div className="course-head"><h2>{courseLabel(no)} {fired.includes(no)&&<small>Envoyée</small>}</h2><button className={course===no?'chosen':''} aria-pressed={course===no} onClick={()=>setCourse(no)}>Sélectionner</button></div>}
        <div className="course-items">{lines.filter(l=>l.course===no||view===9).map(l=><div className={`line-row ${l.sent?'sent':''}`} key={l.key}>
          <span>{l.quantity}×</span><span>{l.product.name}{l.detail&&<small>{l.detail}</small>}</span><span>{l.sent?<Soup size={15}/>:amount(l.total??(l.product.price===undefined?undefined:l.product.price*l.quantity))}</span>
          {!l.sent&&<><button type="button" disabled={!canEdit} aria-label={`Personnaliser ${l.product.name}`} onClick={()=>setEditing(editing===l.key?undefined:l.key)}>···</button>
            <button disabled={!canEdit} aria-label={`Retirer ${l.product.name}`} onClick={()=>remove(l.key)}><X size={13}/></button></>}
          {editing===l.key&&<form className="line-edit" onSubmit={e=>{e.preventDefault();const values=new FormData(e.currentTarget);props.edit(l.key,String(values.get('note')),Number(values.get('discount')));setEditing(undefined)}}>
            <label>Préparation<input name="note" maxLength={160} placeholder="Cuisson, sauce, accompagnement…" defaultValue={l.detail}/></label>
            <label>Remise (%)<input name="discount" type="number" min={0} max={100} defaultValue={l.discount??0}/></label>
            <button disabled={!canEdit}>Appliquer</button>
          </form>}
        </div>)}</div>
      </div>)}
      {view===9&&<div className="desk-inline"><button onClick={()=>setTicket(true)}><Printer size={15}/> Imprimer</button><button disabled={busy||!lines.length} onClick={actionSend}><Send size={15}/> Envoyer</button></div>}
      {sent&&<p className="muted note" role="status">Envoi simulé.</p>}
      {live&&<div className="desk-inline">
        <button disabled={!canEdit||!lines.length} onClick={props.onQuote}>Chiffrer avec Odoo</button>
        <button disabled={!canEdit||!lines.length} onClick={props.onSave}>Enregistrer le brouillon</button>
        <button disabled={busy||!lines.length||props.native?.state==='paid'} onClick={actionSend}><Send size={15}/> Envoyer en cuisine</button>{config>0&&<a href={nativeUrl(config)} target="_blank" rel="noopener">Ouvrir le POS Odoo</a>}</div>}
      {view===9&&<div className="express-pay"><div><span>Reste à payer</span><strong>{live?'—':euro(sum(lines))}</strong></div><div className="desk-inline"><button onClick={()=>selectView(3)}><CreditCard size={16}/> CB</button><button onClick={()=>selectView(3)}><Banknote size={16}/> Cash</button></div></div>}
    </section>
    <section className="catalog-panel" aria-label="Catalogue">
      {searchOpen&&<label className="catalog-search"><Search size={16}/><input autoFocus aria-label="Rechercher un produit" value={search} onChange={e=>setSearch(e.target.value)}/><button aria-label="Effacer la recherche" onClick={()=>{setSearch('');setSearchOpen(false)}}><X size={17}/></button></label>}
      {!display.length&&<p className="note">Aucun produit.</p>}
      {ordered.filter(c=>!category||category===c).map(name=>{
        const items=display.filter(p=>p.category===name)
        if(!items.length)return null
        const Icon=iconFor[name]??Package
        const tiles:(Product|null)[] = view!==9&&!search&&name==='Street food'&&items.length===7 ? [items[0],null,...items.slice(1,6),null,items[6]] : items
        return <section className="catalog-group" key={name}><h2><Icon size={17}/>{name}</h2><div className="tiles">{tiles.map((p,i)=>{
          if(!p) return <span className="product-placeholder" aria-hidden="true" key={'empty-'+i}/>
          const count=lines.filter(l=>l.product.id===p.id).reduce((n,l)=>n+l.quantity,0)
          return <button className="product-tile" disabled={!canEdit} key={p.id} style={{background:p.color}} onClick={()=>add(p)}><span>{p.name}</span><small>{amount(p.price)}</small>{!!count&&<b aria-label={`${count} dans la commande`}>{count}</b>}</button>
        })}</div></section>
      })}
    </section>
    <aside className="catalog-rail" aria-label="Familles de produits">
      <button aria-label="Rechercher" onClick={()=>{setCategory('');setSearchOpen(!searchOpen)}}><Search/></button>
      <button className={!category?'selected':''} onClick={()=>setCategory('')}><LayoutGrid/> MENUS</button>
      {ordered.map(name=>{const Icon=iconFor[name]??Package;return <button key={name} className={category===name?'selected':''} aria-pressed={category===name} onClick={()=>setCategory(category===name?'':name)}><Icon/>{name}</button>})}
      <button aria-label="Ajouter une suite" onClick={()=>setCourse(Math.max(2,course,...lines.map(l=>l.course))+1)}><CirclePlus/></button>
    </aside>
    <button className="quick-button" aria-label="Actions rapides" onClick={()=>setActions(!actions)}><span>●</span><span>●</span><span>●</span><span>●</span></button>
    {actions&&<div className="action-layer" role="dialog" aria-label="Actions rapides">
      <button className="action-backdrop" aria-label="Fermer les actions" onClick={()=>setActions(false)}/>
      <div className="action-tray">
        <button onClick={()=>{setTicket(true);setActions(false)}}><Printer/><span>Ticket</span></button>
        <button className="request-course" disabled={busy||(live&&!props.native)} onClick={()=>{onFire();setActions(false)}}><Soup/><span>Réclamer la suite {Math.max(1,course)}</span></button>
        <button disabled={busy||!lines.length} onClick={actionSend}><Send/><span>Envoyer</span></button>
      </div>
    </div>}
    {ticket&&<Receipt view={view} title={title} actor={actor} course={course} live={live} prep={prep} config={config} ticket={props.kitchenTicket} busy={busy} onDuplicate={props.native?props.onDuplicate:undefined} onClose={()=>setTicket(false)}/>}
  </div>
}
function Receipt({view,title,actor,course,live,prep,config,ticket,busy,onDuplicate,onClose}:{view:number;title:string;actor:string;course:number;live:boolean;prep:LiveData['prep'];config:number;ticket?:KitchenTicket;busy:boolean;onDuplicate?:()=>void;onClose:()=>void}) {
  const [printed,setPrinted]=useState(false)
  const [queueMessage,setQueueMessage]=useState('')
  const [queueing,setQueueing]=useState(false)
  const already=view===11||view===13
  return <div className="receipt-layer"><button className="receipt-shade" aria-label="Fermer le ticket" onClick={onClose}/><aside className="receipt-panel" role="dialog" aria-label="Prévisualisation du ticket">
    <header><button onClick={onClose}>Annuler</button><strong>Prévisualisation du ticket</strong></header>
    {live?<article className="thermal">
      <h2>{ticket?.action==='duplicate'?'DUPLICATA ODOO':'PRÉPARATION ODOO'}</h2>
      {onDuplicate&&<button disabled={busy} onClick={onDuplicate}>Créer le duplicata Odoo</button>}
      {ticket&&<section><strong>{ticket.order} · {ticket.table}</strong><p>{ticket.timestamp} UTC · {ticket.operator}</p>{ticket.lines.map((l,i)=><p key={i}>{l.qty} × {l.name}{l.note?' · '+l.note:''}</p>)}<button onClick={()=>window.print()}>Imprimer l’aperçu</button>{ticket.action==='duplicate'&&ticket.event_id&&<button disabled={queueing} onClick={async()=>{
        setQueueing(true);setQueueMessage('')
        try {
          const job=await queueDeskPrint(config,ticket.event_id!)
          setQueueMessage(`Duplicata #${job.job_id} mis en file Edge pour la recette.`)
        } catch(error) {setQueueMessage(error instanceof Error?error.message:'File Edge indisponible.')}
        finally{setQueueing(false)}
      }}>Mettre en file Edge</button>}{queueMessage&&<p role="status">{queueMessage}</p>}</section>}
      {!prep?<p>Projection indisponible.</p>:!prep.orders.rows.length&&!prep.courses.rows.length?<p>Aucun ticket ou suite en préparation.</p>:<>
        {prep.orders.rows.map(order=><section key={order.id}><h3>{order.pos_order_id[1]}</h3>
          {prep.lines.rows.filter(line=>line.prep_order_id[0]===order.id).map(line=><p key={line.id}>{line.net_quantity} × {line.product_id[1]}</p>)}</section>)}
        {prep.courses.rows.map(item=><p key={item.id}>{item.order_id[1]} · {item.name} · {item.fired?'Lancée':'En attente'}</p>)}
      </>}
      {config>0&&<a href={nativeUrl(config)} target="_blank" rel="noopener">Ouvrir la préparation dans le POS Odoo</a>}
    </article>:<>
    <button className="receipt-print" onClick={()=>{setPrinted(true);window.print()}}>Imprimer</button>
    <article className="thermal">
      <h2>{already?<>Déjà envoyé<br/>DUPLICATA</>:'APERÇU CUISINE'}</h2>
      <strong className="thermal-table">{title}<br/>2 couv</strong>
      <p>CUISINE · {new Date().toLocaleString('fr-FR',{dateStyle:'short',timeStyle:'short'})}</p>
      <h3>RÉCLAME SUITE {Math.max(1,course)}</h3>
      <p>Envoyé par {actor}</p>
      <small>Aperçu de démonstration</small>
    </article>
    {printed&&<p className="note" role="status">Aperçu transmis au navigateur.</p>}</>}
  </aside></div>
}

const methods=[{label:'Carte TR',Icon:CreditCard},{label:'CB',Icon:CreditCard},{label:'TR',Icon:Banknote},{label:'Avoir',Icon:Gift},{label:'Cash',Icon:Banknote},{label:'Chèque',Icon:CreditCard}]
export function PaymentDesk({title,actor,lines,live,config,selectView,native,busy,onPay}:{title:string;actor:string;lines:Line[];live:boolean;config:number;selectView:(n:number)=>void;native?:NativeOrder;busy:boolean;onPay:(amount:number)=>void}) {
  const [selected,setSelected]=useState<string[]>(lines.filter((_,i)=>[0,2,4].includes(i)).map(l=>l.key))
  const [paid,setPaid]=useState<{method:string;total:number;lines:Line[]}[]>([])
  const [custom,setCustom]=useState('')
  const [parts,setParts]=useState(1)
  const paidKeys=new Set(paid.flatMap(p=>p.lines.map(l=>l.key)))
  const open=lines.filter(l=>!paidKeys.has(l.key))
  const picked=open.filter(l=>selected.includes(l.key))
  const paidTotal=live?Math.round((native?.paid??0)*100):paid.reduce((n,p)=>n+p.total,0)
  const total=live?Math.round((native?.total??0)*100):sum(lines)
  const balance=Math.max(0,total-paidTotal)
  const enabled=!live||(native?.state==='draft'&&!busy)
  const target=custom!==''?Math.round(Number(custom)*100):Math.min(balance,Math.round((picked.length?sum(picked):balance)/parts))
  const payable=Number.isSafeInteger(target)&&target>0&&target<=balance
  return <div className="payment screen"><Sidebar title={title} actor={actor} view={3} selectView={selectView} onActions={()=>selectView(12)}/>
    <section className="payment-lines"><div className="payment-balance"><small>Reste<br/>à payer</small><strong>{live&&!native?'—':amount(balance)}</strong></div>
      <button className="portion" disabled={!enabled} onClick={()=>setParts(parts===4?1:parts+1)}>Une part de la commande ({parts===1?'1/1':'1/'+parts}) <span>{live&&!native?'—':amount(Math.round(balance/parts))}</span></button>
      <label className="custom">Montant libre <input disabled={!enabled} aria-label="Montant libre" type="number" min="0" step=".01" value={custom} onChange={e=>setCustom(e.target.value)}/><Calculator size={15}/></label>
      <h2>La commande</h2><div className="receipt-lines">{open.map(l=><button key={l.key} className={selected.includes(l.key)?'picked':''} onClick={()=>setSelected(selected.includes(l.key)?selected.filter(k=>k!==l.key):[...selected,l.key])} aria-pressed={selected.includes(l.key)}><span>{l.quantity}×</span><span>{l.product.name}</span><span>{amount(l.total??(l.product.price===undefined?undefined:l.product.price*l.quantity))}</span></button>)}</div>
      {!!paidKeys.size&&<><h2>Déjà payé</h2><div className="receipt-lines">{lines.filter(l=>paidKeys.has(l.key)).map(l=><div className="line-row" key={l.key}><span>{l.quantity}×</span><span>{l.product.name}</span></div>)}</div></>}
    </section>
    <section className="payment-wallet"><h2>LE CARNET</h2><div className="receipt-lines">{picked.map(l=><div className="line-row" key={l.key}><span>{l.quantity}×</span><span>{l.product.name}</span><span>{amount(l.total??(l.product.price===undefined?undefined:l.product.price*l.quantity))}</span></div>)}<div className="wallet-total">TOTAL<strong>{live&&!native?'—':amount(target)}</strong></div></div>
      <button className="portion" disabled={!enabled} onClick={()=>setParts(parts===4?1:parts+1)}>Diviser le total du carnet <span>+</span></button>
      <div className="pay-methods">{live?<button disabled={!enabled||!payable} onClick={()=>{onPay(target/100);setSelected([]);setCustom('');setParts(1)}}><CreditCard size={24}/> Règlement de test</button>:methods.map(({label,Icon})=><button key={label} disabled={live||!payable} onClick={()=>{
        const fullyPicked=custom===''&&parts===1&&(picked.length===0||sum(picked)===target)
        setPaid([...paid,{method:label,total:target,lines:fullyPicked?(picked.length?picked:open):[]}])
        setSelected([]);setCustom('');setParts(1)
      }}><Icon size={25}/>{label}</button>)}</div>
    </section>
    <section className="payment-ticket"><h2>LE TICKET</h2><div className="ticket-total"><small>Commande</small><strong>{live&&!native?'—':amount(total)}</strong><div>Réglé <b>{live&&!native?'—':amount(paidTotal)}</b></div></div>
      {live?(config>0?<a className="call-native" href={nativeUrl(config)} target="_blank" rel="noopener">Ouvrir le POS Odoo</a>:<p className="note">Sélectionnez un établissement Odoo.</p>):<p className="note">Encaissement simulé</p>}
      {!live&&payable&&<p className="payment-entry in-progress">En cours <b>{amount(target)}</b></p>}
      {live&&native?.payments.map(payment=><div className="payment-entry" key={payment.id}>{payment.name}<b>{amount(Math.round(payment.amount*100))}</b></div>)}
      {paid.map((entry,i)=><div className="payment-entry" key={i}>{entry.method}<b>{amount(entry.total)}</b></div>)}
    </section>
  </div>
}
