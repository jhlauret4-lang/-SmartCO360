# Qualification Restaurant & Bar POS — 10 décembre 2026

## Baseline et environnement

- Le ZIP `SmartCo-Restaurant-OS-V0.48.0-Codex-Audit (1).zip` est celui référencé par GitHub au démarrage. SHA-256 `ae105bd9d12c10a2384fac75372e30881e45e572071436ba71d4d45d24ce20fd`.
- Les 188 fichiers extraits ont été comparés octet pour octet au commit `c873b8be62f1f352b4380ddfc78cc7b05f7f0452`. Les travaux d’intégration se trouvent dans les commits suivants.
- Le diagnostic initial figure dans [l’audit Codex](docs/audit-codex/README.md). Il indiquait 173 tests Python verts et une qualification frontend et Odoo incomplète.
- Le frontend compile avec Node 22, React 19, TypeScript, Vite et Tailwind 4. Les écrans Restaurant utilisent également du CSS dédié.
- La qualification Odoo utilise une installation Community 20.0 et PostgreSQL dans la base de recette dédiée `smartco_test_marketplace_restaurant_pos`.
- Les scénarios responsive de l’application simulent les API Odoo. Le scénario staging vérifie à part le flux connecté et sa reprise après coupure.

## Résultats automatisés

| Contrôle | Résultat et commande |
|---|---|
| Dépendances et frontend | Node 22.23.5. Installation avec verrou npm, `npm run typecheck` et `npm run build` réussis. |
| Audit des dépendances | `npm audit` après mise à niveau de Playwright : 0 avis pour l’arbre résolu. |
| Python | `python3 -m unittest discover -s tests -p 'test_*.py'` : 173 réussis. Couverture statique mesurée de cette suite : 20 % (627 sur 3 175 instructions). Les contrôleurs et modèles Odoo relèvent de la recette ORM séparée. |
| Chromium et WebKit | `npm run test:responsive -- --workers=6` : 248/250 au premier passage. Deux délais dépassés sur WebKit, visuel 1440 et livraison 390. Livraison 390 réussie seule. Le contrôle visuel des 13 routes a repassé 4/4 sur le dernier build, deux résolutions par navigateur, avec un budget adapté aux 13 navigations. |
| Odoo ORM | 5 scénarios des deux addons passés sur Odoo 20 Community et PostgreSQL. Le rapport Odoo compte aussi 2 entrées du banc web, soit 0 échec et 0 erreur sur 7 entrées. |
| Playwright staging | 1 scénario réussi avec deux tablettes et le KDS, session Odoo authentifiée, interruption simulée du flux puis récupération. Transition KDS en écriture désactivée pour ce scénario. |
| API authentifiée et interface connectée | Le plan cuisine se lit et s’enregistre dans Odoo. Une révision périmée est rejetée et le plan persiste après rechargement. Le tableau Sofia Comptabilité lit les références de session du registre Odoo 20. |

L’audit du registre a trouvé 54 modèles sur les 59 candidats vérifiés pour 47 entrées de mapping. Les modèles de fidélité et `purchase.requisition` sont absents de cette installation. Le plan de salle utilise `floor_plan_layout` et les écritures de session utilisent `move_ids`. Ces constats portent sur les modules installés en recette.

## Recette des 13 captures

Les captures originales ont été consultées dans leur ordre d’archive et comparées à `addition.html` à 1440 × 900. Le test vérifie l’écran attendu et l’absence de débordement horizontal à 1440 et 390 px. Les fichiers d’origine incluent des plans d’appareils photo, des recadrages vidéo et des sous-titres. La comparaison de ce cycle est visuelle. La conformité pixel à pixel reste à signer après établissement de références normalisées.

| Référence | Parcours | Écarts observés |
|---|---|---|
| 01 | Commande à table | La navigation SmartCo change la largeur disponible et la densité des tuiles. |
| 02 | Plan de salle | Le nombre de colonnes visibles et le cadrage changent avec la largeur. |
| 03 | Encaissement | Les données fictives, les totaux et la position des actions diffèrent. |
| 04 | Click & Collect | Le visuel éditorial est devenu une carte exploitable avec une hiérarchie et des produits différents. |
| 05 | Réservation en ligne | Le formulaire et la sélection de tables remplacent la vue éditoriale. |
| 06 | Pilotage | Les cartes d’indicateurs sont présentes. La densité et l’échelle du graphe diffèrent. |
| 07 | Comptoir | Les groupes de canaux et cartes sont présents, avec une densité différente. |
| 08 | Comptoir, raccourcis | Le cadrage serré de la capture d’origine montre moins de cartes. |
| 09 | Bar express | La grille est présente. Les placements et couleurs de certaines tuiles diffèrent. |
| 10 | Commande par suites | Écran rétabli dans le sélecteur. Les couleurs de certains plats et la densité diffèrent. |
| 11 | Aperçu cuisine | Le volet et l’occultation sont présents, avec des proportions différentes. |
| 12 | Actions rapides | Le plateau d’actions reste horizontal. La disposition radiale de l’original reste à arbitrer. |
| 13 | Duplicata cuisine | Le volet détail est présent. La largeur et les textes fictifs diffèrent. |

## Anomalies corrigées

| Priorité | Anomalie | Correction |
|---|---|---|
| Haute | Contrôles d’accès de la baseline dans l’ancien format Odoo | Adaptation à `security/ir.access.csv` et aux règles Odoo 20. |
| Haute (compatibilité) | Sofia Comptabilité attendait `pos.session.move_id` | Lecture de `move_ids` et validation de la route authentifiée. |
| Haute (outillage) | Avis GHSA-7mvr-c777-76hp sur Playwright | Passage à Playwright 1.58.2 et contrôle npm audit. |
| Haute (données) | Les réglages cuisine connectés étaient enregistrés dans le navigateur | Plan stocké sur la configuration du POS dans Odoo. Contrôle de révision à la sauvegarde. La démonstration garde son stockage local. |
| Moyenne | La référence 10 ouvrait la liste Mes commandes | Vue par suites rétablie dans le sélecteur. |
| Moyenne | Des sélecteurs génériques faisaient échouer les tests Sofia et de demandes supervisées | Sélecteurs ciblés sur le libellé et la section attendus. |
| Faible | Des captures Playwright partageaient leurs fichiers entre navigateurs | Chemins d’artefacts isolés par test et navigateur. |

## Périmètres hors de cette recette

Les paiements réels, la certification fiscale, les imprimantes, les sondes, les prestataires et un appel réel jambonz exigent une recette dédiée. L’intégration distante de SmartCo 360 reste à tester. Les écritures du bureau de service restent conditionnées à la recette.
