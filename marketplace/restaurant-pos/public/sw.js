self.addEventListener('install',()=>self.skipWaiting());self.addEventListener('activate',e=>e.waitUntil((async()=>{for(const k of await caches.keys())if(k.startsWith('smartco-shell-'))await caches.delete(k);await self.clients.claim();})()));
// UX45: network-only. Explicit offline failure, never cache Odoo responses or operational shell.
