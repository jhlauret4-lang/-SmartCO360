import { Blender, CakeSlice, CupSoda, IceCreamCone, Milk, Beer, BellRing, Check, Coffee, CookingPot, CreditCard, Droplets, Fan, Flame, Grid3X3, Layers, Martini, Monitor, Pizza, Printer, Refrigerator, Scale, Snowflake, Waves, Wine, type LucideIcon } from 'lucide-react'

function OvenIcon({size=28}:{size?:number}) {
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <rect x="3" y="3" width="18" height="18" rx="2"/>
    <path d="M3 8h18M7 5.5h.01m3 0h.01M7 12h10v5H7zM6 21v1m12-1v1"/>
  </svg>
}

function ProbeIcon({size=28}:{size?:number}) {
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d="M8 14.5V5a2 2 0 0 1 4 0v9.5a4 4 0 1 1-4 0ZM10 10v7m4-11h2m-2 4h2"/>
    <path d="M18 13c4 0 4 5 1 5h-2l-1 3"/>
    <circle cx="10" cy="18" r="1"/>
  </svg>
}

function IceMakerIcon({size=28}:{size?:number}) {
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <rect x="3" y="3" width="18" height="18" rx="2"/>
    <path d="M3 8h18M7 5.5h.01M8 13l4-2 4 2v4l-4 2-4-2zM8 13l4 2 4-2m-4 2v4"/>
  </svg>
}

function MobileBarIcon({size=28}:{size?:number}) {
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.45" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <circle cx="4.3" cy="18.2" r="3"/>
    <circle cx="19.7" cy="18.2" r="3"/>
    <path d="m4.3 18.2 4.2-6 2.8 6H4.3m7 0 3-5.8m-7-2.2h2.5m2.8 2.2H18l1.7 5.8M18 12.4l-.9-3.1h2"/>
    <rect x="11.5" y="2.8" width="9" height="6.1" rx="1"/>
    <path d="M11.5 5.3h9m-6.1 0v1.3h1.7m1.6-2.6h.01m-4.9 6.3h3.8"/>
  </svg>
}

