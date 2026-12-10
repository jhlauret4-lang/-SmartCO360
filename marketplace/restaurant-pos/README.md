# SmartCo 360 Marketplace · Restaurant & Bar POS

Module React 19 et Tailwind avec addons Odoo 20 Community. Dans ce répertoire, lancer `npm ci`, puis `npm run build` ou `npm run dev` avec Node 22. L’espace restaurateur est disponible à `/addition.html`. Le serveur d’exploitation présente les routes `/smartco/` et les parcours natifs Odoo sur la même origine.

Consulter le [rapport de qualification](TEST_REPORT.md), le [journal des modifications](CHANGELOG.md), les [prochains jalons](NEXT_WAVES.md) et le [contrat de la passerelle IVR/360](odoo_addons/smartco_ivr_bridge/README.md).

---

# SmartCo Restaurant OS — POS00–06 / v0.6
Prototype autonome, non fiscal, non destiné à encaisser. Node 22 : `npm install && npm run dev`; `npm run build` pour compiler. Déployer sous HTTPS à la racine. Données de démonstration volatiles.

## Intégration Odoo
Installer `odoo_addons/smartco_pos_core` sur une instance de test après validation du commit Community V20 et des dépendances. Proxy même origine `/smartco/` vers Odoo ; session Odoo préexistante et utilisateur POS autorisé. Le catalogue est en lecture seule, limité à 500 variantes. Pas de sudo. Vérifier les règles multi-sociétés et le groupe sur le commit retenu. Prix catalogue brut et somme indicative des taxes, pas un calcul TTC fiable. Ne pas utiliser pour facturer. Aucun secret dans le frontend. OAuth non implémenté : prévoir OIDC côté serveur, state/nonce/PKCE, cookies HttpOnly Secure SameSite, association utilisateur/tenant contrôlée côté serveur.

## Validation
Compilation non exécutée : dépendances npm absentes du cache. Aucun test sur Odoo réel. Aucun déploiement. PWA : cache shell expérimental, pas de synchronisation transactionnelle. Les rôles UI ne constituent pas une autorisation. Avant POS07 : tests de compilation, ACL, isolation tenant, mapping fiscal, pagination et tests d'intégration.

## V0.11
Voir docs/POS07-11.md pour le parcours opérationnel et les limites.

## V0.17
Voir docs/POS12-17.md. Prototype encaissement et Edge, non fiscal.

## V0.24
Voir docs/POS18-24.md pour les nouveaux modules de gestion et leurs limites.

## V0.32
Voir docs/POS25-32.md pour les nouveaux modules omnicanaux et leurs limites.

Voir docs/POS32.2-32.8.md pour le mode Odoo direct et ses limites.

### V0.46.0 GO06–GO12 (pré-recette)
Voir `docs/GO06-GO12.md`. CI GitLab avec génération initiale du lockfile (à commiter avant packaging), audit mapping et tests responsive. Le lien POS natif depuis SmartCo est limité à une base de test et ne constitue pas un encaissement React intégré. Production non qualifiée.


## V0.46.1 — Recette build
Voir docs/GO13-Build-Recette.md. Le lockfile est obligatoire dans GitLab CI. La pré-recette Chromium locale ne remplace pas le build Vite et la suite Playwright officielle.

## V0.47.0 — Restaurant Management
Voir `docs/RM-W0-W7.md` : matrice des 20 axes, lancement des huit lots RM, API interne de demandes supervisées (staging uniquement) et cockpit d'exceptions / statistiques. Aucun paiement, réservation confirmée ou commande réelle créé par RM. Index unique technique à qualifier sur Odoo/PostgreSQL ; pas de nouveau MDD métier. Build Vite et recette native non validés.

## V0.47.1
Voir [RM01–RM02](docs/RM01-RM02-V0.47.1.md) : adaptateur POS natif expérimental, désactivé par défaut.

## V0.47.2
Voir [RM03](docs/RM03-V0.47.2.md) : plan V20 natif, réservations supervisées staging, deltas et suites.

### V0.47.5 — RM06/RM07
Livraison, relevés déclaratifs et pilotage : voir `docs/RM06-RM07.md`. Import manuel staging uniquement, HMAC partenaires hors ligne, aucun webhook partenaire actif. Pas de rapprochement bancaire automatique. Les projections et le calcul des marges utilisent les données natives Odoo accessibles. Tests Python locaux réussis ; build officiel et recettes Odoo/Playwright non exécutés.

### V0.47.6 — RM-W8 Restaurant Customer
Entrée `/customer.html` : menu publié, demande de réservation supervisée, accès natif libre-service selon configuration, fidélité informative, PWA personnalisée. Désactivée par défaut. Voir `docs/RM-W8.md` et `docs/customer-mapping.json` pour le paramétrage, les limites et la recette.

## V0.47.7 — Sofia Restaurant Intelligence (RM-W9)
The Sofia navigation entry now opens seven read-only agents with Odoo-scoped indicators, evidence-linked rules, human review and local mission export. Optional server-side LiteLLM summary is disabled by default and restricted to authorized staging databases. See `docs/RM09.md`. No new MDD; production build and real Odoo/LLM acceptance remain pending.

## RM-W10 — V0.47.8
Franchise & Business Kit: see [docs/RM10.md](docs/RM10.md). Read-only network workspace; no new model.

## V0.48.0 — RM12 / RM13
Marketing workshop in Restaurant Management and document search in Sofia. See [RM12/RM13](docs/RM12-RM13.md) for native attachment approval, optional LiteLLM and campaign handoff. No external publication. RAG disabled by default.
