# GO13 — Build et recette responsive, V0.46.1

## Résultat (8 décembre 2026)

- `npm install --fetch-retries=0 --fetch-timeout=5000 --no-audit --no-fund` : échec EAI_AGAIN registry.npmjs.org (résolution DNS), aucun lockfile généré.
- `npm run build` : échec code 2, TypeScript ne trouve pas react et react/jsx-runtime ni les types JSX. Vite ne s'exécute pas. Ce diagnostic ne permet pas de conclure à l'absence d'erreurs de types dans le projet.
- `npm run test:responsive` : échec (runner @playwright/test absent ; commande test inconnue). Le serveur HTTP local est également bloqué par Chromium dans cet environnement.
- Pré-recette alternative locale : transpilation TypeScript 5.8.3, runtime authentique React/ReactDOM 19.1.1 issu des composants installés de Playwright, compilation CSS par Tailwind 4.1.10. Chargement du code applicatif dans un document local via Playwright Python 1.57.0 et Chromium 144.0.7559.96, sans serveur ni réseau. Ce montage de diagnostic n'est pas le build Vite officiel. Aucun runtime de diagnostic n'est distribué dans le ZIP.
- 42/42 contrôles de rendu réussis : 6 écrans x 7 viewports, données de test non vides injectées en mémoire (aucune connexion Odoo). Vérifications : navigation, affichage de la commande de test, réponse audit, absence de débordement horizontal du document, bouton de navigation >= 44 px, absence d'erreur JavaScript non capturée. Voir `GO13-responsive-chromium.json`.
- WebKit non installé : 42 scénarios supplémentaires non exécutés. Aucun iPad physique testé. Ces contrôles ne valident ni la totalité des 45 écrans ni le cycle transactionnel POS.
- Mapping statique : 45 entrées, 47 MDD candidats ; tests Python 10/10.

## Correctifs intégrés

Suite Playwright TypeScript : fixtures non vides, vérification de contenu et des erreurs JS, contrôle de l'audit Odoo ; CI GitLab impose `npm ci` et refuse un lockfile absent. Aucun changement de MDD ni du moteur transactionnel.

## Exécution officielle sur un runner autorisé avec accès npm

```sh
# une seule fois : initialisation du lockfile
npm install
# commiter package-lock.json avec le projet
npm ci
npm run build
npx playwright install --with-deps chromium webkit
npm run test:responsive
```

La release reste bloquée tant que `npm run build` et les 84 scénarios Playwright officiels ne passent pas. Ensuite, tester le staging Odoo, puis les terminaux physiques.
