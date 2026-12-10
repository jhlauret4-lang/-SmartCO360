# POS32.1 — Alignement Odoo Community V20

Contrat cible, non validé sur une instance V20. Les anciens écrans restent en mode démonstration local. Aucun basculement automatique ni migration des données navigateur.

| Écran | Modèles | Opération cible |
|---|---|---|
| Accueil | pos.config,pos.session,pos.order | Lecture agrégée |
| Plan de salle | restaurant.floor,restaurant.table | CRUD natif |
| Caisse | pos.order,pos.order.line,product.product | Flux POS natif |
| Serveur | pos.order,pos.order.line,restaurant.table | Flux POS natif |
| Cuisine | pos.order.line,smartco.pos.preparation | Transitions de préparation |
| Encaissement | pos.order,pos.payment,pos.payment.method | Validation POS native |
| Sessions | pos.session | Ouverture et clôture natives |
| Fiscalité | pos.order,account.move,smartco.pos.audit.event | Journal complémentaire non certifié |
| Edge | smartco.pos.edge.event,pos.order | Réception idempotente à finaliser |
| Matériel | pos.config,smartco.pos.device | Configuration périphérique |
| Établissement | res.company,pos.config | Extension établissement |
| Produits | product.template,product.product | CRUD natif |
| Catégories | pos.category | CRUD natif |
| TVA & tarifs | account.tax,product.pricelist | CRUD natif |
| Utilisateurs | res.users,res.groups,hr.employee | Administration native |
| Connexion Odoo | res.company | Diagnostic session, aucun secret navigateur |
| Réservations | calendar.event,res.partner,restaurant.table | Extension calendrier |
| Stocks | stock.quant,stock.move,stock.warehouse | Inventaire et mouvements natifs |
| Recettes | mrp.bom,mrp.bom.line,product.product | Nomenclatures natives |
| Achats | purchase.order,purchase.order.line,stock.picking | Workflow achat natif |
| Factures | account.move,account.move.line | Factures fournisseurs natives |
| Finance | account.move,account.payment,account.bank.statement.line | Agrégats comptables |
| Personnel | hr.employee,hr.attendance,smartco.pos.shift | Planning complémentaire |
| CRM | res.partner,crm.lead,pos.order | Contacts et historique natifs |
| Fidélisation | loyalty.program,loyalty.card,loyalty.rule,loyalty.reward | Modules natifs si installés |
| Menu digital | product.template,pos.config,smartco.pos.menu.item | Publication par établissement |
| Click & Collect | sale.order,sale.order.line,pos.order | Commande native et canal |
| Livraison | sale.order,stock.picking,smartco.pos.channel.event | Événements prestataires |
| Paiement digital | pos.payment,payment.transaction | Prestataire et rapprochement natifs |
| Franchise | res.company,pos.config | Multi-société natif |
| Business Intelligence | pos.order,pos.payment,sale.order,account.move | Agrégats sans duplication |
| Roadmap |  | Documentation uniquement |

## Extensions
Sept modèles complémentaires proposés, trois extensions natives. Vérifier les modules de préparation et de planning disponibles avant activation pour éviter les doublons. Les droits sont limités aux gestionnaires POS et aux sociétés autorisées. Le journal append-only ORM ne constitue pas une conformité fiscale.

## Recette bloquante
Installer sur un clone V20 épinglé, vérifier champs et dépendances, ACL multi-société, puis implémenter les commandes métier natives (pas de CRUD générique), idempotence SQL et synchronisation Edge. Remplacer les stores locaux par des projections et files de commandes; interdire la mutation locale en production. Tester prix, TVA, clôture, remboursements et rapprochement. Les événements externes ne sont pas encore dédupliqués. Aucun test Odoo effectué.
