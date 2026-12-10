import { useEffect, useState } from 'react'
import { readDeskReport, readOperations, nativeUrl, type Config, type DeskReport } from './odoo'
import { amount } from './data'

export function ServiceReport({config,sites}:{config:number;sites:Config[]}) {
  const [days,setDays]=useState(7)
  const [selected,setSelected]=useState<number[]>([])
  const [report,setReport]=useState<DeskReport>()
  const [error,setError]=useState('')
  useEffect(()=>{
    if(!config)return
    const controller=new AbortController()
    setReport(undefined);setError('')
    readDeskReport(config,days,selected,controller.signal).then(result=>{
      if(!controller.signal.aborted)setReport(result)
    }).catch(error=>{if(!controller.signal.aborted)setError(error.message)})
    return ()=>controller.abort()
  },[config,days,selected])
  return <div className="reporting screen"><section className="report-content">
    <header><strong>SmartCo</strong><h1>Pilotage Odoo</h1></header>
    <div className="desk-inline report-period">
      <label>Période <select value={days} onChange={event=>setDays(Number(event.target.value))}>{[7,14,28].map(day=><option key={day} value={day}>{day} jours</option>)}</select></label>
      <label>Établissements <select multiple aria-label="Établissements du rapport" size={Math.min(3,Math.max(1,sites.length))} value={selected.map(String)} onChange={event=>setSelected(Array.from(event.target.selectedOptions,option=>Number(option.value)))}>{sites.map(site=><option key={site.id} value={site.id}>{site.name}</option>)}</select></label>
    </div>
    {error&&<p role="alert" className="note">{error}</p>}
    {!error&&!report&&<p className="note">{config?'Lecture des ventes Odoo…':'Sélectionnez un établissement.'}</p>}
    {report&&!report.current.length&&<p className="note">Aucune vente clôturée sur la période.</p>}
    {report?.current.map(current=>{
      const a=report.previous.find(value=>value.currency===current.currency)
      const b=report.last_year.find(value=>value.currency===current.currency)
      const slots=[
        {title:'Chiffre d’affaires',current:current.total,previous:a?.total,last:b?.total},
        {title:'Panier moyen',current:current.average,previous:a?.average,last:b?.average},
        {title:'Commandes',current:current.count,previous:a?.count,last:b?.count},
      ]
      const show=(value:string|number|undefined)=>typeof value==='number'?value.toLocaleString('fr-FR'):value===undefined?'—':amount(Math.round(Number(value)*100))+' '+current.currency
      const services=report.services.filter(service=>service.currency===current.currency)
      const max=Math.max(1,...services.map(service=>Math.abs(Number(service.total))))
      return <section key={current.currency}>
        <div className="report-stats">{slots.map(slot=><article key={slot.title}><span>{slot.title}</span><strong>{show(slot.current)}</strong><small>Période précédente · {show(slot.previous)}</small><small>Année précédente · {show(slot.last)}</small></article>)}</div>
        <section className="report-chart"><h2>Chiffre d’affaires par session POS</h2><ul className="desk-bars">{services.map(service=><li key={service.name}><span>{service.name}</span><meter min={0} max={max} value={Math.abs(Number(service.total))}/><b>{show(service.total)}</b></li>)}</ul></section>
      </section>
    })}
    {report&&<p className="note">{report.note}</p>}
  </section></div>
}

export function Operations({view,config,live,go}:{view:number;config:number;live:boolean;go:(view:number)=>void}) {
  const title=view===14?'Intendance':view===15?'Réglages':'Comptabilité'
  const [detail,setDetail]=useState<{title:string;rows:{name:string;value:string}[]}>()
  const [error,setError]=useState('')
  useEffect(()=>{
    setDetail(undefined);setError('')
    if(!live||!config)return
    const controller=new AbortController()
    readOperations(config,view===14?'inventory':view===15?'settings':'accounting',controller.signal)
      .then(data=>{if(!controller.signal.aborted)setDetail(data)})
      .catch(error=>{if(!controller.signal.aborted)setError(error.message)})
    return ()=>controller.abort()
  },[config,view,live])
  return <div className="reporting screen"><section className="report-content">
    <header><strong>SmartCo</strong><h1>{title}</h1></header>
    {error&&<p className="note" role="alert">{error}</p>}
    {detail&&<section className="report-chart"><h2>{detail.title}</h2><dl className="desk-facts">{detail.rows.map(row=><div key={row.name}><dt>{row.name}</dt><dd>{row.value}</dd></div>)}</dl></section>}
    <section className="report-chart">
      {view===14&&<><h2>Stocks et service</h2><p className="note">Consultez les produits, réapprovisionnements et préparations selon vos droits dans Odoo.</p><div className="desk-inline"><a href="/odoo/inventory" target="_blank" rel="noopener">Ouvrir Inventaire</a><button onClick={()=>go(11)}>Préparation cuisine</button></div></>}
      {view===15&&<><h2>Établissement et opérateur</h2><p className="note">Les droits et la configuration de caisse sont gérés par Odoo.</p><div className="desk-inline">{config>0&&<a href={nativeUrl(config)} target="_blank" rel="noopener">Ouvrir le POS</a>}<a href="/odoo" target="_blank" rel="noopener">Paramètres Odoo</a></div></>}
      {view===16&&<><h2>Ventes et journaux</h2><p className="note">Consultez les ventes de la période ou ouvrez le module comptable selon vos droits.</p><div className="desk-inline"><button onClick={()=>go(6)}>Chiffre d’affaires</button><a href="/odoo/accounting" target="_blank" rel="noopener">Ouvrir Comptabilité Odoo</a></div></>}
    </section>
  </section></div>
}
