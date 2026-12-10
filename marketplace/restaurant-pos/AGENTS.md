# SmartCo Restaurant OS — consignes Codex

## Objectif
Auditer puis corriger récursivement la souche cumulative V0.48.0 (POS00 à RM-W13). Préserver React 19, TypeScript, Tailwind, Odoo 20 Community comme source de vérité et Edge pour la résilience. Ne pas dupliquer les MDD natifs. Ne pas toucher à une base de production, aux paiements réels ni aux prestataires réels. Utiliser uniquement des fixtures et une base jetable.

## Ordre de travail
1. Inventorier tous les fichiers, routes, modèles, dépendances et écrans. Lire docs/ et docs/audit-codex/. Rechercher les doublons, routes historiques contournant les contrôles, erreurs de scope, CSRF, SSRF, signatures et fuites de secrets.
2. Reproduire les tests Python, augmenter la couverture des contrats et ajouter des tests d’intégration Odoo (ACL, règles multi-sociétés, routes, rollback et concurrence). Distinguer assertions locales et tests ORM/PostgreSQL réels.
3. Avec Node 22 et accès npm autorisé, générer et versionner package-lock.json avec npm install --package-lock-only, puis npm ci, npm run typecheck et npm run build. Examiner les vulnérabilités des dépendances sans modifier aveuglément les versions.
4. Installer Chromium et WebKit via npx playwright install --with-deps chromium webkit, puis npm run test:responsive. Réparer les régressions et mesurer les sept formats cibles. Ne pas assimiler les API simulées à des transactions réelles.
5. Auditer le registre d’une installation Odoo V20 Community épinglée. Vérifier les champs, modules et méthodes, en particulier POS, préparation, produits, stock, comptabilité, paiements et localisation France. Réutiliser les workflows natifs.
6. Vérifier Edge, déduplication, coupures, reprises et impression incertaine ; paiements et imprimantes physiques restent des recettes spécifiques. Vérifier les connecteurs signés, le RAG, la minimisation des données et la séparation des sociétés.
7. Exécuter tous les tests après chaque correction. Documenter les anomalies avec gravité, fichier, scénario, correction et preuve. Préserver les tests historiques. Produire un rapport final et un ZIP cumulatif.

## Conditions de sortie
Aucun contournement de test, aucune simulation présentée comme validation réelle, aucun changement fiscal non qualifié. Rapporter les blocages et le nombre exact de tests exécutés, le taux de couverture et les commandes utilisées. Ne pas activer les fonctionnalités désactivées par défaut sans recette dédiée.