type Equipment = {id:string; name:string; icon:LucideIcon|typeof ProbeIcon; capacity?:string}
export type EquipmentCounts = Record<string,number>
const catalog:{zone:string; name:string; items:Equipment[]}[] = [
  {zone:'cold',name:'Réfrigérateurs',items:[
    {id:'fridge-small',name:'Frigo compact',icon:Refrigerator,capacity:'100–200 L'},
    {id:'fridge-medium',name:'Frigo moyen',icon:Refrigerator,capacity:'300–450 L'},
    {id:'fridge-large',name:'Grande armoire frigorifique',icon:Refrigerator,capacity:'600–700 L'},
    {id:'fridge-double',name:'Armoire frigorifique double',icon:Refrigerator,capacity:'1 200–1 400 L'},
    {id:'fridge',name:'Réfrigérateur · autre format',icon:Refrigerator},
    {id:'cold-counter',name:'Table réfrigérée',icon:Refrigerator,capacity:'200–400 L'},
  ]},
  {zone:'cold',name:'Chaîne du froid et sondes',items:[
    {id:'cold-room',name:'Chambre froide',icon:Snowflake},
    {id:'freezer',name:'Congélateur professionnel',icon:Snowflake},
    {id:'probe-fridge',name:'Réfrigérateur avec sonde',icon:ProbeIcon},
    {id:'probe-cold-room',name:'Chambre froide avec sonde',icon:ProbeIcon},
    {id:'probe-freezer',name:'Congélateur avec sonde',icon:ProbeIcon},
    {id:'probe-blast-chiller',name:'Cellule de refroidissement avec sonde',icon:ProbeIcon},
    {id:'probe-portable',name:'Sonde de température portative',icon:ProbeIcon},
  ]},
  {zone:'hot',name:'Cuisson et extraction',items:[
    {id:'oven',name:'Four',icon:OvenIcon},{id:'induction',name:'Induction',icon:Flame},
    {id:'griddle',name:'Plancha',icon:Grid3X3},{id:'fryer',name:'Friteuse',icon:CookingPot},
    {id:'pizza-oven',name:'Four à pizza',icon:Pizza},{id:'hood',name:'Hotte',icon:Fan},
    {id:'combi-oven',name:'Four mixte vapeur',icon:OvenIcon},{id:'bain-marie',name:'Bain-marie',icon:CookingPot},
  ]},
  {zone:'sweet',name:'Pâtisserie et desserts',items:[
    {id:'pastry-oven',name:'Four pâtissier',icon:OvenIcon},{id:'pastry-mixer',name:'Batteur-mélangeur',icon:Blender},
    {id:'precision-scale',name:'Balance de précision',icon:Scale},{id:'pastry-table',name:'Table de pâtisserie',icon:CakeSlice},
    {id:'ice-cream',name:'Turbine à glace',icon:IceCreamCone},{id:'crepe',name:'Crêpière',icon:Grid3X3},
  ]},
  {zone:'bar',name:'Équipements de bar',items:[
    {id:'coffee',name:'Machine à café',icon:Coffee},{id:'coffee-grinder',name:'Moulin à café',icon:Coffee},
    {id:'beer',name:'Tireuse à bière',icon:Beer},{id:'wine',name:'Cave à vin',icon:Wine},
    {id:'cocktails',name:'Station cocktails',icon:Martini},{id:'bar-blender',name:'Blender de bar',icon:Blender},
    {id:'ice-maker',name:'Machine à glaçons',icon:IceMakerIcon},{id:'bar-juicer',name:'Presse-agrumes',icon:CupSoda},
    {id:'bar-glasswasher',name:'Lave-verres',icon:Droplets},{id:'bar-rinser',name:'Rince-verres',icon:Waves},
    {id:'bar-syrup',name:'Pompes à sirop',icon:Milk},
    {id:'mobile-bar',name:'Bar mobile',icon:MobileBarIcon},
  ]},
  {zone:'shared',name:'Préparation et dressage',items:[
    {id:'scale',name:'Balance',icon:Scale},{id:'pass',name:'Passe-plats',icon:BellRing},
  ]},
  {zone:'shared',name:'Plonge',items:[
    {id:'dishwasher',name:'Lave-vaisselle',icon:Droplets},{id:'sink',name:'Évier',icon:Waves},
  ]},
  {zone:'shared',name:'Rangement',items:[{id:'shelves',name:'Rayonnages',icon:Layers}]},
  {zone:'shared',name:'Écrans et caisse',items:[
    {id:'kds',name:'Écran KDS',icon:Monitor},{id:'printer',name:'Imprimante',icon:Printer},
    {id:'pos',name:'Terminal POS',icon:CreditCard},
  ]},
]

export function KitchenEquipment({selected,zone,onChange}:{selected:EquipmentCounts;zone?:string;onChange?:(id:string,count:number)=>void}) {
  const groups=catalog.filter(group=>onChange?group.zone===zone:group.items.some(item=>selected[item.id]>0))
  if(!groups.length)return null
  return <div className="kitchen-equipment">
    <h2>Équipements de cuisine</h2>
    {onChange&&zone==='cold'&&<p>Volumes indicatifs. Vérifiez la capacité utile du modèle choisi.</p>}
    {groups.map(group=>{
      const items=onChange?group.items:group.items.filter(item=>selected[item.id]>0)
      return <fieldset className="kitchen-catalog" key={group.name}>
        <legend>{group.name}</legend>
        {items.map(({id,name,capacity,icon:Icon})=>{
          const count=selected[id]??0
          return onChange?<div className="kitchen-equipment-choice" key={id}>
            <label className="kitchen-option">
              <input type="checkbox" checked={count>0} onChange={()=>onChange(id,count?0:1)}/>
              <Icon size={28} aria-hidden="true"/>
              <span>{name}</span>
              {capacity&&<small>{capacity}</small>}
              <span className="kitchen-option-check" aria-hidden="true"><Check size={13}/></span>
            </label>
            {count>0&&<div className="kitchen-equipment-quantity" role="group" aria-label={`Quantité · ${name}`}>
              <button type="button" aria-label={`Retirer une unité · ${name}`} onClick={()=>onChange(id,count-1)}>−</button>
              <output aria-label={`Unités · ${name}`}>{count}</output>
              <button type="button" aria-label={`Ajouter une unité · ${name}`} disabled={count>=999} onClick={()=>onChange(id,count+1)}>+</button>
            </div>}
          </div>:<div className="kitchen-equipment-item" key={id}>
            <Icon size={24} aria-hidden="true"/><span>{count} × {name}</span>
            {capacity&&<small>{capacity}</small>}
          </div>
        })}
      </fieldset>
    })}
  </div>
}
