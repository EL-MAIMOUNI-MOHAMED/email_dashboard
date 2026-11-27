import streamlit as st
import imaplib
import smtplib
import email
from email.header import decode_header
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
import re
from datetime import datetime

# Configuration de la page
st.set_page_config(page_title="Gestionnaire d'E-mails Avancé", layout="wide")

# --- FONCTIONS UTILITAIRES ---

def decoder_texte(texte):
    """Décode proprement les en-têtes d'e-mails (sujet, expéditeur)."""
    if not texte:
        return ""
    parties = decode_header(texte)
    resultat = ""
    for contenu, encodage in parties:
        if isinstance(contenu, bytes):
            resultat += contenu.decode(encodage or "utf-8", errors="replace")
        else:
            resultat += contenu
    return resultat

def extraire_corps(msg):
    """Extrait le texte brut du corps d'un e-mail."""
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain" and "attachment" not in str(part.get("Content-Disposition")):
                return part.get_payload(decode=True).decode(errors="replace")
    else:
        return msg.get_payload(decode=True).decode(errors="replace")
    return ""

def connexion_imap(serveur, port, email_user, mot_de_passe):
    mail = imaplib.IMAP4_SSL(serveur, port)
    mail.login(email_user, mot_de_passe)
    return mail

# --- BARRE LATÉRALE : CONNEXION ---
st.sidebar.header("Configuration du compte")
email_user = st.sidebar.text_input("Adresse E-mail", placeholder="exemple@gmail.com")
password = st.sidebar.text_input("Mot de passe d'application", type="password")

with st.sidebar.expander("Paramètres Serveurs (Gmail par défaut)"):
    imap_server = st.text_input("Serveur IMAP", value="imap.gmail.com")
    imap_port = st.number_input("Port IMAP", value=993)
    smtp_server = st.text_input("Serveur SMTP", value="smtp.gmail.com")
    smtp_port = st.number_input("Port SMTP", value=587)

st.title("Suite d'Automatisation d'E-mails")

if not email_user or not password:
    st.warning("Veuillez renseigner votre adresse e-mail et votre mot de passe d'application dans la barre latérale pour utiliser les fonctionnalités.")
    st.stop()

# --- ONGLETS DES 5 APPLICATIONS ---
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "1. 5 Derniers Non Lus",
    "2. Filtrage Avancé & Regex",
    "3. Envoi Personnalisé",
    "4. Archivage par Catégorie",
    "5. Système d'Alerte"
])

# ==============================================================================
# 1. RÉCEPTION ET AFFICHAGE DES 5 DERNIERS E-MAILS NON LUS
# ==============================================================================
with tab1:
    st.header("Les 5 derniers messages non lus")
    if st.button("Actualiser les non lus"):
        try:
            mail = connexion_imap(imap_server, imap_port, email_user, password)
            mail.select("INBOX")
            
            # Recherche uniquement les messages non lus (UNSEEN)
            status, messages = mail.search(None, "UNSEEN")
            email_ids = messages[0].split()
            
            if not email_ids:
                st.info("Aucun message non lu.")
            else:
                # Prendre les 5 derniers IDs et inverser pour avoir le plus récent en premier
                derniers_ids = email_ids[-5:][::-1]
                
                for e_id in derniers_ids:
                    # BODY.PEEK[] permet de lire sans marquer l'e-mail comme lu
                    _, msg_data = mail.fetch(e_id, "(BODY.PEEK[])")
                    msg = email.message_from_bytes(msg_data[0][1])
                    
                    sujet = decoder_texte(msg["Subject"])
                    expediteur = decoder_texte(msg["From"])
                    date_msg = msg["Date"]
                    
                    with st.container(border=True):
                        st.markdown(f"**Sujet :** {sujet}")
                        st.caption(f"**De :** {expediteur} | **Date :** {date_msg}")
            mail.logout()
        except Exception as e:
            st.error(f"Erreur de connexion : {e}")

