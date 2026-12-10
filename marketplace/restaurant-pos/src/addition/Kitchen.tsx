import { useEffect, useState } from 'react'
import { CakeSlice, Check, ChefHat, Flame, Martini, Plus, Settings2, Snowflake, TriangleAlert } from 'lucide-react'
import { fetchPreparation, readKitchenLayout, saveKitchenLayout, type KitchenLayout, type KitchenStation as Station, type Prep } from './odoo'
import type { Product } from './data'
import { KitchenEquipment, type EquipmentCounts } from './KitchenEquipment'

type Entry = { id:number; order:string; name:string; category?:string; quantity:number; at:number }
const defaults = [
  {id:'cold',name:'Froid',minutes:10,categories:['Salades','Entrées']},
  {id:'hot',name:'Chaud',minutes:15,categories:['Plats','Street food']},
  {id:'sweet',name:'Desserts',minutes:8,categories:['Desserts']},
  {id:'bar',name:'Bar',minutes:5,categories:['Boissons','Alcools','Vins']},
]
const stationIcons = {cold:Snowflake,hot:Flame,sweet:CakeSlice,bar:Martini}

function stored(key:string):{stations:Station[];equipment:EquipmentCounts} {
  try {
    const value=JSON.parse(localStorage.getItem(key)??'null')
    const rows=Array.isArray(value)?value:value?.stations
    const raw=value?.equipment
    const equipment:EquipmentCounts=Object.fromEntries(Array.isArray(raw)
      ?raw.filter((id:unknown)=>typeof id==='string').map(id=>[id,1])
      :raw&&typeof raw==='object'?Object.entries(raw).filter((entry):entry is [string,number]=>
        typeof entry[1]==='number'&&Number.isInteger(entry[1])&&entry[1]>0&&entry[1]<=999):[])
    const stations=Array.isArray(rows)?rows.filter((station):station is Station=>
      typeof station?.id==='string'&&typeof station.name==='string'&&Number.isInteger(station.minutes)
      &&station.minutes>=1&&station.minutes<=120&&Array.isArray(station.categories)
      &&station.categories.every((category:unknown)=>typeof category==='string')):[]
    return {stations,equipment}
  } catch {return {stations:[],equipment:{}}}
}

