# Passerelle SmartCo IVR et 360

Ce module Odoo 20 dépend de `smartco_pos_core` et de `rpc`.

## Mise en service

1. Dans Odoo, ouvrir **Point de Vente → Appels SmartCo → Numéros entrants** et associer chaque numéro E.164 à un établissement.
2. Donner au compte technique IVR le groupe **SmartCo IVR · Réception des appels**. Donner au compte technique côté 360 le groupe **SmartCo 360 · Lecture des appels**. Limiter chaque compte aux sociétés qu’il dessert.
3. Générer pour chaque compte une clé API Odoo de portée RPC. Le service tiers appelle le serveur Odoo en HTTPS avec `Authorization: Bearer …` et `Content-Type: application/json`. Stocker les clés côté serveur.
4. Si les applications accèdent à Odoo via un proxy, exposer les deux routes ci-dessous à leurs serveurs. Le proxy de prévisualisation SmartCo ne relaie pas ces routes.

## Contrat IVR

`POST /json/2/smartco.ivr.event/ingest`

```json
{"number":"+33123456789","call_id":"ivr-89a6","event_key":"start","topic":"booking","outcome":"received"}
```

Utiliser le numéro **appelé**, garder le même `call_id` pendant tout l’appel et choisir un `event_key` différent pour chaque changement d’état. Une relance envoie le même corps avec les mêmes identifiants. Si deux requêtes identiques arrivent simultanément et qu’une requête reçoit une erreur d’unicité, la réessayer avec le même corps. Un numéro sans routage actif est refusé.

Motifs acceptés : `unknown`, `booking`, `takeaway`, `information`. Issues acceptées : `received`, `transferred`, `closed`, `failed`. Si une réservation Odoo existe déjà, ajouter son identifiant `booking_id` dans un événement et utiliser un compte ayant accès à cette réservation. La passerelle ne crée aucune réservation.

## Contrat SmartCo 360

`POST /json/2/smartco.ivr.event/feed` avec `{}` pour les 100 événements les plus récents, ou `{"call_id":"ivr-89a6","limit":100}` pour une recherche ciblée. Le résultat inclut le restaurant, le motif, l’issue, la date de réception et le lien de réservation si le compte 360 peut la lire. L’indicateur `truncated` signale un résultat plafonné. Utiliser `route_id` et `call_id` pour regrouper les événements d’un appel, et `event_key` pour distinguer chaque événement.

Dans Odoo, **Point de Vente → Appels SmartCo → Journal des appels** montre les événements et les réservations liées. L’IVR et SmartCo 360 doivent chacun implémenter leur appel API. Le rattachement à une fiche client 360 dépendra de son mécanisme d’identification et du niveau de confiance fourni par l’IVR.

## Préparer Jamboz

Appeler les méthodes suivantes en `POST /json/2/smartco.ivr.event/<méthode>`. Tous les appels prennent le **numéro appelé** dans `number`. Le serveur Jamboz parle à Odoo avec le compte technique IVR. Une page web ou une application doit passer par son serveur pour éviter d'exposer la clé.

| Méthode | Champs supplémentaires | Résultat |
|---|---|---|
| `menu` | `after_id`, `limit`, `language`, `search` facultatifs | Produits POS paginés, descriptions, catégories, variantes, prix indicatifs et devise. Suivre `next_after_id` jusqu'à `null`. |
| `availability` | `start`, `stop` en ISO UTC, `covers` | Disponibilité indicative d'une table. |
| `create_booking` | Créneau et couverts, `call_id`, `request_key`, `confirmed: true` | Réservation Calendar confirmée ou créneau indisponible. Garder la référence et la révision renvoyées. |
| `booking_status` | `reference` | État, créneau, couverts et révision de la réservation Odoo. |
| `change_booking` | `reference`, nouveau créneau et couverts, dernière `revision`, `confirmed: true` | Réservation modifiée ou créneau indisponible. |
| `cancel_booking` | `reference`, `confirmed: true` | Réservation annulée et capacité libérée. |
| `handoff` | `call_id`, `event_key`, `topic` facultatif | Numéro de transfert configuré et journalisation de la demande. Jamboz effectue le transfert puis appelle `ingest` avec `outcome: "transferred"` ou `"failed"` selon le résultat. |
| `quote_pickup` | `lines: [{product_id, qty}]` | Chiffrage et taxes du POS pour les paniers pris en charge. |
| `request_pickup` | `lines`, `call_id`, `request_key`, `confirmed: true` | Demande de retrait dans Odoo, en attente de traitement. |
| `pilot_metrics` | `days` facultatif | Événements par issue pour le numéro, et réservations et demandes de retrait Jamboz pour l'établissement. |

Avant activation, renseigner le numéro de transfert et activer les réservations Calendar pour le restaurant pilote. Vérifier ses horaires de service dans Jamboz avant de proposer un créneau. Le contrôle Calendar vérifie les chevauchements et la capacité physique. Les moteurs de réservation spécialisés nécessitent leur propre connecteur. Jamboz doit vérifier l'identité de l'appelant avant de lui permettre de modifier ou d'annuler une réservation. Conserver les clés de relance et choisir un identifiant de demande distinct pour chaque réservation ou panier.

La carte inclut les produits complexes visibles dans le POS. Pour les produits marqués `needs_staff_review`, transférer à l'équipe pour les options ou le chiffrage. Les prix de la carte sont indicatifs. Le chiffrage natif exige une session POS ouverte et une liste de prix compatible. Une demande de retrait n'est ni encaissée ni annoncée comme acceptée.

Pour une interface vocale, faire lire à la synthèse les noms et descriptions utiles et conserver les identifiants Odoo dans le contexte de la conversation. Reformuler le créneau ou le panier reconnu et demander une confirmation explicite avant tout appel d'écriture. La passerelle ne traite ni l'audio ni les transcriptions.
