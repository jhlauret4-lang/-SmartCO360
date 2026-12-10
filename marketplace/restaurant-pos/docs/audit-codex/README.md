# Audit récursif — état initial V0.48.0

Résultats de l’audit local du 9 décembre 2026.

- 173 tests unitaires Python réexécutés avec succès.
- Couverture Python : 26 % (2412 instructions mesurées, 1785 non couvertes). Les contrôleurs et modèles Odoo ne sont pas exécutés par cette suite.
- Mapping statique : 47 entrées de navigation, 57 modèles candidats, 7 parcours publics ; aucune validation de registre réel.
- Installation npm hors ligne : échec ENOTCACHED sur @playwright/test.
- Build officiel : échec au typecheck, dépendances React/types absentes. Le build Vite n’a pas été atteint.
- Playwright : commande test indisponible dans cet environnement ; aucun nouveau scénario exécuté.
- Aucun test Odoo/PostgreSQL réel, matériel ni fiscalité réelle exécuté.

Les journaux joints documentent ces constats. L’archive contient le code V0.48.0 inchangé et uniquement des ajouts documentaires pour Codex. L’audit adversarial complet et les corrections restent à réaliser.
