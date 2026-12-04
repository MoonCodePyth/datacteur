# Fiche de registre : Gestion des clients

*Créée le 2026-12-04, mise à jour le 2026-12-04.*

## Acteurs
- **Responsable du traitement** : À COMPLÉTER
- **Délégué à la protection des données** : À COMPLÉTER

## Finalités
- Gestion des commandes clients

## Base légale
- À COMPLÉTER

## Personnes concernées
- À COMPLÉTER (ex. clients, salariés, prospects)

## Catégories de données personnelles (détectées par Datacteur)

| Catégorie | Données | Colonnes | Sensibilité |
|---|---|---|---|
| Coordonnées (e-mail, téléphone) | Adresse e-mail, Numéro de téléphone | clients_demo.csv → email<br>clients_demo.csv → telephone | standard |
| Informations d'ordre économique et financier | Coordonnées bancaires (IBAN) | clients_demo.csv → iban | élevée |
| Numéro de sécurité sociale (NIR) | Numéro de sécurité sociale (NIR) | clients_demo.csv → num_secu | élevée |
| État civil, identité, données d'identification | Adresse postale, Nom, prénom | clients_demo.csv → nom<br>clients_demo.csv → prenom<br>clients_demo.csv → ville | standard |

## Destinataires
- À COMPLÉTER

## Transferts hors Union européenne
- À COMPLÉTER (oui / non, pays, garanties)

## Durées de conservation
- À COMPLÉTER

## Mesures de sécurité
- À COMPLÉTER

## Points de vigilance
- Minimisation : un NIR dans un traitement « Gestion des clients » est inhabituel. Sauf obligation légale précise, ces données ne devraient pas être collectées : envisager de supprimer la colonne.
- Le NIR ne peut être utilisé que dans les cas prévus par la réglementation (décret « cadre NIR ») : vérifier que ce traitement en fait partie.
- Coordonnées bancaires : accès à restreindre et à tracer.

## Sources analysées
- clients_demo.csv

## Suggestions de l'IA (mistral-nemo) — À VALIDER par le responsable du traitement ou le DPO

*Propositions générées localement, à vérifier puis recopier dans les rubriques ci-dessus.*

**⚠️ Alertes de minimisation**
- Le NIR ne semble pas nécessaire pour la gestion des commandes clients. Il est recommandé de supprimer la colonne num_secu.

**Finalités et bases légales**
- Gestion des commandes clients → *contrat* — Le traitement des données est nécessaire pour l'exécution du contrat de vente.

**Personnes concernées**
- Les clients de l'entreprise

**Destinataires**
- Le service commercial
- Le service administratif
- Le prestataire de service informatique

**Durées de conservation**
- Les données seront conservées pendant la durée de la relation contractuelle avec le client et pendant 5 ans après la fin de cette relation, conformément aux règles fiscales et comptables.

**Mesures de sécurité**
- Les données sensibles telles que les coordonnées bancaires et le NIR seront cryptées au repos et en transit.
- Les accès aux données seront restreints et tracés pour limiter les risques d'utilisation abusive.
- Des sauvegardes régulières seront effectuées pour garantir la disponibilité des données.
- Des mesures de formation et de sensibilisation seront mises en place pour les employés ayant accès aux données.

---
*Datacteur — aide à la conformité, à faire valider par le responsable du traitement ou le DPO.*
