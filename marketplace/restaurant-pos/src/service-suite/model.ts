export type Zone = 'Salle principale' | 'Terrasse'
export type Channel = 'Serveur' | 'Borne' | 'QR'
export type Station = 'Chaud' | 'Froid' | 'Desserts' | 'Bar'
export type Stage = 'À préparer' | 'En préparation' | 'Prêt'
export type Booking = { id: string; table: number; name: string; size: number; start: number; duration: number; seated?: boolean }
export type Line = { id: string; product: string; quantity: number; option: string; stage: Stage }
export type Ticket = { id: string; table?: number; channel: Channel; at: number; lines: Line[]; paid: boolean; served?: boolean }
export type Service = { bookings: Booking[]; seated: Record<number, number>; turns: Record<number, number>; tickets: Ticket[] }
export const tables = [
  { id: 1, size: 2, zone: 'Salle principale' }, { id: 2, size: 4, zone: 'Salle principale' },
  { id: 3, size: 4, zone: 'Salle principale' }, { id: 4, size: 4, zone: 'Salle principale' },
  { id: 5, size: 6, zone: 'Salle principale' }, { id: 6, size: 2, zone: 'Salle principale' },
  { id: 7, size: 4, zone: 'Terrasse' }, { id: 8, size: 2, zone: 'Terrasse' }, { id: 9, size: 6, zone: 'Terrasse' },
] as const
export const products = [
  { id: 'pizza', fr: 'Pizza Margherita', en: 'Margherita pizza', description: 'Tomate, mozzarella, basilic', descriptionEn: 'Tomato, mozzarella, basil', price: 1400, station: 'Chaud', minutes: 14, options: ['Sans basilic', 'Extra mozzarella'], optionsEn: ['No basil', 'Extra mozzarella'] },
  { id: 'burger', fr: 'Burger maison', en: 'House burger', description: 'Cheddar, pickles, sauce maison', descriptionEn: 'Cheddar, pickles, house sauce', price: 1650, station: 'Chaud', minutes: 16, options: ['Sans oignon', 'Extra cheddar'], optionsEn: ['No onion', 'Extra cheddar'] },
  { id: 'salade', fr: 'Salade du jardin', en: 'Garden salad', description: 'Légumes de saison, vinaigrette', descriptionEn: 'Seasonal vegetables, vinaigrette', price: 1200, station: 'Froid', minutes: 8, options: ['Sauce à part'], optionsEn: ['Dressing on the side'] },
  { id: 'tiramisu', fr: 'Tiramisu', en: 'Tiramisu', description: 'Café, mascarpone, cacao', descriptionEn: 'Coffee, mascarpone, cocoa', price: 750, station: 'Desserts', minutes: 5, options: ['Sans cacao'], optionsEn: ['No cocoa'] },
  { id: 'citronnade', fr: 'Citronnade maison', en: 'Homemade lemonade', description: 'Citron pressé, menthe fraîche', descriptionEn: 'Fresh lemon, mint', price: 500, station: 'Bar', minutes: 4, options: ['Sans glace'], optionsEn: ['No ice'] },
] as const
export function product(id: string) { return products.find(item => item.id === id)! }
export const money = (cents: number, language = 'fr') => Intl.NumberFormat(language === 'fr' ? 'fr-FR' : 'en-IE', { style: 'currency', currency: 'EUR' }).format(cents / 100)
export const time = (stamp: number) => new Date(stamp).toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' })
export const minutes = (milliseconds: number) => Math.max(0, Math.floor(milliseconds / 60_000))
export const unique = () => globalThis.crypto?.randomUUID?.() ?? Math.random().toString(36).slice(2)
const key = 'smartco-service-suite-v1'
const initial = (now: number): Service => ({
  bookings: [
    { id: 'b1', table: 4, name: 'Camille Laurent', size: 4, start: now + 15 * 60_000, duration: 75 },
    { id: 'b2', table: 6, name: 'Alex Martin', size: 2, start: now + 38 * 60_000, duration: 75 },
    { id: 'b3', table: 5, name: 'Noa Bernard', size: 5, start: now + 57 * 60_000, duration: 90 },
  ],
  seated: { 2: now - 23 * 60_000, 3: now - 62 * 60_000 },
  turns: { 1: 1, 2: 1, 3: 2, 4: 1 },
  tickets: [
    { id: '101', table: 2, channel: 'Serveur', at: now - 9 * 60_000, paid: false, lines: [{ id: 'l1', product: 'burger', quantity: 2, option: '', stage: 'En préparation' }, { id: 'l2', product: 'salade', quantity: 1, option: '', stage: 'Prêt' }] },
    { id: '102', table: 3, channel: 'Serveur', at: now - 18 * 60_000, paid: false, lines: [{ id: 'l3', product: 'pizza', quantity: 2, option: '', stage: 'En préparation' }] },
  ],
})
export function load(): Service {
  try {
    const saved = localStorage.getItem(key)
    if (saved) return JSON.parse(saved) as Service
    const data = initial(Date.now())
    localStorage.setItem(key, JSON.stringify(data))
    return data
  } catch { return initial(Date.now()) }
}
export function save(data: Service) { try { localStorage.setItem(key, JSON.stringify(data)) } catch { /* session state still works */ } }
export function bookingOverlaps(booking: Booking, start: number, end: number) {
  return booking.start < end && booking.start + booking.duration * 60_000 > start
}
