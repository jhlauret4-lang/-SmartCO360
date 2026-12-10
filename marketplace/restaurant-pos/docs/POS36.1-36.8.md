# POS36.1–36.8 — consolidation cumulative

Odoo V20 Community demeure la cible. Aucun nouveau modèle. Aucun paiement simulé ne doit être transmis comme réel.

| Wave | Livraison | Recette restante |
|---|---|---|
| 36.1 | GET v36/status : visibilité réelle par modèle et méthodes bloquées | version, champs et ACL sur commit V20 épinglé |
| 36.2 | brouillon natif hérité de POS35 | utiliser le flux POS natif validé sur V20, taxes, modificateurs, table, validation |
| 36.3 | lecture paiements et transactions | preuve PSP, devise, montant, rapprochement natif, remboursements ; aucune activation |
| 36.4 | sélection achats et réceptions entrantes, vérification postcondition | quantités, lots, assistants, BOM et déstockage |
| 36.5 | sélection facture fournisseur, action_post et postcondition | clôture session et rapprochement, journaux et fiscalité |
| 36.6 | sélection ventes, confirmation native ; CRM et calendrier en lecture | réservation concurrente, consentement, livraison |
| 36.7 | outbox SQLite héritée | transport authentifié, unicité serveur par société et clé, empreinte payload, ACK après commit |
| 36.8 | cockpit React/Tailwind, sélecteurs Odoo, actualisation | tests navigateur et E2E réels |

## Contrats
GET /smartco/pos/v36/status : société active, nombre de lignes accessibles par modèle (pas une preuve de droit d’écriture), capacités sensibles bloquées.
GET /smartco/pos/v36/candidates?action=... : 100 objets maximum, société active et ACL natives, états admissibles.
POST /smartco/pos/transactions/execute : session Odoo, CSRF, action et record_id. Liste blanche. Savepoint et rollback si assistant ou postcondition incompatible. Ne pas rejouer automatiquement après timeout.

## Recette bloquante
Sur base isolée et commit V20 épinglé : créer deux sociétés et utilisateurs distincts, vérifier refus accès croisé ; confirmer achat puis réception avec quantités validées ; contrôler stock et valorisation ; poster facture et contrôler équilibre débit/crédit ; créer commande POS via flux natif, comparer taxes et total, obtenir preuve PSP sandbox, vérifier paiements, déstockage et clôture ; simuler timeout après commit, rejeu identique et conflit de clé ; vérifier absence de doublons. Ne pas activer les paiements ni la synchronisation automatique avant réussite. Les anciens endpoints et interfaces de démonstration restent présents : audit de sécurité global nécessaire.

## Limites
Pas d'instance Odoo accessible. Pas de garantie de compatibilité V20. Pas de nouveau connecteur PSP ni de transport Edge. Le cockpit complète les vues historiques, ne les remplace pas. Les méthodes natives sensibles restent désactivées. Les contrôles statiques ne constituent pas une recette fiscale ou transactionnelle.
