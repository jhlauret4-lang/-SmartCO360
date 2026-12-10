import { useEffect, useState } from 'react'
import { ArrowRight, Check, CreditCard, Globe, Minus, Plus, Search, ShoppingBag, Star, Trash2 } from 'lucide-react'
import { money, product, products, tables, unique, type Channel, type Line, type Ticket } from './model'
type Props = { channel:Channel; table?:number; onSubmit:(ticket:Ticket)=>Promise<void> }
const favoritesKey = 'smartco-service-favorites'
function readFavorites(): string[] { try {return JSON.parse(localStorage.getItem(favoritesKey)??'[]')} catch {return []} }

export default function Order({channel, table, onSubmit}:Props) {
  const [language,setLanguage]=useState('fr')
  const [selected,setSelected]=useState(table??1)
  const [cart,setCart]=useState<Line[]>([])
  const [favorites,setFavorites]=useState(readFavorites)
  const [favoriteOnly,setFavoriteOnly]=useState(false)
  const [search,setSearch]=useState('')
  const [options,setOptions]=useState<Record<string,number>>({})
  const [receipt,setReceipt]=useState<Ticket>()
  const [showCheckout,setShowCheckout]=useState(false)
  const [paying,setPaying]=useState(false)
  const [failure,setFailure]=useState(false)
  const [retryId,setRetryId]=useState<string>()
  const publicOrder=channel!=='Serveur'
  const en=language==='en'
  const t=(fr:string, english:string)=>en?english:fr
  useEffect(()=>{if(table) setSelected(table)},[table])
  const total=cart.reduce((sum,line)=>sum+product(line.product).price*line.quantity,0)
  const count=cart.reduce((sum,line)=>sum+line.quantity,0)
  const display=products.filter(p=>(!favoriteOnly||favorites.includes(p.id))&&(en?p.en:p.fr).toLocaleLowerCase().includes(search.trim().toLocaleLowerCase()))
  function toggleFavorite(id:string) {
    const next=favorites.includes(id)?favorites.filter(f=>f!==id):[...favorites,id]
    setFavorites(next)
    try {localStorage.setItem(favoritesKey,JSON.stringify(next))} catch { /* session state */ }
  }
  const add=(id:string)=>{
    const option=product(id).options[options[id]]??''
    setCart(current=>{
      const existing=current.find(l=>l.product===id&&l.option===option)
      return existing?current.map(l=>l.id===existing.id?{...l,quantity:l.quantity+1}:l):[...current,{id:unique(),product:id,option,quantity:1,stage:'À préparer'}]
    })
    setReceipt(undefined)
  }
  function changeQuantity(id:string, delta:number) {
    setCart(current=>current.map(l=>l.id===id?{...l,quantity:l.quantity+delta}:l).filter(l=>l.quantity>0))
  }
  async function checkout() {
    if (!cart.length || paying) return
    setPaying(true)
    const id=retryId??unique().slice(0,6).toUpperCase()
    const ticket:Ticket={id,table:channel==='Borne'?undefined:selected,channel,at:Date.now(),lines:cart,paid:publicOrder}
    setRetryId(id)
    setFailure(false)
    try {
      await onSubmit(ticket)
      setReceipt(ticket)
      setRetryId(undefined)
      setCart([])
      setShowCheckout(false)
    } catch { setFailure(true) }
    finally { setPaying(false) }
  }
  return <>
    <div className="page-heading"><div><h1>{channel==='Serveur'?'Serveur mobile':channel==='Borne'?t('Borne de commande','Self-service kiosk'):t('Commander à table','Order at your table')}</h1><p>{channel==='Serveur'?'Préparez la commande et envoyez-la directement aux postes de cuisine.':t('Personnalisez votre commande à partir de la carte.','Explore the menu and customize your order.')}</p></div>
      {channel==='QR'&&<label className="language-control"><Globe size={17}/><select aria-label="Langue / Language" value={language} onChange={event=>setLanguage(event.target.value)}><option value="fr">Français</option><option value="en">English</option></select></label>}
    </div>
    <div className="order-tools">
      {channel==='Serveur'&&<label className="table-select">Table <select value={selected} onChange={e=>{setSelected(+e.target.value);setShowCheckout(false)}}>{tables.map(table=><option key={table.id} value={table.id}>Table {table.id}</option>)}</select></label>}
      {channel==='QR'&&<strong className="table-select">{t('Table','Table')} {selected}</strong>}
      {channel==='Serveur'&&<button className={favoriteOnly?'primary-button':'secondary-button'} aria-pressed={favoriteOnly} onClick={()=>setFavoriteOnly(!favoriteOnly)}><Star size={16}/> Favoris</button>}
      <label className="search-control"><Search size={16}/><input aria-label={t('Rechercher un plat','Find an item')} placeholder={t('Rechercher un plat','Find an item')} value={search} onChange={e=>setSearch(e.target.value)}/></label>
    </div>
    {receipt&&<div className="receipt" role="status"><Check size={21}/><div><strong>{t('Commande transmise en cuisine','Order sent to the kitchen')}</strong><p>{receipt.id} · {receipt.paid?t('Paiement simulé accepté','Simulated payment accepted'):t('Commande enregistrée','Order recorded')}</p></div></div>}
    <div className="order-layout">
      <section className="menu-grid" aria-label={t('Carte','Menu')}>{display.length===0&&<p className="panel empty">{t('Aucun plat trouvé.','No items found.')}</p>}{display.map(p=><article className="panel dish" key={p.id}>
        <div className="dish-photo" style={{backgroundImage:`url(/service/${p.id}.jpg)`}}>
          {channel==='Serveur'&&<button aria-label={`Favori : ${p.fr}`} aria-pressed={favorites.includes(p.id)} className="favorite-btn" onClick={()=>toggleFavorite(p.id)}><Star size={19} fill={favorites.includes(p.id)?'currentColor':'none'}/></button>}
        </div>
        <div className="dish-content"><h2>{en?p.en:p.fr}</h2><p>{en?p.descriptionEn:p.description}</p>
          <select aria-label={`${t('Option','Option')} · ${en?p.en:p.fr}`} value={options[p.id]??-1} onChange={e=>setOptions({...options,[p.id]:+e.target.value})}><option value={-1}>{t('Préparation standard','Standard preparation')}</option>{p.options.map((o,i)=><option key={o} value={i}>{en?p.optionsEn[i]:o}</option>)}</select>
          <div className="dish-bottom"><strong>{money(p.price,language)}</strong><button className="primary-button" disabled={paying||failure} onClick={()=>add(p.id)} aria-label={`${t('Ajouter','Add')} ${en?p.en:p.fr}`}><Plus size={17}/> {t('Ajouter','Add')}</button></div>
        </div>
      </article>)}</section>
      <section id="order-basket" className="panel basket"><header className="panel-head"><div className="row"><ShoppingBag size={18}/><h2>{t('Commande','Order')}</h2></div><span className="count-pill">{count}</span></header>
      {cart.length===0?<p className="empty">{t('Votre panier est vide.','Your basket is empty.')}</p>:<div className="basket-lines">{cart.map(l=>{
        const p=product(l.product), i=(p.options as readonly string[]).indexOf(l.option)
        return <div className="basket-line" key={l.id}><div><strong>{en?p.en:p.fr}</strong>{l.option&&<small>{en?p.optionsEn[i]:l.option}</small>}<span>{money(p.price*l.quantity,language)}</span></div><div className="qty"><button aria-label={t('Retirer une unité','Remove one')} disabled={paying||failure} onClick={()=>changeQuantity(l.id,-1)}>{l.quantity===1?<Trash2 size={15}/>:<Minus size={15}/>}</button>{l.quantity}<button aria-label={t('Ajouter une unité','Add one')} disabled={paying||failure} onClick={()=>changeQuantity(l.id,1)}><Plus size={15}/></button></div></div>
      })}</div>}
      <div className="basket-total"><strong>Total</strong><strong>{money(total,language)}</strong></div>
      {showCheckout&&publicOrder&&<p className="simulation-note"><CreditCard size={17}/> {t('Paiement de démonstration. Aucune carte ne sera demandée.','Demo payment. No card details will be requested.')}</p>}
      {failure&&<p role="alert" className="simulation-note">{t('Envoi non confirmé. Réessayez la même commande.','Order delivery unconfirmed. Retry the same order.')}</p>}
      <button className="primary-button basket-action"  type="button" disabled={!cart.length||paying} onClick={()=>publicOrder&&!showCheckout?setShowCheckout(true):void checkout()}>
        {publicOrder?(showCheckout?t('Simuler le paiement','Simulate payment'):t('Continuer vers le paiement','Continue to payment')):'Envoyer en cuisine'} <ArrowRight size={17}/>
      </button></section>
    </div>
    {!!count&&<a href="#order-basket" className="mobile-cart"><ShoppingBag size={18}/> {t('Voir la commande','View order')} · {count}<strong>{money(total,language)}</strong></a>}
  </>
}
