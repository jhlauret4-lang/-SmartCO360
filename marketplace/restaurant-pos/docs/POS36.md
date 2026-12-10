# POS36 — Connecteurs transactionnels Odoo

Version cumulative V0.36. Odoo est l'autorité métier ; React ne calcule pas les écritures. Aucun MDD ajouté. Les données de démonstration historiques restent séparées.

| Sous-wave | Livraison | Reste à valider |
|---|---|---|
| 36.1 | GET capabilities : méthodes détectées | version exacte, ACL et champs |
| 36.2 | brouillon natif hérité V35 | flux POS natif complet, taxes, prix, idempotence |
| 36.3 | contrôle lecture hérité | PSP, preuve bancaire, validation native |
| 36.4 | confirmation achat et validation réception assignée | lots, reliquats, unités, recettes |
| 36.5 | action_post facture fournisseur | clôture POS et rapprochement bancaire |
| 36.6 | confirmation vente native | réservation et CRM transactionnels |
| 36.7 | outbox héritée | transport authentifié, déduplication serveur |
| 36.8 | écran Transactions Odoo | recette E2E sur instance |

## Contrats
GET /smartco/pos/transactions/capabilities : session Odoo, société active, présence des méthodes (pas une preuve d'autorisation).
POST /smartco/pos/transactions/execute : formulaire csrf_token, action, record_id. Liste blanche stricte. Pas de sudo. Les ACL natives s'appliquent. Les actions exigeant un assistant sont annulées via savepoint et doivent être terminées dans Odoo. Pas de rejeu automatique. Vérifier l'état après un timeout. Les routes historiques restent disponibles ; auditer avant exposition.

## Recette bloquante
Sur base isolée V20 épinglée : créer deux sociétés et utilisateurs distincts, vérifier refus des identifiants étrangers et des actions sans droits ; confirmer achat puis réception assignée, vérifier stock.move et quant ; comptabiliser facture fournisseur et vérifier équilibre ; confirmer vente ; tester assistant de reliquat (rollback), double clic, perte réseau et états obsolètes. Vérifier les règles des modèles partagés et les droits des routes historiques. Tester ensuite le parcours natif POS, paiement et clôture sur matériel de test. Ne pas utiliser en production avant validation. Aucun paiement ni clôture n'est activé par ce lot.

## Installation
Reprendre scripts/install-odoo.sh sur une base de test, mettre à jour le module, installer les dépendances npm et lancer npm run build. Proxy même origine et session Odoo authentifiée requis. Le nouveau cockpit utilise les identifiants Odoo ; les sélecteurs métier spécialisés restent à connecter. Aucun test sur Odoo réel effectué.
