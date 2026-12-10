# SmartCo Restaurant OS V0.40 — livraison de consolidation

Base cumulative V0.39. Aucun nouveau modèle métier ; extensions res.company et product.template. Odoo V20 non installé dans cet environnement.

| Wave | Livraison | Limite |
|---|---|---|
| POS37.1 | public-site.html, entrée Vite indépendante, comparateur, liens vers app | Hébergement et authentification à configurer |
| POS37.2 | Webhook Stripe test HMAC SHA256, fenêtre 300 s, lecture abonnement Stripe, projection société | Habilitations non appliquées, déduplication durable et gestion concurrence à terminer |
| POS38.1 | Création société admin, SIRET vérifié, verrou transactionnel | Pas de caisse, utilisateurs, fiscalité ni isolation validée |
| POS38.2 | Profil APE indicatif | Pas de provisionnement automatique des fonctions |
| POS39.1 | Flag équipement sur product.template, catalogue Odoo | Tarifs fournisseurs via product.supplierinfo natif à raccorder |
| POS39.2 | Devis brouillon sale.order et lignes natives, sélection React | Variantes multiples refusées, partenaire courant, prix et taxes à vérifier |
| POS40 | Script de charge HTTP lecture seule, protocole ci-dessous | Aucun test Odoo réel ni pilote |

## Configuration
- Construire avec npm install puis npm run build. Servir public-site.html et index.html ; proxy même origine vers Odoo. Ne pas exposer le provisionnement en production.
- Stripe : SMARTCO_STRIPE_TEST_KEY, SMARTCO_STRIPE_WEBHOOK_SECRET, SMARTCO_STRIPE_PRICE_ESSENTIEL, SMARTCO_STRIPE_PRICE_PRO, SMARTCO_STRIPE_PRICE_MULTISITES, SMARTCO_PUBLIC_ORIGIN. Endpoint /smartco/pos/stripe/webhook. Aucun secret frontend. Le checkout transmet company_id dans les métadonnées de l'abonnement. Ne pas utiliser l'état projeté comme autorisation tant que les contrôles d'habilitation ne sont pas livrés. Vérifier les courses de webhooks et l'association client/abonnement avant activation.
- SMARTCO_PROVISION_TEST=1 uniquement sur base isolée ; admin système requis. Le sudo est limité à la création/recherche société admin et au webhook signé. Préparer chart of accounts, fiscalité, entrepôt, caisse et groupes avant accès client.
- PIM : marquer les produits vendables smartco_restaurant_equipment. Utiliser product.supplierinfo pour prix fournisseurs, sans duplication. Devis non confirmé, pas de paiement.

## Recette bloquante POS40
1. Installer sur commit V20 épinglé, vérifier modèles/champs et ACL. Sauvegarder puis tester rollback.
2. Stripe test : signature invalide, rejeu, annulation, changement plan, événements désordonnés, deux souscriptions simultanées ; aucune activation sur simple retour checkout.
3. Provision : SIRET inconnu, double requête, utilisateur non admin, séparation société A/B ; vérifier absence d'accès croisé.
4. PIM : produit hors société, variantes, taxes, prix, devis brouillon, partenaire facturé. Vérifier ACL et non-duplication.
5. POS : commande, KDS, paiement test, stock, clôture, écritures équilibrées ; offline/rejeu ; conformité fiscale française avant production.
6. Charge lecture seule : python scripts/load-pilot.py https://STAGING/public-site.html --confirm-staging --requests 100 --workers 10. Cible indicative p95 < 500 ms et zéro erreur ; ajouter scénarios transactionnels authentifiés sur base jetable.
7. Pilote : restaurant volontaire, données fictives d'abord, formation, sauvegarde, procédure de retour arrière. Go/no-go signé par exploitant, intégrateur et référent fiscal.

## Vérifications locales
Compilation syntaxique Python réussie. Transpilation TSX vérifiée séparément ; build complet bloqué par dépendances npm absentes du cache. Aucun test réseau Stripe/Odoo, aucune certification fiscale. Ne pas déployer en production.
