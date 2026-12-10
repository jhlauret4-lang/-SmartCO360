# SmartCo Restaurant OS V0.35 — lot pilote

## POS32.12–14
- Endpoint brouillon natif expérimental, session ouverte, catalogue POS, tarif serveur, ACL natives. Aucun paiement, validation finale ou déstockage forcé. Contrat de création et fiscalité à vérifier sur V20. Pas de clé d’idempotence serveur : ne pas rejouer automatiquement.
- Caisse/serveur : nouvelle grille tactile React/Tailwind, panier transitoire, sélection de session, création du brouillon. Plan de salle historique, modificateurs et KDS non reconnectés intégralement.
- Contrôle lecture seule d’une commande : état, montants, liens paiements, stocks, comptabilité selon champs disponibles. Ne constitue pas une validation comptable.

## POS33–34
- Sofia : constructeur de brief local, aucun LLM appelé. Agents rentabilité, stocks, achats, service, CRM. Contrats lecture seule et validation humaine.
- WhatsApp et Jambonz : contrats JSON uniquement. À implémenter : signatures, secrets serveur, consentement, déduplication, transfert humain, création de réservation native, tests sandbox. Aucun webhook actif.

## POS35
- Script preflight, installation Odoo héritée. Pilote sur base isolée, commit Odoo épinglé, sauvegarde/restauration, TLS, ACL, tests de charge, observabilité, certification fiscale et PSP avant exploitation. Pas de déploiement effectué.
- Recette bloquante : créer session, commander, vérifier prix/taxes, envoyer cuisine, autoriser paiement PSP, clôturer via flux natif, contrôler stock et écritures équilibrées, tester doublons et sociétés. Aucun test réel sans instance.
