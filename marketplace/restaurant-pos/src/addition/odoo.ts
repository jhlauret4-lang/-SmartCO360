import { colors, type Line, type Product, type Table, type Ticket } from './data'
export type Config = {id:number;name:string}
type Batch<T> = {rows:T[];truncated:boolean}
type Catalog = {products:Batch<{id:number;name:string;pos_categ_ids:number[]}>;categories:Batch<{id:number;name:string}>}
type Snapshot = {tables:Batch<{id:number;display_name:string;table_number:number;floor_id:[number,string]|false;seats:number}>;orders:Batch<{id:number;name:string;table_id:[number,string]|false;amount_total:number}>}
type Inbox = {requests:Batch<{id:number;provider:string;external_ref:string;create_date:string;order_id:unknown;rm_pos_order_id:unknown;rm_booking_id:unknown}>}
type Deliveries = {events:{platform:string;order_ref:string;status:string;occurred_at?:string}[];linked_sales:{id:number;name:string;state:string}[]}
type Course = {id:number;name:string;order_id:[number,string];fired:boolean;fired_date:string|false}
type PrepOrder = {id:number;pos_order_id:[number,string];create_date:string}
type PrepLine = {id:number;prep_order_id:[number,string];product_id:[number,string];net_quantity:number}
export type Prep = {orders:Batch<PrepOrder>;lines:Batch<PrepLine>;courses:Batch<Course>}
export type Booking = {id:number;table_id:number;covers:number;start:string;stop:string;booking_id:number|null;status?:'pending_review'|'confirmed'|'cancelled'}
export type Metrics = {currency:string;count:number;total:string;average:string}
export type LiveData = {products:Product[];tables:Table[];tickets:Ticket[];orders:DeskSummary[];bookings:Booking[];metrics:Metrics[]|null;prep:Prep|null;bookingEnabled:boolean;pickups:Pickup[];unavailable:string[]}
const base = '/smartco/pos/'
async function json<T>(path:string, signal?:AbortSignal, body?:URLSearchParams):Promise<T> {
  const response=await fetch(base+path,{signal,credentials:'same-origin',cache:'no-store',headers:{Accept:'application/json'},...(body?{method:'POST',body}:{})})
  if(response.redirected||response.status===401) throw new Error('Connectez-vous à Odoo pour charger les données.')
  if(!response.headers.get('content-type')?.includes('application/json')) throw new Error('Réponse Odoo indisponible.')
  const data=await response.json()
  if(!response.ok) throw new Error(data.error??'Odoo a refusé la demande.')
  return data
}
export const configs = (signal?:AbortSignal)=>json<Batch<Config>>('ux45/configs',signal)
const query=(path:string,id:number)=>path+'?config_id='+id
export const fetchPreparation=(id:number,signal?:AbortSignal)=>json<Prep>(query('rm/service/preparation',id),signal)
export const nativeUrl=(config:number)=>'/pos/ui/'+config
export async function fetchLive(id:number,signal:AbortSignal):Promise<LiveData> {
  const stop=new Date()
  const start=new Date(stop.getTime()-7*86400000)
  const responses=await Promise.allSettled([
    json<Catalog>(query('rm/catalog',id),signal),
    json<Snapshot>(query('ux45/feed',id),signal),
    json<Inbox>(query('rm/cockpit',id),signal),
    json<Deliveries>(query('rm/delivery/status',id),signal),
    json<{rows:Booking[];truncated:boolean;enabled:boolean}>(query('rm/service/bookings',id),signal),
    json<{groups:Metrics[]|null;truncated:boolean}>(query('rm/report',id)+'&'+new URLSearchParams({start:start.toISOString(),stop:stop.toISOString()}),signal),
    fetchPreparation(id,signal),
    json<{orders:DeskSummary[];truncated:boolean}>(query('desk/orders',id),signal),
    json<{products:{id:number;price:number|null;description:string;photo:boolean}[];truncated:boolean}>(query('desk/catalog',id),signal),
    json<{rows:Pickup[]}>(query('desk/pickups',id),signal),
  ] as const)
  const [catalog,snapshot,inbox,deliveries,bookings,report,prep,desk,details,pickups]=responses.map(r=>r.status==='fulfilled'?r.value:null) as [
    Catalog|null,Snapshot|null,Inbox|null,Deliveries|null,{rows:Booking[];truncated:boolean;enabled:boolean}|null,{groups:Metrics[]|null;truncated:boolean}|null,Prep|null,{orders:DeskSummary[];truncated:boolean}|null,
    {products:{id:number;price:number|null;description:string;photo:boolean}[];truncated:boolean}|null,{rows:Pickup[]}|null
  ]
  const labels=['Catalogue','Salle','Demandes','Livraisons','Réservations','Pilotage','Préparation','Commandes natives','Prix et carte','Retraits']
  const unavailable=responses.flatMap((r,i)=>r.status==='rejected'?[labels[i]]:[])
  if(catalog?.products.truncated||catalog?.categories.truncated) unavailable.push('Catalogue partiel')
  if(snapshot?.tables.truncated||snapshot?.orders.truncated) unavailable.push('Salle partielle')
  if(inbox?.requests.truncated) unavailable.push('Demandes partielles')
  if(bookings?.truncated) unavailable.push('Réservations partielles')
  if(prep?.orders.truncated||prep?.lines.truncated||prep?.courses.truncated) unavailable.push('Préparation partielle')
  const products=catalog?.products.rows.map(p=>{
    const category=catalog.categories.rows.find(c=>c.id===p.pos_categ_ids[0])
    const item=details?.products.find(item=>item.id===p.id)
    return { id:p.id,name:p.name,category:category?.name??'Catalogue Odoo',color:colors[(category?.id??0)%colors.length],
      price:typeof item?.price==='number'?Math.round(item.price*100):undefined,
      description:item?.description,photo:item?.photo?`/web/image/product.product/${p.id}/image_128`:undefined }
  })??[]
  const orders=desk?.orders??[]
  const openOrders=orders.filter(order=>order.state==='draft')
  const tables=snapshot?.tables.rows.map(t=>{
    const active=openOrders.filter(o=>o.table===t.id)
    return {id:t.id,name:t.table_number?String(t.table_number):t.display_name,floor:t.floor_id?t.floor_id[1]:'Salle',seats:t.seats,order:active.length?{
      id:active.length===1?active[0].id:undefined,name:active.map(o=>o.name).join(' · '),
      total:Math.round(active.reduce((sum,o)=>sum+o.total,0)*100),covers:active.reduce((sum,o)=>sum+o.covers,0),
      lines:active.reduce((sum,o)=>sum+o.lines,0),employee:active[0].operator,currency:active[0].currency,
    }:undefined}
  })??[]
  const tickets:Ticket[]=[
    ...orders.filter(o=>!o.table).map(o=>({id:'pos-'+o.id,orderId:o.id,name:o.name,channel:'Bar' as const,time:o.date?.slice(11,16)??'',total:Math.round(o.total*100),covers:o.covers,lines:o.lines,status:o.state})),
    ...(inbox?.requests.rows??[]).filter(r=>!r.rm_pos_order_id&&!r.order_id&&!r.rm_booking_id&&r.provider!=='rm:web').map(r=>({
      id:'rm-'+r.id,name:r.external_ref,
      channel:r.provider==='rm:aggregator'?'Livraison resto' as const:'À Emporter' as const,
      time:r.create_date?.slice(11,16)??'',status:'Demande Odoo',
    })),
    ...(pickups?.rows??[]).map(p=>({id:'pickup-'+p.id,name:p.name,channel:'À Emporter' as const,time:p.date?.slice(11,16)??'',status:p.status,fulfilment:{channel:'pickup',id:String(p.id)}})),
    ...(deliveries?.events??[]).map(r=>({id:r.platform+'-'+r.order_ref,name:r.order_ref,channel:r.platform==='ubereats'?'Uber Eats' as const:r.platform==='deliveroo'?'Deliveroo' as const:'Livraison resto' as const,time:r.occurred_at?.slice(11,16)??'',status:r.status,fulfilment:r.order_ref.startsWith('smartco-test-')?{channel:r.platform,id:r.order_ref}:undefined})),
    ...(deliveries?.linked_sales??[]).map(r=>({id:'sale-'+r.id,name:r.name,channel:'Livraison resto' as const,time:'',status:r.state})),
  ]
  return {products,tables,tickets,orders,bookings:bookings?.rows??[],metrics:report?.groups??null,prep,bookingEnabled:bookings?.enabled??false,pickups:pickups?.rows??[],unavailable}
}
async function intake(id:number,payload:object) {
  const {token}=await json<{token:string}>('csrf')
  return json<{request_id:number}>('rm/intake',undefined,new URLSearchParams({csrf_token:token,config_id:String(id),payload:JSON.stringify(payload)}))
}
export function submitOrder(config:number,lines:Line[],reference:string,table?:number,channel:'counter'|'web'='counter') {
  const quantities=new Map<number,number>()
  for(const line of lines) quantities.set(line.product.id,(quantities.get(line.product.id)??0)+line.quantity)
  return intake(config,{kind:'order_request',channel,reference,confirmed:true,mode:table?'dine_in':'pickup',
    ...(table?{table_id:table}:{}),lines:[...quantities].map(([product_id,qty])=>({product_id,qty}))})
}
export function submitBooking(config:number,reference:string,table:number,covers:number,start:Date) {
  return intake(config,{kind:'reservation_request',channel:'counter',reference,confirmed:true,table_id:table,covers,
    start:start.toISOString(),stop:new Date(start.getTime()+90*60000).toISOString()})
}

