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

## Suggestions de l'IA (mistral) — À VALIDER par le responsable du traitement ou le DPO

*Propositions générées localement, à vérifier puis recopier dans les rubriques ci-dessus.*

**⚠️ Alertes de minimisation**
- Le NIR ne doit être utilisé que dans les cas prévus par la réglementation (décret « cadre NIR »).
- L'accès aux coordonnées bancaires doit être restreint et tracé.

**Finalités et bases légales**
- Gestion des commandes clients → *contrat* — Nécessaire pour la fourniture de services ou de produits
- Gestion des factures clients → *contrat* — Nécessaire pour la fourniture de services ou de produits
- Gestion des paiements clients → *contrat* — Nécessaire pour la fourniture de services ou de produits

**Personnes concernées**
- Clients
- Employés de l'entreprise

**Destinataires**
- Services internes de l'entreprise
- Prestataires de services (par exemple, fournisseurs de services de paiement)

**Durées de conservation**
- Les coordonnées clients doivent être conservées pendant la durée du contrat et pendant une période de conservation raisonnable suivant la fin du contrat.

**Mesures de sécurité**
- Chiffrement des données sensibles
- Restriction d'accès aux données sensibles
- Audits réguliers de la sécurité des données
- Formation des employés à la protection des données

---
*Datacteur — aide à la conformité, à faire valider par le responsable du traitement ou le DPO.*
