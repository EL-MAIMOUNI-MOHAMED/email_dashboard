# Suite d'Automatisation d'E-mails (Python & Streamlit)

Application web locale développée avec **Python** et **Streamlit** permettant d'automatiser la gestion, le filtrage, l'envoi et l'archivage d'e-mails via les protocoles **IMAP** et **SMTP**.

## Fonctionnalités

1. **Réception des 5 derniers e-mails non lus** : Affiche l'expéditeur, le sujet et la date des 5 messages non lus les plus récents sans modifier leur statut (lecture via `BODY.PEEK[]`).
2. **Filtrage avancé & Regex** : Recherche combinée par expéditeur, sujet et date, suivie d'un filtrage par expression régulière (`re`) dans le corps du message.
3. **Envoi d'e-mails personnalisés** : Formulaire d'envoi générant un message personnalisé (nom, prénom, corps) avec prise en charge des pièces jointes.
4. **Archivage par catégorie** : Création automatique de sous-dossiers IMAP (`Factures`, `Personnel`, `Projets`, ou personnalisé) et déplacement des e-mails correspondant à un mot-clé.
5. **Système d'alerte simple** : Analyse des messages non lus et envoi automatique d'un e-mail d'alerte lorsqu'un mot-clé critique est détecté.

## Prérequis

* **Python 3.8+**
* **Streamlit**
* Un compte e-mail compatible IMAP/SMTP (ex. Gmail, Outlook) avec un **mot de passe d'application** activé.

## Installation

1. Ouvrez un terminal dans le dossier du projet.
2. Installez Streamlit :

```bash
pip install streamlit