# SmartCo Restaurant OS — V0.47.6 — RM-W8

## Scope and implementation status / périmètre

Base cumulative V0.47.5. Le portail autonome `customer.html` utilise React 19 et Tailwind. Aucune nouvelle table ni champ Odoo. Aucun changement dans le moteur fiscal, prix, stock, paiement, fidélité ou POS. Les modules natifs sont candidats et doivent être qualifiés sur la branche installée. Les routes publiques sont désactivées par défaut et limitées à une seule base `smartco_test_*` et configuration POS explicitement désignée; ce n'est pas une ouverture en production.

| Wave | Réalisation | Limite |
|---|---|---|
| RM08.1 | Entrée Vite `customer.html`, route menu JSON, navigation mobile | Installation/build/recette non réalisés |
| RM08.2 | Noms et catégories traduits FR/EN selon langues POS; recherche et filtres, double restriction native + liste publique explicite | Ni images, descriptions, prix ni allergènes certifiés; disponibilité non confirmée. Commander via le parcours natif, demander allergènes au personnel. |
| RM08.3 | Formulaire date/heure/couverts/contact, fuseau restaurant, enregistrement dans inbox existante | Pas de créneau disponible garanti ni confirmation ni notification automatique; la revue humaine doit proposer table, durée, reconfirmer avec client puis suivre RM03. |
| RM08.4 | Lien consultation ou commande mobile comptoir natif, opt-in séparé; QR de table et QR dynamiques exclusivement Odoo | Aucun token table/order généré ni exposé par portail; aucun paiement SmartCo |
| RM08.5 | Mode `?mode=kiosk` avec contrôles plus larges, lien borne native réservé au cockpit gérant déjà existant | Affichage uniquement côté React; borne transactionnelle Odoo et TPE à qualifier |
| RM08.6 | Onglet informatif fidélité, détection des modèles natifs | Pas de solde, coupon ou promesse de remise; le POS natif fait autorité; aucun compte client créé |
| RM08.7 | Nom/couleur `pos.config`, manifeste dynamique, service worker réseau uniquement | Icône générique SmartCo, installabilité réelle et Safari non qualifiés; aucun cache de données ni offline |

## Dépendances natives et mapping

Voir `customer-mapping.json` pour les 7 parcours distincts des 46 entrées de navigation authentifiées. `pos_self_order` doit être installé pour la publication; disponibilité détectée dynamiquement. `self_order_available` et `available_in_pos` sont exigés, en complément des catégories POS et de la liste d'identifiants approuvés par le responsable de publication. Les noms et catégories proviennent d'Odoo; pas de copie locale des produits ni d'utilisation de `list_price` comme prix client. `pos.config.self_ordering_primary_color` et `self_ordering_available_language_ids` sont utilisés si présents. Le mode, les QR et les liens sont natifs. `loyalty.program`, `loyalty.card`, `loyalty.rule`, `loyalty.reward` restent la référence pour promotions et fidélité. Pour les réservations, `smartco.pos.channel.event` existant reçoit `rm-inbox:web`, avec la même infrastructure que WhatsApp et IVR; la revue peut créer une demande structurée `rm:web` uniquement de type réservation; RM03 traite ensuite les objets Calendar/table. Le contact ne doit pas être copié dans un champ libre public. Les comptes d'administration doivent avoir uniquement les droits nécessaires.

Sources publiques Odoo V20 consultées :
- https://www.odoo.com/documentation/20.0/applications/sales/point_of_sale/self_order.html
- https://github.com/odoo/odoo/blob/20.0/addons/pos_self_order/models/pos_config.py
- https://github.com/odoo/odoo/blob/20.0/addons/pos_self_order/models/product_product.py
- https://www.odoo.com/documentation/20.0/fr/applications/sales/point_of_sale/extra/pricing.html

## Paramètres serveur (jamais dans Vite ni dans le navigateur)

