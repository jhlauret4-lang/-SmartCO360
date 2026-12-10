# SmartCo Restaurant OS — POS32.9 à POS32.11

## POS32.9 — installation
Script `scripts/install-odoo.sh` : fournir ODOO_BIN (exécutable du commit V20 retenu), ODOO_CONF, ODOO_TEST_DB (préfixe smartco_test_), ODOO_ADDONS_PATH. Base jetable uniquement. Exécuter `npm ci` si lockfile disponible, sinon `npm install`, puis `npm run build`. Servir le frontend et les routes Odoo sous la même origine avec HTTPS et session authentifiée. Vérifier `/smartco/pos/alignment` et chaque projection. Aucun serveur Odoo ni Docker disponible ici.

## POS32.10 — frontend
LiveWorkspace présente 21 écrans métier en cartes responsives React/Tailwind, avec projections Odoo et accès aux opérations précédentes. Les autres écrans conservent les projections génériques. Les écrans historiques restent en mode démonstration explicite. Nouvelle transition cuisine avec état attendu ; pas de garantie de verrouillage concurrent. Aucun nouveau MDD. Les composants spécialisés historiques (panier, plan drag/drop, paiement, etc.) ne sont pas encore reconnectés individuellement. Les projections sont limitées à 50 lignes et ne sont pas des agrégats BI exhaustifs.

## POS32.11 — recette
Tests Odoo de présence du registre, unicité des mappings et interdiction de modification du journal. Recette intégrée manuelle dans tests/e2e-recipe.md : commande, préparation, paiement, stock, comptabilité, séparation sociétés. Les tests Odoo ne sont pas exécutés ici. La recette utilise le POS natif pour les transactions non exposées par SmartCo. Aucun paiement réel ni certification fiscale.

## Contrôles effectués
Syntaxe Python, bash et transpilation TSX des deux fichiers modifiés : OK. Pas de compilation npm complète, ni installation Odoo, ni tests navigateur ou E2E exécutés. Prochaine étape : instance V20 épinglée, audit des champs/ACL, API POS natives et reconnexion complète des composants historiques, tests de concurrence et isolation.