export function Kitchen({settings,live,config,products,go}:{settings:boolean;live:boolean;config:number;products:Product[];go:(view:number)=>void}) {
  const key='smartco.kitchen.layout.'+(live?config:'demo')
  const [{stations,equipment},setLayout]=useState<KitchenLayout>(()=>live?{stations:[],equipment:{}}:stored(key))
  const [revision,setRevision]=useState('')
  const [saving,setSaving]=useState(false)
  const [pickedEquipment,setPickedEquipment]=useState(equipment)
  const [equipmentZone,setEquipmentZone]=useState('')
  function changeEquipment(id:string,count:number){
    setPickedEquipment(current=>{
      const next={...current}
      if(count)next[id]=count
      else delete next[id]
      return next
    })
  }
  const [draft,setDraft]=useState(stations)
  const [activeIds,setActiveIds]=useState(()=>stations.map(station=>station.id))
  const activeDraft=draft.filter(station=>activeIds.includes(station.id))
  const [error,setError]=useState('')
  const [selected,setSelected]=useState('')
  const [prep,setPrep]=useState<Prep|null>(null)
  const [sync,setSync]=useState(0)
  const [old,setOld]=useState(false)
  const [now,setNow]=useState(Date.now)
  const [demoStart]=useState(Date.now)
  const categories=[...new Set([...products.map(product=>product.category),...draft.flatMap(station=>station.categories)])].sort()
  useEffect(()=>{
    if(!live||!config)return
    const controller=new AbortController()
    readKitchenLayout(config,controller.signal).then(result=>{
      if(controller.signal.aborted)return
      setLayout(result)
      setDraft(result.stations)
      setActiveIds(result.stations.map(station=>station.id))
      setPickedEquipment(result.equipment)
      setRevision(result.revision)
    }).catch(error=>{
      if(!controller.signal.aborted)setError(error instanceof Error?error.message:'Plan Odoo indisponible.')
    })
    return ()=>controller.abort()
  },[config,live])
  useEffect(()=>{
    if(settings||!live||!config)return
    const controller=new AbortController()
    let timer:number
    async function refresh(){
      try {
        const result=await fetchPreparation(config,controller.signal)
        if(controller.signal.aborted)return
        setPrep(result);setSync(Date.now());setOld(false)
      } catch {
        if(!controller.signal.aborted)setOld(true)
      } finally {
        if(!controller.signal.aborted)timer=window.setTimeout(refresh,10000)
      }
    }
    void refresh()
    return ()=>{controller.abort();window.clearTimeout(timer)}
  },[settings,live,config])
  useEffect(()=>{
    const timer=window.setInterval(()=>setNow(Date.now()),10000)
    return ()=>window.clearInterval(timer)
  },[])
  const prepOrders=new Map(prep?.orders.rows.map(order=>[order.id,order]))
  const entries:Entry[]=live?(prep?.lines.rows??[]).flatMap(line=>{
    const order=prepOrders.get(line.prep_order_id[0])
    if(!order||!line.net_quantity)return []
    return [{id:line.id,order:order.pos_order_id[1],name:line.product_id[1],
      category:products.find(product=>product.id===line.product_id[0])?.category,quantity:line.net_quantity,
      at:Date.parse(order.create_date.replace(' ','T')+(order.create_date.includes('T')?'':'Z'))}]
  }):['Salades','Plats','Plats','Desserts','Boissons'].flatMap((category,index)=>{
    const product=products.filter(item=>item.category===category)[index===2?1:0]
    return product?[{id:index,order:index<3?'Table 101':'Table 105',name:product.name,category,quantity:index===1?2:1,at:demoStart-[3,18,8,2,6][index]*60000}]:[]
  })
  const groups=[...stations.map(station=>({...station,entries:entries.filter(entry=>entry.category&&station.categories.includes(entry.category))})),
    {id:'unassigned',name:'À affecter',minutes:0,categories:[],entries:entries.filter(entry=>!stations.some(station=>entry.category&&station.categories.includes(entry.category)))}]
  function update(id:string,patch:Partial<Station>){
    setDraft(current=>current.map(station=>station.id===id?{...station,...patch}:station))
  }
  if(settings)return <section className="kitchen">
    <header><h1>Réglages cuisine</h1><button onClick={()=>go(17)}>Voir la cuisine</button></header>
    <p>Créez vos postes dans l’ordre du plan. Affectez chaque famille de produits à un seul poste.</p>
    <p>{live?'Les réglages sont enregistrés dans Odoo pour cet établissement.':'Les réglages de démonstration sont enregistrés dans ce navigateur.'}</p>
    {live&&!revision&&!error&&<p role="status">{config?'Chargement du plan Odoo…':'Sélectionnez un établissement Odoo.'}</p>}
    <form onSubmit={async event=>{
      event.preventDefault()
      if(saving||(live&&!revision))return
      const next=activeDraft.map(station=>({...station,name:station.name.trim()}))
      if(next.some(station=>!station.name)||new Set(next.map(station=>station.name.toLocaleLowerCase())).size!==next.length){
        setError('Donnez un nom différent à chaque poste.');return
      }
      const assigned=next.flatMap(station=>station.categories)
      if(new Set(assigned).size!==assigned.length){
        setError('Affectez chaque famille à un seul poste.');return
      }
      const layout={stations:next,equipment:pickedEquipment}
      setSaving(true)
      try{
        if(live)await saveKitchenLayout(config,layout,revision)
        else localStorage.setItem(key,JSON.stringify(layout))
        go(17)
      }catch(error){setError(error instanceof Error?error.message:'Impossible d’enregistrer le plan.')}
      finally{setSaving(false)}
    }}>
      <fieldset className="kitchen-catalog" disabled={saving||(live&&!revision)}>
        <legend>Catégorie d’équipements</legend>
        {defaults.map(template=>{
          const StationIcon=stationIcons[template.id as keyof typeof stationIcons]
          const checked=equipmentZone===template.id
          return <label className={`kitchen-option ${checked?'is-current':''}`} key={template.id}>
            <input type="radio" name="equipment-category" value={template.id} checked={checked} onChange={()=>{
              setEquipmentZone(template.id)
              setDraft(current=>current.some(station=>station.id===template.id)?current:[
                ...current,{...template,categories:template.categories.filter(category=>
                  categories.includes(category)&&!activeDraft.some(other=>other.categories.includes(category)))},
              ])
              setActiveIds(current=>current.includes(template.id)?current:[...current,template.id])
            }}/>
            <StationIcon size={28} aria-hidden="true"/>
            <span>{template.name}</span>
            <span className="kitchen-option-check" aria-hidden="true"><Check size={13}/></span>
          </label>
        })}
      </fieldset>
      <div className="kitchen-category-tools">
        <button type="button" aria-pressed={equipmentZone==='shared'} onClick={()=>setEquipmentZone('shared')}>Équipements communs</button>
      </div>
      {equipmentZone?<KitchenEquipment selected={pickedEquipment} zone={equipmentZone} onChange={changeEquipment}/>
        :<p>Choisissez une catégorie pour afficher son damier.</p>}
      {activeDraft.map((station,index)=><fieldset key={station.id}><legend>Poste {index+1}</legend>
        <label>Nom du poste <input value={station.name} maxLength={60} required onChange={event=>update(station.id,{name:event.target.value})}/></label>
        <label>Seuil d’attention (min) <input type="number" min={1} max={120} required value={station.minutes||''} onChange={event=>update(station.id,{minutes:Number(event.target.value)})}/></label>
        <label>Familles de produits <select multiple value={station.categories} onChange={event=>update(station.id,{categories:Array.from(event.target.selectedOptions,option=>option.value)})}>
          {categories.map(category=><option key={category} disabled={activeDraft.some(other=>other.id!==station.id&&other.categories.includes(category))}>{category}</option>)}
        </select></label>
        <button type="button" onClick={()=>setActiveIds(current=>current.filter(id=>id!==station.id))}>Retirer le poste</button>
      </fieldset>)}
      <div className="kitchen-actions">
        <button type="button" onClick={()=>{
          const id=crypto.randomUUID()
          setDraft(current=>[...current,{id,name:'',minutes:15,categories:[]}])
          setActiveIds(current=>[...current,id])
        }}><Plus size={16}/> Ajouter un poste</button>
      </div>
      {error&&<p role="alert">{error}</p>}
      <div className="kitchen-confirm"><button type="submit" disabled={saving||(live&&!revision)}><Check size={18}/> Confirmer</button></div>
    </form>
  </section>
  return <section className="kitchen">
    <header><h1>Cuisine</h1><button onClick={()=>go(18)}><Settings2 size={17}/> Réglages cuisine</button></header>
    <p role="status">{!live?'Démonstration · tickets simulés':old?'Actualisation Odoo indisponible'+(sync?' · dernières données reçues affichées':''):sync?'Flux Odoo · actualisé à '+new Date(sync).toLocaleTimeString('fr-FR'):config?'Connexion au flux Odoo…':'Sélectionnez un établissement Odoo.'}</p>
    {error&&<p role="alert">{error}</p>}
    {live&&prep&&<p>Envois et annulations du service. Les seuils mesurent le temps écoulé depuis l’envoi.</p>}
    {live&&prep&&(prep.lines.truncated||prep.orders.truncated)&&<p role="alert">Flux partiel. Certains envois peuvent manquer.</p>}
    {!stations.length&&<p>Configurez les postes pour afficher votre plan de cuisine. Les familles sans poste apparaissent dans « À affecter ».</p>}
    <div className="kitchen-plan">{groups.map(group=><button key={group.id} aria-pressed={selected===group.id} onClick={()=>setSelected(selected===group.id?'':group.id)}>
      <ChefHat size={20}/><strong>{group.name}</strong><span>{group.entries.length} mouvement{group.entries.length!==1?'s':''}</span>
    </button>)}</div>
    <div className="kitchen-board">{groups.filter(group=>!selected||selected===group.id).map(group=><section key={group.id}>
      <h2>{group.name}</h2>
      {!group.entries.length&&<p>Aucun mouvement affiché.</p>}
      <ul>{[...group.entries].sort((a,b)=>a.at-b.at).map(entry=>{
        const elapsed=Math.max(0,Math.floor((now-entry.at)/60000))
        const late=entry.quantity>0&&group.minutes>0&&elapsed>=group.minutes
        return <li key={entry.id}><strong>{entry.order}</strong><span>{Math.abs(entry.quantity)} × {entry.name}</span>
          <small>{entry.quantity<0?'Annulé':'Envoyé'}{Number.isFinite(elapsed)?` · il y a ${elapsed} min`:''}</small>
          {late&&<small className="kitchen-attention"><TriangleAlert size={14}/> Seuil dépassé depuis l’envoi</small>}
        </li>
      })}</ul>
    </section>)}</div>
    <KitchenEquipment selected={equipment}/>
  </section>
}
