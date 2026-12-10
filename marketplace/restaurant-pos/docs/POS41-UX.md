# POS41 — Refonte ergonomique SmartCo Restaurant OS

## Analyse des références (ordre de transmission)
1. Ticket duplicata : distinction entre réimpression et ordre de production ; identifiant, table, couverts, date, opérateur, mention déjà envoyé.
2. Menu radial : raccourcis ticket, réclamer suite, envoyer ; limiter les gestes et éviter les actions accidentelles. SmartCo adopte une palette explicite plutôt qu'une copie du menu propriétaire.
3. Ticket suite 2 : la relance n'est pas une nouvelle vente ; conserver l'événement initial et la provenance.
4. Caisse séquencée : Direct / Suite 1 / Suite 2, compteur de quantité, temps de préparation, catalogue à droite.
5. Express : panier court, paiement immédiatement accessible, boissons et vins denses, sans table obligatoire.
6. Comptoir : choix du canal distinct de la table ; cartes par provenance.
7. Omnicanal : cartes regroupées, heure, numéro, serveur, quantité, montant ; filtre par préparation.
8. Reporting : CA, panier moyen, commandes, comparaisons temporelles ; isoler du service.
9. Réservation : mobile, date, heure, identité de l'établissement ; capacité à vérifier côté serveur.
10. Click & Collect : catalogue mobile, descriptions, prix, panier ; disponibilité et paiement côté serveur.
11. Encaissement : commande / carnet de sélection / ticket ; reste à payer et ventilation multi-moyens.
12. Salle : grille dense, zones, tables libres et occupées, couverts ; ne jamais déduire une table libre d'une projection incomplète.
13. Caisse : navigation latérale, catalogue coloré, prix en bas à droite, commande par suites.

## Design system
Fond #f5f6f7, encre #17243a, jaune SmartCo #ffdb45 pour sélection, menthe #e4f2ed pour salle. Pastels catégoriels avec texte sombre. Cibles tactiles 44 px minimum, cartes 92–118 px, grille adaptative, navigation latérale 88 px, catalogue et panier côte à côte sur tablette. Mobile : catégories horizontales, catalogue puis panier. Identité originale, pas de copie des logos, typographies ou illustrations concurrentes. Pas de validation pixel-perfect mesurée.

## Livraison
Touch41.tsx et touch41.css : neuf entrées du shell (Caisse/Serveur partagent le même composant). Mode démo isolé du mode Odoo, paniers en mémoire par table/canal, séquences, aperçu ticket, sélection d'articles, simulation d'envoi et paiement, formulaire réservation, catalogue retrait. Anciennes interfaces accessibles via Interfaces historiques. Le mode live réutilise projection, csrf et draft existants ; aucune mutation nouvelle. Extension de la liste de champs projetés pos_categ_ids si disponible. Pas de nouveau MDD.

## Mapping et limites
- Salle : restaurant.floor/table ; statut live inconnu tant que la relation commande/table n'est pas validée.
- Caisse : product.product, pos.category, pos.session, pos.order/line. Brouillon existant seulement ; table, canal, suites, options non transmis. Prix affiché indicatif, pas un montant fiscal.
- Cuisine : smartco.pos.preparation en lecture seule ; audit de l'équivalent natif nécessaire.
- Paiement : pos.payment ; lecture seule, simulation sans débit ni clôture.
- Réservation : calendar.event ; formulaire démo, pas de réservation réelle.
- Retrait : sale.order ; projection live, catalogue démo.
- BI : pos.order ; agrégats limités aux lignes retournées, pas un CA comptable.
- Comptoir : projection POS non filtrée par canal en live ; canaux distincts uniquement en démo.

## Waves de recette
UX41.1 : vérifier rendu 1366×1024, 1024×768, 390×844, contraste et focus ; tester sur iPad réel.
UX41.2 : audit champs Odoo V20, pagination, liaison table/commande, isolation société et droits.
UX41.3 : suites, modificateurs, transitions cuisine, impression Edge et duplicata idempotent.
UX41.4 : paiement fractionné natif, remboursements, clôtures, rapprochement et fiscalité.
UX41.5 : réservation atomique, menu public, click & collect et intégrations partenaires.
UX41.6 : BI sur agrégats serveur, comparaison périodes et filtres multi-sites.

## Recette réalisée
Transpilation syntaxique TSX et compilation syntaxique Python ; aucune compilation complète, capture navigateur, installation Odoo, test E2E ou validation fiscale. La V0.41 est un prototype ergonomique, non exploitable en production.