# ==============================================================================
# 2. FILTRAGE AVANCÉ (CRITÈRES MULTIPLES + REGEX)
# ==============================================================================
with tab2:
    st.header("Filtrage Avancé et Expressions Régulières")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        filtre_exp = st.text_input("Expéditeur (contient)", placeholder="amazon.fr")
    with col2:
        filtre_sujet = st.text_input("Sujet (contient)", placeholder="Commande")
    with col3:
        filtre_date = st.date_input("Depuis la date", value=None)
        
    regex_motif = st.text_input("Expression régulière (Regex) dans le corps du message", placeholder=r"FAC-\d{4}|\b\d+[.,]\d{2}\s?€")
    
    if st.button("Lancer la recherche avancée"):
        try:
            mail = connexion_imap(imap_server, imap_port, email_user, password)
            mail.select("INBOX")
            
            # Construction de la requête IMAP
            criteres = []
            if filtre_exp:
                criteres.append(f'FROM "{filtre_exp}"')
            if filtre_sujet:
                criteres.append(f'SUBJECT "{filtre_sujet}"')
            if filtre_date:
                # Format requis par IMAP : DD-Mon-YYYY (ex: 01-Nov-2026)
                date_imap = filtre_date.strftime("%d-%b-%Y")
                criteres.append(f'SINCE "{date_imap}"')
                
            requete = " ".join(criteres) if criteres else "ALL"
            _, messages = mail.search(None, requete)
            email_ids = messages[0].split()
            
            resultats_trouves = 0
            # Limite aux 30 derniers correspondants pour la rapidité
            for e_id in email_ids[-30:][::-1]:
                _, msg_data = mail.fetch(e_id, "(BODY.PEEK[])")
                msg = email.message_from_bytes(msg_data[0][1])
                corps = extraire_corps(msg)
                
                # Filtrage Regex côté Python sur le corps
                match_regex = True
                extraits = []
                if regex_motif:
                    extraits = re.findall(regex_motif, corps)
                    if not extraits:
                        match_regex = False
                
                if match_regex:
                    resultats_trouves += 1
                    with st.expander(f"{decoder_texte(msg['Subject'])} — De : {decoder_texte(msg['From'])}"):
                        st.write(f"**Date :** {msg['Date']}")
                        if extraits:
                            st.success(f"Motifs Regex trouvés : {extraits}")
                        st.text(corps[:500] + ("..." if len(corps) > 500 else ""))
                        
            st.info(f"{resultats_trouves} message(s) correspondant(s) trouvé(s).")
            mail.logout()
        except Exception as e:
            st.error(f"Erreur lors du filtrage : {e}")

# ==============================================================================
# 3. ENVOI D'E-MAILS PERSONNALISÉS AVEC PIÈCE JOINTE
# ==============================================================================
def envoyer_email_personnalise(destinataire, prenom, nom, sujet, message_corps, fichier_joint=None):
    """Construit et envoie un e-mail personnalisé avec pièce jointe optionnelle."""
    msg = MIMEMultipart()
    msg["From"] = email_user
    msg["To"] = destinataire
    msg["Subject"] = sujet
    
    # Personnalisation du corps du message
    corps_final = f"Bonjour {prenom} {nom},\n\n{message_corps}\n\nCordialement."
    msg.attach(MIMEText(corps_final, "plain", "utf-8"))
    
    # Ajout de la pièce jointe si présente
    if fichier_joint is not None:
        part = MIMEBase("application", "octet-stream")
        part.set_payload(fichier_joint.read())
        encoders.encode_base64(part)
        part.add_header("Content-Disposition", f'attachment; filename="{fichier_joint.name}"')
        msg.attach(part)
        
    # Envoi via SMTP
    with smtplib.SMTP(smtp_server, smtp_port) as server:
        server.starttls()
        server.login(email_user, password)
        server.send_message(msg)

with tab3:
    st.header("Envoi d'e-mail personnalisé")
    with st.form("form_envoi"):
        dest = st.text_input("E-mail du destinataire")
        c1, c2 = st.columns(2)
        prenom = c1.text_input("Prénom")
        nom = c2.text_input("Nom")
        sujet_envoi = st.text_input("Sujet")
        msg_perso = st.text_area("Message personnalisé")
        piece_jointe = st.file_uploader("Joindre un fichier (optionnel)")
        
        soumis = st.form_submit_button("Envoyer l'e-mail")
        if soumis:
            if not dest or not sujet_envoi:
                st.error("Le destinataire et le sujet sont obligatoires.")
            else:
                try:
                    envoyer_email_personnalise(dest, prenom, nom, sujet_envoi, msg_perso, piece_jointe)
                    st.success(f"E-mail envoyé avec succès à {prenom} {nom} ({dest}) !")
                except Exception as e:
                    st.error(f"Échec de l'envoi : {e}")

