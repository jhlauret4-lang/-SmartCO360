import { BarChart3, Calendar, FileText, LayoutDashboard, LockKeyhole, Store, Users } from 'lucide-react'
import type { ReactNode } from 'react'

type Item = { view:number; name:string; icon:ReactNode; related?:number[] }
const originals:Item[] = [
  {view:2,name:'Plan de salle',icon:<LayoutDashboard/>},
  {view:7,name:'Comptoir',icon:<Users/>,related:[8]},
  {view:10,name:'Mes commandes',icon:<FileText/>},
  {view:4,name:'Service',icon:<Store/>},
  {view:5,name:'Réservations',icon:<Calendar/>},
  {view:6,name:'Pilotage',icon:<BarChart3/>},
]

function Icon({children}:{children:ReactNode}) {
  return <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{children}</svg>
}

const extras:Item[] = [
  {view:9,name:'Bar express',icon:<Icon><path d="M4 5h16l-8 9-8-9Zm8 9v6m-4 0h8M14 5l2-3"/></Icon>},
  {view:3,name:'Encaissement',icon:<Icon><rect x="6" y="3" width="12" height="18" rx="2"/><path d="M9 7h6m-6 4h.01m3 0h.01m3 0h.01M9 15h.01m3 0h.01m3 0h.01M9 18h6"/></Icon>},
  {view:17,name:'Cuisine',icon:<Icon><path d="M3 17h18M5 17a7 7 0 0 1 14 0m-7-10V5m-2 0h4M5 20h14"/></Icon>},
  {view:13,name:'Duplicatas',related:[11],icon:<Icon><path d="M7 8V3h10v5m-10 8H4V9h16v7h-3M7 13h10v8H7zm3 4h4"/></Icon>},
  {view:12,name:'Actions rapides',icon:<Icon><circle cx="12" cy="12" r="9"/><path d="M13 6 8 13h4l-1 5 5-7h-4z"/></Icon>},
  {view:14,name:'Intendance',icon:<Icon><path d="m3 8 9-5 9 5v9l-9 5-9-5zM3 8l9 5 9-5m-9 5v9M7.5 5.5l9 5"/></Icon>},
  {view:16,name:'Comptabilité',icon:<Icon><rect x="4" y="4" width="16" height="16" rx="2"/><path d="M12 4v16M7 9h2m6 0h2M7 14h2m6 0h2"/></Icon>},
  {view:15,name:'Réglages',icon:<Icon><path d="M5 3v4m0 4v10m7-18v10m0 4v4m7-18v4m0 4v10"/><circle cx="5" cy="9" r="2"/><circle cx="12" cy="15" r="2"/><circle cx="19" cy="9" r="2"/></Icon>},
]

const kitchenSettings:Item[] = [
  {view:18,name:'Réglages cuisine',icon:<Icon><path d="M3 16h18M5 16a7 7 0 0 1 14 0M12 9V6m-2 0h4M7 20h10"/><path d="M5 4v5M3 6.5h4m12-2v4m-2-2h4"/></Icon>},
]

export function NavigationRail({view,go,live,disabled}:{view:number;go:(view:number)=>void;live:boolean;disabled:boolean}) {
  const links=(items:Item[])=>items.map(({view:id,name,icon,related})=>{
    const active=id===view||related?.includes(view)
    return <a key={id} href={'#'+id} aria-current={active?'page':undefined} aria-disabled={disabled||undefined}
      className={active?'active':undefined} onClick={event=>{event.preventDefault();if(!disabled)go(id)}}>{icon}<span>{name}</span></a>
  })
  return <aside className="global-rail">
    <div className="rail-owner"><span className="rail-lock"><LockKeyhole size={23} aria-hidden="true"/></span><small>Administrateur</small><strong>{live?'SmartCo Démo':'Jean-Seb I.'}</strong></div>
    <nav aria-label="Navigation SmartCo">
      <div className="rail-scroll">
      <div className="rail-group">{links(originals)}</div>
      <div className="rail-group rail-extras">{links(extras)}</div>
      </div>
      <div className="rail-group rail-settings">{links(kitchenSettings)}</div>
    </nav>
  </aside>
}
