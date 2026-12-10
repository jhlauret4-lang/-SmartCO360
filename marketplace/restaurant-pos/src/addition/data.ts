export const references = [
  'Commande à table','Plan de salle','Encaissement','Click & Collect','Réservation en ligne',
  'Pilotage','Comptoir','Comptoir · raccourcis','Bar express','Commande par suites',
  'Aperçu cuisine','Actions rapides','Duplicata cuisine',
] as const
export const models = [
  'pos.order · pos.order.line · product.product · pos.category · restaurant.order.course',
  'restaurant.floor · restaurant.table · pos.config · pos.order',
  'pos.order · pos.order.line · pos.payment · pos.payment.method',
  'product.product · pos.config · sale.order · smartco.pos.channel.event',
  'smartco.pos.channel.event → calendar.event · restaurant.table',
  'pos.order · pos.session · report.pos.order',
  'pos.order · sale.order · smartco.pos.channel.event · stock.picking',
  'pos.config · pos.order · sale.order · smartco.pos.channel.event',
  'pos.order · pos.order.line · pos.category · pos.payment',
  'restaurant.order.course · pos.order.line.course_id',
  'pos.prep.order · restaurant.order.course · impression Edge',
  'restaurant.order.course · pos.prep.order · pos.order',
  'restaurant.table · restaurant.order.course · smartco.pos.audit.event · impression Edge',
]
export type Product = { id: number; name: string; category: string; price?: number; color: string; photo?: string; description?: string }
export type Table = { id: number; name: string; floor: string; seats: number; order?: { id?: number; name: string; total: number; currency?: string; covers: number; lines?: number; employee?: string; number?: number } }
export type Line = { key: string; product: Product; quantity: number; course: number; sent?: boolean; detail?: string; discount?: number; total?: number }
export type Channel = 'Bar' | 'À Emporter' | 'Livraison resto' | 'Uber Eats' | 'Deliveroo'
export type Ticket = { id: string; name: string; channel: Channel; time: string; status?: string; fulfilment?: {channel:string;id:string}; orderId?: number; total?: number; lines?: number; covers?: number }
export const channels: Channel[] = ['Bar','À Emporter','Livraison resto','Uber Eats','Deliveroo']
export const colors = ['#8fc2b0','#9dbc98','#e3b491','#a27183','#9296be','#74b1bc','#718ba8','#c998ba']
const groups: [string, [string,number][]][] = [
  ['Salades',[['La Petite Salade',690],['La Petite Salade César',690],['La Petite Niçoise',650],['La Grande Salade',1000],['La Grande Salade César',1150],['La Grande Niçoise',1200]]],
  ['Street food',[['Poke bowl XL',1090],['Poke bowl',900],['Bobon',950],['Chashu Ramen',950],['Yosai Ramen',900],['Katsu Don',1000],['Burger Bao',1150]]],
  ['Plats',[['Tartare de bœuf',1490],['La côte de veau',2290],['Magret de canard',1590],['Bœuf bourguignon',1190],['Foie de veau',1690],['Parmentier de canard',1590],['L’entrecôte grillée',1890],['Sauté de veau',1790],['Les côtes d’agneau',1590],['Poêlée d’encornets',1590],['Poêlée de gambas',2090],['Pavé de saumon rôti',1650]]],
  ['Entrées',[['Carpaccio de bœuf maison',890],['Huîtres n°3 par 6',890],['Terrine de foie gras',1490],['Asperges de Provence',900],['Mini burger végétal',1190],['Mini burger maison',1190]]],
  ['Desserts',[['Moelleux au chocolat',790],['Crêpe au sucre',300],['Tiramisu',750]]],
  ['Boissons',[['Coca-Cola 25 cl',200],['Orangina 25 cl',250],['Ice tea',400],['Sirop de gingembre',100],['Sirop de griotte',100],['San Pellegrino 1 L',400],['Thé',200],['Café',200]]],
  ['Alcools',[['Whisky 4 cl',450],['Champagne',3000],['Porto 8 cl',300],['Calvados 4 cl',400],['Ricard 2 cl',300],['Cognac 4 cl',400],['Kir',250],['Door',200],['Framboise 4 cl',400],['Martini rouge',250],['Kaastel 33 cl',250],['Super Bock 33 cl',200]]],
  ['Vins',[['Verre Torquet IG',350],['Verre Tavel Manissy',430],['Blaye Les Bertrands',1400],['Menetou-Salon',1900],['Costières de Nîmes',1600],['Chinon',900],['Chardonnay',1500],['Verre de Pinot',600]]],
]
const photos:Record<string,string> = {Salades:'salade',Plats:'pizza',Entrées:'burger',Desserts:'tiramisu',Boissons:'citronnade'}
const palettes:Record<string,string[]> = {
  Salades:['#95b79c'], 'Street food':[colors[0],colors[0],colors[1],colors[1],colors[1],colors[2],colors[2]],
  Plats:[colors[3],colors[4],colors[0],colors[3],colors[4],colors[0],colors[3],colors[4],colors[1],colors[5],colors[6],colors[7]],
  Boissons:['#eca54d','#eca54d','#eca54d','#8468ab','#8468ab','#72b2c3','#91b8a5','#987d70'],
  Alcools:['#eca54d','#d5d787','#8468ab','#eca54d','#e3b491','#8468ab','#eca54d','#aa5377'],
  Vins:['#8468ab','#d6d682','#8468ab','#d6d682','#c998ba'],
}
let nextProduct = 1
export const demoProducts: Product[] = groups.flatMap(([category, items]) =>
  items.map(([name,price], index)=>{
    const palette=palettes[category]??colors
    const photo=photos[category]
    return {id:nextProduct++,name,price,category,color:palette[index%palette.length],photo:photo&&`/service/${photo}.jpg`}
  })
)
export const demoTables: Table[] = Array.from({length:28},(_,index)=>{
  const name=({10:'Carré VIP',11:'Carré VIP 2',17:'Carré VIP 3',18:'Carré VIP 4'} as Record<number,string>)[index]??String(101+index)
  const totals=[4070,23910,0,0,2930,0,0,0,0,0,5280,2180,0,4660,0,4760,0,0,2490,0,0,0,0,5170,0,0,4740,0]
  const order=totals[index]?{name:`N° ${index===0?5:index===1?4:21+index}`,total:totals[index],covers:index%4+1,lines:index===1?22:3+index%4,employee:['Laurent B.','Mandy P.','Jean-Seb I.'][Math.min(index,2)]}:undefined
  return {id:index+1,name,floor:index<24?'RDC':index<26?'Étage':'Terrasse',seats:[4,2,2,4,2,3,2][index%7],order}
})
export const demoTickets:Ticket[] = [
  ['Bar',[2500,700,600,700,700,4400]],
  ['Deliveroo',[3450,1150,900,950,1200,1640,1100,1000]],
  ['Uber Eats',[1100,900,850,1320,1450]],
  ['À Emporter',[2240,1800]], ['Livraison resto',[2700]],
].flatMap(([name, amounts]) => (amounts as number[]).map((total,index)=>({
  id:`${name}-${index}`,name:String(name),channel:name as Channel,time:`09:${17+index*4}`,total,lines:index%4+2,covers:1,
})))
export const demoLines = (view:number):Line[] => {
  const draft:(string|number|boolean)[][] = view===3
    ? [['Carpaccio de bœuf maison',0],['Huîtres n°3 par 6',0],['Terrine de foie gras',0],['La Petite Salade César',0],['Asperges de Provence',0],['Pavé de saumon rôti',0],['Moelleux au chocolat',0],['Crêpe au sucre',0]]
    : view===9 ? [['Door',0],['San Pellegrino 1 L',0],['Porto 8 cl',0],['Cognac 4 cl',0]]
    : [['Bobon',0,true],['Chashu Ramen',0,true],['Poke bowl XL',0,true,'Sauce soja · Thon'],['Verre Torquet IG',0],['Verre Tavel Manissy',0],['L’entrecôte grillée',1,true,'Chasseur · Bien cuit'],['La côte de veau',1,true,'Frites · Bien cuit'],['La côte de veau',1,false,'Bleu'],['Tartare de bœuf',1,false,'Salade · Pommes de terre sautées'],['Pavé de saumon rôti',1,false,'Frites · Riz safrané'],['Foie de veau',2,true],['Sauté de veau',2,true]]
  return draft.flatMap(([name,course,sent,detail],index)=>{
    const product=demoProducts.find(p=>p.name===name)
    return product?[{key:`initial-${index}`,product,quantity:1,course:Number(course),sent:Boolean(sent),detail:typeof detail==='string'?detail:undefined}]:[]
  })
}
export const channelClass:Record<Channel,string> = {'Bar':'bar','À Emporter':'takeaway','Livraison resto':'delivery','Uber Eats':'uber','Deliveroo':'deliveroo'}
export const amount=(cents:number|undefined)=>cents===undefined?'—':(cents/100).toLocaleString('fr-FR',{minimumFractionDigits:2,maximumFractionDigits:2})
export const euro=(cents:number|undefined)=>cents===undefined?'—':amount(cents)+' €'
export const sum=(lines:Line[])=>lines.reduce((n,l)=>n+(l.total??(l.product.price??0)*l.quantity),0)
