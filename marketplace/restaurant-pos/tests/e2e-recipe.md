# Recette intégrée sur base jetable — non exécutée
1. Configurer société A, entrepôt, journal, taxes, produit stockable, caisse et mode espèces de test via Odoo natif. Ouvrir une session.
2. Créer commande via POS natif, vérifier identifiants et lignes dans le frontal connecté. Aucun doublon après actualisation.
3. Créer préparation liée à une ligne via ORM de test, vérifier queued → cooking → ready → served. Rejouer une transition obsolète : refus attendu.
4. Encaisser en espèces de test via POS natif, vérifier montant, état, paiement unique. Ne pas utiliser de carte réelle.
5. Vérifier mouvements et quantités selon configuration POS, clôturer session et contrôler écritures équilibrées et rapprochement.
6. Répéter avec société B et utilisateur limité à A : aucun accès aux objets B, y compris via identifiants directs. Vérifier refus CSRF et session expirée.
7. Couper réseau : aucune confirmation fictive. Vérifier reprise et absence de doublons avant toute activation Edge.
Chaque étape doit conserver les IDs Odoo, logs et résultat attendu/observé. Les étapes 2, 4, 5 utilisent le POS natif car les API SmartCo correspondantes restent incomplètes.
