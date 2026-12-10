# POS32.2–32.8 — intégration Odoo

Version cumulative, prototype non fiscal. Odoo direct par défaut : projection générique par écran, 50 lignes par modèle, aucun fallback automatique. Les anciens écrans ergonomiques restent en mode démonstration explicite. Proxy même origine et session Odoo nécessaires.

| Wave | Réalisé | Reste |
|---|---|---|
| 32.2 | Vérification de présence des modèles et champs projetés | Audit sur commit V20 réel, méthodes, modules optionnels |
| 32.3 | Contrat de projection POS | Flux natif de commande, paiement, session et fiscalité non implémentés |
| 32.4 | Confirmation native achat | Réception, inventaire, BOM, factures et comptabilité transactionnels |
| 32.5 | Création contact, confirmation vente, publication menu | Réservation, fidélité, livraison, PSP |
| 32.6 | Projection React/Tailwind en mode Odoo par défaut | Rebrancher chaque interface spécialisée, pagination, agrégats |
| 32.7 | Outbox SQLite durable, déduplication locale et ACK | Transport authentifié, déduplication serveur, reprise et conflits |
| 32.8 | Liste blanche modèles/champs/actions, CSRF, ACL natives, contexte société | Tests Odoo multi-sociétés, audit des modèles sans company_id, restrictions par établissement |

API GET /smartco/pos/projection?screen=... ; GET /smartco/pos/csrf ; POST /smartco/pos/command (form-urlencoded, csrf_token, action, record_id, value). Pas de sudo ni RPC arbitraire. Les modèles sans company_id dépendent des règles natives : isolation non certifiée. Ne pas exposer en production. Les commandes ne sont pas idempotentes côté serveur ; ne pas rejouer automatiquement. Aucun nouveau MDD métier ajouté. Les sept MDD antérieurs restent candidats à suppression si équivalent natif.

Recette requise : installer sur clone V20 épinglé, vérifier chaque modèle/champ et dépendance, tester utilisateurs non autorisés et sociétés A/B, vérifier actions natives et rollback, double soumission, panne réseau, absence de fuite de données. Vérifier également le service worker et le proxy. Aucun encaissement réel.

Contrôles locaux : test unitaire outbox, compilation syntaxique Python, transpilation TSX (pas de vérification de types ni build complet). Aucun test sur Odoo réel.