export type NativeOrder = {
  id:number; name:string; state:string; revision:string; covers:number; operator:string; currency:string;
  total:number; tax:number; paid:number; table:number|null;
  payments:{id:number;name:string;amount:number}[];
  lines:{id:string;product:number;name:string;qty:number;note:string;course:number;sent:boolean;unit:number;total:number;discount:number}[];
}
export type DeskSummary = {id:number;name:string;state:string;total:number;covers:number;operator:string;lines:number;table:number|null;currency:string;date:string}
export type KitchenTicket = {event_id?:number;order:string;table:string;course:number;action:string;operator:string;timestamp:string;lines:{name:string;qty:number;note:string}[]}
export type Quote = {total:number;tax:number;currency:string}
const serializeCart=(lines:Line[])=>JSON.stringify(lines.map(line=>({
  id:line.key,product_id:line.product.id,qty:line.quantity,course:line.course,note:line.detail??'',discount:line.discount??0,
})))
async function command<T>(route:string,id:number, data:Record<string,string>) {
  const {token}=await json<{token:string}>('csrf')
  return json<T>(route,undefined,new URLSearchParams({csrf_token:token,config_id:String(id),...data}))
}
export const readDeskOrder=(id:number,order:number)=>json<NativeOrder>(query('desk/orders',id)+'&order_id='+order)
export const quoteDesk=(id:number,lines:Line[])=>command<Quote>('desk/quote',id,{payload:serializeCart(lines)})
export const saveDesk=(id:number,lines:Line[],reference:string,table:number|undefined,covers:number,order?:NativeOrder)=>
  command<NativeOrder>('desk/save',id,{payload:serializeCart(lines),reference,table_id:String(table??''),covers:String(covers),
    order_id:String(order?.id??''),version:order?.revision??''})