- `SMARTCO_CUSTOMER_ENABLED=1` : seulement base `smartco_test_*`, Odoo 20.
- `SMARTCO_CUSTOMER_USER_ID`, `SMARTCO_CUSTOMER_COMPANY_ID`, `SMARTCO_CUSTOMER_CONFIG_ID` : compte dédié non-superutilisateur avec groupe manager POS, société autorisée et établissement actif. Isoler compte et base de qualification. Ne jamais utiliser un compte partagé avec un utilisateur réel. Aucun ID de site choisi par le navigateur.
- `SMARTCO_CUSTOMER_PRODUCT_IDS=1,2,3` : exemples fictifs, à remplacer par les IDs Odoo effectivement approuvés pour publication; le serveur filtre aussi par disponibilité POS, catégories, société et flag natif libre-service. Ne pas publier des noms internes. Ce filtre de publication n'est pas un catalogue parallèle. Il ne garantit pas stock/horaires/snooze.
- `SMARTCO_CUSTOMER_NATIVE_LINK=1` : option explicite après qualification. Autorise uniquement la consultation ou mobile/comptoir, jamais le token d'une table, d'une commande ou de borne. Les vrais QR doivent être générés/imprimés dans le POS natif.
- `SMARTCO_CUSTOMER_BOOKING_ENABLED=1`, `SMARTCO_CUSTOMER_SECRET` (au moins 32 caractères aléatoires), `SMARTCO_CUSTOMER_ORIGIN=https://<hote>`, `SMARTCO_CUSTOMER_TIMEZONE=Europe/Paris` (exemple). Ne pas utiliser les valeurs de test en production. L'origine HTTPS doit correspondre exactement. Les demandes sont signées par jeton de 30 minutes lié à base/société/configuration; la signature n'est pas un mécanisme anti-bot ni une authentification client.
- Reverse proxy même origine : servir `/customer.html`, `/assets/`, `/customer-sw.js`, `/icon.svg`; transférer `/smartco/customer/*` et les routes natives Odoo requises vers l'instance explicitement choisie par hôte/dbfilter. Réserver `/smartco/pos/*`, `/web` et les routes admin aux contrôles d'accès habituels, ne pas exposer un backend interne sans audit. Ne pas journaliser corps, token ni données personnelles. HTTPS obligatoire. Ajouter rate limiting, protections anti-bot, limites de corps, rétention/purge des contacts et politique d'information RGPD avant toute ouverture externe. Sans ces protections laisser BOOKING_ENABLED=0. L'interface ne stocke ni contact ni jeton dans le stockage navigateur; pas de garantie de rejeu après rechargement ou expiration : contacter le restaurant avec référence si résultat incertain.

## API

`GET /smartco/customer/menu?lang=fr_FR` (langue facultative, doit être configurée). Renvoie nom, couleur, langues FR/EN configurées, produits publiés, catégories et indicateurs explicites de non-validation. Pas de prix ni stock, pas de secrets internes, pas d'identifiants de tables. Le lien natif facultatif peut contenir le token public de configuration en mode mobile/comptoir uniquement. `Cache-Control: no-store`.

`POST /smartco/customer/reservation` JSON strict `{token,request:{day,time,covers,contact,confirmed:true}}`, 4096 octets max, Origin HTTPS exact. Couverts 1..12, horizon 90 jours, fuseau explicite, heures ambiguës/inexistantes rejetées. Rejeu même référence/même contenu via la file existante; conflit si contenu différent. L'enregistrement ne réserve aucune table et ne crée aucune commande. Aucun paiement. Manager : Restaurant Management > Canaux clients > Boîte de réception IVR, WhatsApp et Web > Préparer la demande supervisée. Le contrôle de provenance exige le même canal/site et une demande de réservation; revue humaine nécessaire.

`GET /smartco/customer/manifest` manifeste JSON personnalisé; scope et start_url `/customer.html`, icône générique. Service worker ne met aucune donnée en cache. Pas d'activation autonome des commandes hors ligne.

## Vérifications et recette

Exécuté : `python scripts/check-mapping.py` (46 entrées, 52 candidats, 7 mappings publics), `python -m unittest discover -s tests -p 'test_*.py'` (98/98, 12 nouveaux), `python -m compileall -q odoo_addons edge scripts tests`, transpilation TypeScript syntaxique. `npm install --offline --ignore-scripts --no-audit --no-fund` échoue ENOTCACHED sur @playwright/test. Pas de build complet, typecheck complet, Playwright ou instance Odoo réelle exécutés dans cette passe. 8 nouveaux cas Playwright (7 formats avec API simulée et 1 refus) x 2 moteurs = 16 prévus. La suite doit être exécutée après lockfile et `npm ci`; elle vérifie recherche, filtre, lien natif, formulaire, absence de débordement, message de non-confirmation, absence de catalogue fictif sur erreur.

Recette d'intégration obligatoire : publication multi-société et tests négatifs cross-site; module et champs présents; nom/catégorie traduit; produit désactivé exclu; token falsifié/expiré et origine étrangère rejetés; deux requêtes simultanées/rejeu et conflit sur PostgreSQL; revue Web et réservation Calendar sans doublon; QR de table authentique; validation native des prix, disponibilités, taxes, allergènes et coupons; paiement réel seulement après qualification POS/fiscale; iPad Safari/Android et installation PWA. Tester aucun accès aux coûts, autres sites, table/order tokens, cartes fidélité ni informations clients.

## À poursuivre

RM-W9 agents Sofia Restaurant et RM-W10 franchise. Hors staging, la prochaine passe peut enrichir les contrats métier, les recommandations non transactionnelles et les interfaces supervisées sans prétendre activer le POS réel. Avant mise en service : terminer GO13–GO16, intégration React transactionnelle et validation fiscale.