# ==============================================================================
# 4. ARCHIVAGE PAR CATÉGORIE
# ==============================================================================
with tab4:
    st.header("Archivage automatique par catégorie")
    st.write("Crée un sous-dossier IMAP et y déplace les messages contenant un mot-clé dans le sujet.")
    
    col_cat1, col_cat2 = st.columns(2)
    with col_cat1:
        categorie = st.selectbox("Catégorie (Dossier cible)", ["Factures", "Personnel", "Projets", "Autre"])
        if categorie == "Autre":
            categorie = st.text_input("Nom du nouveau dossier")
    with col_cat2:
        mot_cle_archive = st.text_input("Mot-clé dans le sujet à archiver", placeholder="ex: facture")
        
    if st.button("Archiver les messages correspondants"):
        if not categorie or not mot_cle_archive:
            st.warning("Veuillez préciser la catégorie et un mot-clé.")
        else:
            try:
                mail = connexion_imap(imap_server, imap_port, email_user, password)
                
                # Création du dossier (ignore l'erreur s'il existe déjà)
                mail.create(categorie)
                
                mail.select("INBOX")
                _, messages = mail.search(None, f'SUBJECT "{mot_cle_archive}"')
                email_ids = messages[0].split()
                
                if not email_ids:
                    st.info("Aucun e-mail trouvé avec ce critère.")
                else:
                    for e_id in email_ids:
                        # Copie vers le dossier cible puis marquage pour suppression dans INBOX
                        res = mail.copy(e_id, categorie)
                        if res[0] == "OK":
                            mail.store(e_id, "+FLAGS", "\\Deleted")
                    mail.expunge()
                    st.success(f"{len(email_ids)} e-mail(s) archivé(s) dans le dossier '{categorie}'.")
                mail.logout()
            except Exception as e:
                st.error(f"Erreur d'archivage : {e}")

# ==============================================================================
# 5. SYSTÈME D'ALERTE SIMPLE
# ==============================================================================
with tab5:
    st.header("Système d'alerte par mot-clé")
    st.write("Vérifie les nouveaux messages non lus et envoie un e-mail d'alerte si un mot-clé critique est détecté.")
    
    mot_cle_alerte = st.text_input("Mot-clé déclencheur d'alerte", placeholder="URGENT")
    destinataire_alerte = st.text_input("E-mail recevant l'alerte", value=email_user)
    
    if st.button("Vérifier et déclencher les alertes"):
        if not mot_cle_alerte:
            st.warning("Veuillez entrer un mot-clé.")
        else:
            try:
                mail = connexion_imap(imap_server, imap_port, email_user, password)
                mail.select("INBOX")
                _, messages = mail.search(None, "UNSEEN")
                email_ids = messages[0].split()
                
                alertes_envoyees = 0
                for e_id in email_ids:
                    _, msg_data = mail.fetch(e_id, "(BODY.PEEK[])")
                    msg = email.message_from_bytes(msg_data[0][1])
                    
                    sujet = decoder_texte(msg["Subject"])
                    corps = extraire_corps(msg)
                    
                    # Vérification insensible à la casse dans le sujet ou le corps
                    if mot_cle_alerte.lower() in sujet.lower() or mot_cle_alerte.lower() in corps.lower():
                        contenu_alerte = (
                            f"Le mot-clé '{mot_cle_alerte}' a été détecté dans un nouvel e-mail.\n\n"
                            f"Expéditeur : {decoder_texte(msg['From'])}\n"
                            f"Sujet : {sujet}\n"
                            f"Extrait : {corps[:200]}..."
                        )
                        envoyer_email_personnalise(
                            destinataire_alerte,
                            "Admin",
                            "",
                            f"[ALERTE] Mot-clé '{mot_cle_alerte}' détecté",
                            contenu_alerte
                        )
                        alertes_envoyees += 1
                        
                if alertes_envoyees > 0:
                    st.warning(f"{alertes_envoyees} alerte(s) envoyée(s) à {destinataire_alerte} !")
                else:
                    st.success("Aucune menace ou mot-clé critique détecté dans les nouveaux messages.")
                mail.logout()
            except Exception as e:
                st.error(f"Erreur système d'alerte : {e}")