export const kitchenDesk=(id:number,order:NativeOrder,action:'send'|'fire'|'duplicate',course:number,reference:string)=>
  command<{order:NativeOrder;ticket:KitchenTicket}>('desk/kitchen',id,{order_id:String(order.id),version:order.revision,action,course:String(course),reference})
export const payDesk=(id:number,order:NativeOrder,amount:number,reference:string)=>
  command<NativeOrder>('desk/pay',id,{order_id:String(order.id),version:order.revision,amount:amount.toFixed(2),reference})
export const confirmBooking=(id:number,booking:number)=>
  command<{booking_id:number}>('rm/service/book',id,{request_id:String(booking),confirmed:'true'})
export const checkBooking=(id:number,table:number,covers:number,start:Date)=>
  json<{capacity_ok:boolean;calendar_conflict:boolean}>(query('rm/service/check',id)+'&'+new URLSearchParams({
    table_id:String(table),covers:String(covers),start:start.toISOString(),stop:new Date(start.getTime()+90*60000).toISOString(),
  }))
export type DeskReport = {current:Metrics[];previous:Metrics[];last_year:Metrics[];days:number;services:{name:string;currency:string;total:string}[];note:string}
export const readDeskReport=(id:number,days:number,sites:number[],signal:AbortSignal)=>
  json<DeskReport>(query('desk/report',id)+'&'+new URLSearchParams({days:String(days),sites:sites.join(',')}),signal)
export const stepFulfilment=(id:number,channel:string,ident:string,status:string,reference:string)=>
  command<{status:string}>('desk/fulfil',id,{channel,ident,status,reference})
export type Pickup = {id:number;name:string;date:string;status:string}
export const queueDeskPrint=(id:number,ticket:number)=>
  command<{job_id:number;state:string}>('desk/print',id,{event_id:String(ticket)})
export const readOperations=(id:number,area:string,signal:AbortSignal)=>
  json<{title:string;rows:{name:string;value:string}[]}>(query('desk/operations',id)+'&'+new URLSearchParams({area}),signal)

export type KitchenStation = {id:string;name:string;minutes:number;categories:string[]}
export type KitchenLayout = {stations:KitchenStation[];equipment:Record<string,number>}
type StoredKitchenLayout = KitchenLayout & {revision:string}
export const readKitchenLayout=(id:number,signal:AbortSignal)=>
  json<StoredKitchenLayout>(query('desk/kitchen-layout',id),signal)
export const saveKitchenLayout=(id:number,layout:KitchenLayout,revision:string)=>
  command<StoredKitchenLayout>('desk/kitchen-layout/save',id,{payload:JSON.stringify(layout),revision})
