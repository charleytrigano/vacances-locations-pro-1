"""
Page Documentation — Guide utilisateur intégré à l'application.
"""
import streamlit as st
import base64
import os


def show():
    st.title("📖 Documentation")
    st.caption("Guide utilisateur complet — Vacances-Locations Pro v3.2")

    st.markdown("""
    <style>
    div[data-testid="stButton"] button {
        text-align:left !important;
        background:var(--bg-card,#F8FBFF) !important;
        border-left:4px solid #1565C0 !important;
        border-top:none !important;
        border-right:none !important;
        border-bottom:1px solid #E3F2FD !important;
        border-radius:0 6px 6px 0 !important;
        color:var(--text-primary,#333) !important;
        padding:8px 14px !important;
        margin-bottom:2px !important;
        font-size:14px !important;
    }
    div[data-testid="stButton"] button:hover {
        background:var(--bg-info,#E3F2FD) !important;
        border-left:4px solid #0D47A1 !important;
    }
    </style>
    """, unsafe_allow_html=True)

    # ── Bouton téléchargement Word ────────────────────────────────────────
    doc_path = os.path.join(os.path.dirname(__file__), "..", "static", "README_VacancesLocationsPro.docx")
    if os.path.exists(doc_path):
        with open(doc_path, "rb") as f:
            doc_bytes = f.read()
        st.download_button(
            label="⬇️ Télécharger le guide complet (Word)",
            data=doc_bytes,
            file_name="README_VacancesLocationsPro.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            type="primary",
        )
        st.divider()

    # ── Sélecteur de section ─────────────────────────────────────────────
    SECTIONS = [
        "⭐ Nouveautés 2026 (DEC)",
        "1. Introduction",
        "2. Modules",
        "3. Réservations",
        "4. Calendrier",
        "5. Analyses",
        "6. Messages & Modèles",
        "7. Tarifs",
        "8. Fiscal LMNP",
        "9. Revenus & Pricing",
        "10. Sécurité",
        "11. Configuration",
        "12. FAQ",
    ]
    # Lire la navigation par bouton
    _nav = st.session_state.pop("_doc_nav", None)
    _default_idx = SECTIONS.index(_nav) if _nav and _nav in SECTIONS else 0
    section = st.selectbox("📑 Aller à la section", SECTIONS,
                            index=_default_idx, key="doc_section")
    st.divider()

    # ─────────────────────────────────────────────────────────────────────
    # ⭐ NOUVEAUTÉS 2026 (DÉCEMBRE)
    # ─────────────────────────────────────────────────────────────────────
    if section == "⭐ Nouveautés 2026 (DEC)":
        st.subheader("⭐ Nouveautés 2026 (décembre)")
        st.markdown("""
Fonctionnalités ajoutées ces dernières semaines. **Cliquez sur chaque bloc pour voir le détail.**
""")

        with st.expander("🤖 Intégration Muse.ai — Import automatique des réservations", expanded=True):
            st.markdown("""
**Muse.ai surveille ta boîte Gmail et les extranets Airbnb/Booking, toutes les heures.**

Dès qu'une nouvelle réservation arrive (ou qu'une est annulée/modifiée), Muse l'envoie
automatiquement dans LodgePro via une API sécurisée :

- Nouvelle résa → insertion automatique dans la base (colonne `source_import = 'muse'`)
- Annulation → marquée `annulee = true` (gardée pour l'historique, exclue du dashboard)
- Modification → mise à jour sans doublon

**Gestion :** menu **🔑 Tokens API** (admin uniquement)
- Onglet « 📋 Tokens existants » : liste des tokens actifs/révoqués
- Onglet « ➕ Nouveau token » : créer un nouveau token (affiché 1 fois)
- Onglet « 📊 Journal des appels » : voir tous les appels reçus (200/401/403)

**Anti-doublon :** basé sur (plateforme + numero_reservation). Si Muse renvoie
la même résa 2 fois, elle est mise à jour, pas dupliquée.
""")

        with st.expander("📱 Notifications Pushover sur ton téléphone"):
            st.markdown("""
À chaque nouvelle réservation reçue par Muse (ou annulation), tu reçois instantanément
une notification sur ton téléphone via l'app Pushover :

```
🏖️ Nouvelle résa — Villa Tobias
👤 Nom du client
📋 Airbnb
📅 2027-11-05 → 2027-11-08
💶 350 € brut
```

**Filtrage automatique :** les tests (numéros commençant par `TEST_*` ou `DEBUG_*`)
ne déclenchent PAS de notification pour éviter le spam.

**Configuration :** les secrets `PUSHOVER_API_TOKEN` et `PUSHOVER_USER_KEY` sont
stockés côté Supabase Edge Functions.
""")

        with st.expander("📨 Historique des messages envoyés"):
            st.markdown("""
Nouveau menu **📨 Historique msgs** (admin uniquement) qui trace **TOUS** les envois :

- **Emails** (via Brevo)
- **SMS** (via Brevo)
- **WhatsApp** (via Twilio)
- **Notifications Pushover**

**Filtres disponibles :** canal, propriété, statut (envoyé/échec), période (7/30/90/365 jours).

**Métriques automatiques :** nombre d'envois par canal sur les 30 derniers jours
+ nombre d'échecs à surveiller.

**Détail d'un envoi :** destinataire, propriété liée, réservation liée, contenu
complet (HTML rendu pour les emails), erreur éventuelle.

*Seuls les envois à partir du 23/12/2026 sont tracés (historique non rétroactif).*
""")

        with st.expander("🛡️ Sauvegarde automatique quotidienne"):
            st.markdown("""
**Système de backup à 3 niveaux :**

1. **GitHub** — ton code est versionné en continu sur `charleytrigano/vacances-locations-pro-1`

2. **Supabase → GitHub Actions** — tous les jours à **3h du matin** (heure Paris),
   un workflow exporte toutes les tables en CSV + JSON et les ZIP dans
   `backups/YYYY-MM-DD/` sur ton repo. Rétention 30 jours.

3. **Script Windows local** — `sync_lodgepro.bat` à double-cliquer pour synchroniser
   `D:\\LODGEPRO\\Scripts github` avec GitHub. Peut être planifié dans le
   Planificateur de tâches Windows pour tourner automatiquement.

**Page dédiée :** menu **💾 Sauvegarde** avec :
- Historique des backups auto
- Bouton « Backup complet ZIP » instantané
- Export table par table en CSV
- Export complet Excel
- Lien de téléchargement du script Windows

En cas de catastrophe Supabase : tu télécharges le dernier ZIP depuis GitHub,
tu crées une nouvelle base Supabase, tu réimportes chaque CSV → 10 minutes.
""")

        with st.expander("📊 Dashboard — 1 tableau par propriété"):
            st.markdown("""
**Vue d'ensemble admin améliorée :**
- Tableau récapitulatif de toutes tes propriétés (réservations, nuitées, CA brut, prix net, taux occupation)
- Section « 🗓️ Prochaines réservations » avec **UN tableau par propriété** (plus de mélange chronologique)

**Vue propriétaire :**
- Chaque propriétaire ne voit que **ses** réservations (via son code d'accès)
- Si plusieurs propriétés accessibles : filtre dans la sidebar

**KPIs corrigés :**
- Taux d'occupation plafonné à 100% (plus de 215% absurde)
- Pas de « ? » à la place des noms de propriétés
""")

        with st.expander("📋 Réservations — KPIs dynamiques + colonne Propriété"):
            st.markdown("""
Dans la liste des réservations :

**Nouvelle colonne « 🏠 Propriété »** entre l'ID et le nom du client, pour distinguer
visuellement Villa Tobias de Le Turenne.

**10 KPIs en haut de la page**, recalculés en temps réel selon les filtres (propriété,
année, plateforme, paiement) :

- Ligne 1 : 📅 Réservations · 🌙 Nuitées · 💰 CA Brut · 💵 Prix Net · 📈 Revenu/nuit
- Ligne 2 : 🔖 Commissions · 💳 Frais CB · 🧹 Ménage · 🏡 Taux occupation · 💶 Panier moyen

**Toggle « 🚫 Afficher annulées »** en haut : par défaut masquées, cocher pour voir.
""")

        with st.expander("🔑 Codes d'accès — Rappel"):
            st.markdown("""
Chaque propriété a son propre code d'accès, stocké dans la colonne `mot_de_passe`
de la table **proprietes** en base.

| Type de code | Qui | Résultat |
|---|---|---|
| **Code admin** | Toi (propriétaire de Villa Tobias, ID 2) | Voit toutes les propriétés + pages admin |
| **Code propriétaire** | Propriétaires individuels | Voient uniquement leur propriété |
| **Code démo** | Prospects / tests | Mode démo particulier ou pro |

**Pour consulter ou modifier un code** : connecte-toi en admin, va dans 🏠 Propriétés,
sélectionne la propriété, modifie le champ « Mot de passe ».

**Pour tester en tant que propriétaire** : déconnecte-toi, puis tape le code voulu
sur le splash.

⚠️ **Ne jamais écrire les codes en clair dans un chat, un email ou un fichier
versionné sur GitHub.**
""")

        with st.expander("🔒 Sécurité — RLS activée"):
            st.markdown("""
Les 23 tables Supabase ont désormais **Row Level Security activée** :
- Ton app utilise la clé `service_role` (qui bypass RLS) → tout continue de fonctionner normalement
- Les clés `anon`/`publishable` ne peuvent rien lire → fuite neutralisée
- Alerte Supabase « table accessible publiquement » résolue

**Clé service_role Supabase** : stockée dans Streamlit Secrets sous `SUPABASE_KEY`.
Format : `sb_secret_...`. **Ne JAMAIS la partager en chat ou par email.**

**Rotation** : pas obligatoire. En cas de suspicion de fuite → régénérer dans
Supabase Dashboard → Settings → API Keys.
""")

        st.divider()

    # ─────────────────────────────────────────────────────────────────────
    # 1. INTRODUCTION
    # ─────────────────────────────────────────────────────────────────────
    if section == "1. Introduction":
        st.subheader("1. Introduction")

    st.markdown("""
**Vacances-Locations Pro** est une application web de gestion locative développée avec Streamlit.
Elle centralise la gestion complète de vos locations saisonnières : réservations, finances, fiscalité,
communication clients et tarification.

| | |
|---|---|
| 🏖️ **Propriétés** | Le Turenne — Bordeaux · Villa Tobias — Nice |
| 🛠️ **Technologies** | Python / Streamlit · Supabase · GitHub · Brevo · Claude API |
| 🌐 **URL** | https://vacances-locations-pro-iqmuq8xq9g3kxgw6n8ogpv.streamlit.app |
| 👤 **Développeur** | Charley Trigano — 2026 |
""")

    st.info("💡 **Accès** : un mot de passe global est demandé à l'ouverture. Chaque propriété peut avoir son propre mot de passe supplémentaire.")

    st.divider()

    # ─────────────────────────────────────────────────────────────────────
    # 2. MODULES
    # ─────────────────────────────────────────────────────────────────────
    if section == "2. Modules":
        st.subheader("2. Vue d\'ensemble des modules")

    modules = [
        ("📊", "Dashboard",          "Tableau de bord : KPIs, alertes, activité récente, calendrier mini"),
        ("📋", "Réservations",        "Liste, saisie, modification, suppression. Recherche par nom client"),
        ("📅", "Calendrier",          "Vue mensuelle, semaine, Gantt, blocage dates, tableau du mois + totaux"),
        ("📈", "Analyses",            "Bilan annuel + comparaison 5 ans mois par mois, filtres plateforme"),
        ("💳", "Paiements",           "Suivi des paiements, relances, statuts"),
        ("🧹", "Ménage",              "Planning ménage, checklists par propriété"),
        ("📧", "Messages",            "WhatsApp, email Brevo, SMS avec modèles personnalisés et variables"),
        ("🔄", "Sync iCal",           "Synchronisation calendriers Airbnb et Booking.com"),
        ("🕳️", "Créneaux",           "Détection des trous entre réservations"),
        ("🏠", "Propriétés",          "Fiche propriété, signataire, mot de passe, URL iCal"),
        ("📊", "Rapports",            "Rapports personnalisés"),
        ("💶", "Tarifs",              "Saisons tarifaires, tableau éditable (prix, dates, ménage)"),
        ("⭐", "Livre d'or",          "Questionnaires satisfaction bilingues FR/EN, liens token"),
        ("📥", "Import Booking",      "Import relevés financiers Booking.com (XLS)"),
        ("📥", "Import Airbnb",       "Import historique et en attente Airbnb (CSV)"),
        ("📝", "Modèles msgs",        "Création et gestion des modèles WhatsApp/SMS avec variables"),
        ("📊", "Export comptable",    "Fichier Excel 4 onglets (Réservations, Mensuel, Plateforme, Synthèse)"),
        ("🏛️", "Fiscal LMNP",        "Seuils micro-BIC, IR, cotisations SSI/URSSAF, micro vs réel"),
        ("📈", "Revenus & Pricing",   "Pricing dynamique, analyse IA, benchmark concurrents, prévisions 12 mois"),
        ("📐", "Barèmes fiscaux",     "Mise à jour annuelle des paramètres IR/micro-BIC depuis les textes officiels"),
    ]

    # Mapping module → section du sélecteur
    MODULE_TO_SECTION = {
        "Dashboard":         "1. Introduction",
        "Réservations":      "3. Réservations",
        "Calendrier":        "4. Calendrier",
        "Analyses":          "5. Analyses",
        "Paiements":         "3. Réservations",
        "Ménage":            "3. Réservations",
        "Messages":          "6. Messages & Modèles",
        "Sync iCal":         "11. Configuration",
        "Créneaux":          "3. Réservations",
        "Propriétés":        "10. Sécurité & Mots de passe",
        "Rapports":          "3. Réservations",
        "Tarifs":            "7. Tarifs",
        "Livre d'or":        "3. Réservations",
        "Import Booking":    "3. Réservations",
        "Import Airbnb":     "3. Réservations",
        "Modèles msgs":      "6. Messages & Modèles",
        "Export comptable":  "11. Configuration",
        "Fiscal LMNP":       "8. Fiscal LMNP",
        "Revenus & Pricing": "9. Revenus & Pricing",
        "Barèmes fiscaux":   "8. Fiscal LMNP",
        "Factures":          "3. Réservations",
        "Documentation":     "1. Introduction",
    }

    # Affichage cliquable avec liens via radio masqué
    mod_labels = [f"{icon}  {name} — {desc}" for icon, name, desc in modules]
    mod_sections = [MODULE_TO_SECTION.get(name, "1. Introduction") for _, name, _ in modules]

    for i, (icon, name, desc) in enumerate(modules):
        st.markdown(
            "<div style='display:flex;align-items:center;padding:7px 14px;"
            "border-left:4px solid #1565C0;background:var(--bg-card,#F8FBFF);"
            "margin-bottom:3px;border-radius:0 6px 6px 0'>"
            f"<span style='font-size:19px;width:32px'>{icon}</span>"
            f"<span style='font-weight:bold;width:210px;color:#1565C0'>{name}</span>"
            f"<span style='color:#444;font-size:13px'>{desc}</span>"
            "</div>",
            unsafe_allow_html=True
        )

    # Sélecteur de navigation rapide séparé
    st.markdown("**🔗 Aller directement à une section :**")
    nav_choice = st.selectbox(
        "Navigation modules",
        ["— Sélectionnez un module —"] + [f"{icon} {name}" for icon, name, _ in modules],
        key="doc_module_nav",
        label_visibility="collapsed"
    )
    if nav_choice and nav_choice != "— Sélectionnez un module —":
        nom_choisi = nav_choice.split(" ", 1)[1] if " " in nav_choice else nav_choice
        section_trouvee = MODULE_TO_SECTION.get(nom_choisi.strip())
        if section_trouvee and section_trouvee in SECTIONS:
            st.session_state["_doc_nav"] = section_trouvee
            st.rerun()

    st.divider()

    # ─────────────────────────────────────────────────────────────────────
    # 3. RÉSERVATIONS
    # ─────────────────────────────────────────────────────────────────────
    if section == "3. Réservations":
        st.subheader("3. Réservations")

    with st.expander("📋 Liste & Filtres"):
        st.markdown("""
- **🔎 Recherche par nom** : saisissez quelques lettres — la liste se filtre instantanément
- **Filtres combinables** : Plateforme · Année (dynamique) · Paiement · Propriété
""")

    with st.expander("➕ Ajouter une réservation"):
        st.markdown("""
Champs obligatoires * : Nom client, plateforme, propriété, dates arrivée/départ.

Les nuits sont calculées automatiquement. Renseignez également :
- Prix brut, commissions, frais ménage, taxes de séjour
- Téléphone et email pour les messages automatiques
- Statut paiement
""")

    with st.expander("✏️ Modifier / Supprimer"):
        st.markdown("""
1. Recherchez le client par nom dans le champ de recherche
2. Sélectionnez la réservation dans la liste filtrée
3. Modifiez les champs et enregistrez

⚠️ La suppression est définitive.
""")

    with st.expander("📥 Imports Booking & Airbnb"):
        st.markdown("""
**Booking.com** : relevé financier mensuel XLS (Finance → Relevés dans l'extranet)

**Airbnb** : deux fichiers CSV depuis votre tableau de bord → Activité → Exporter :
- Historique des réservations (payées)
- Réservations en attente (à venir)

Un upsert sur le numéro de réservation évite les doublons.
""")

    st.divider()

    # ─────────────────────────────────────────────────────────────────────
    # 4. CALENDRIER
    # ─────────────────────────────────────────────────────────────────────
    if section == "4. Calendrier":
        st.subheader("4. Calendrier")

    with st.expander("📅 Vues disponibles"):
        st.markdown("""
| Vue | Description |
|-----|-------------|
| **Mensuelle** | Calendrier visuel avec code couleur par plateforme |
| **Semaine** | Affichage semaine par semaine |
| **Gantt** | Vue chronologique de toutes les réservations |
| **Tableau du mois** | Liste + totaux (CA Brut, Commission, Ménage, CA Net) |
""")

    with st.expander("📋 Tableau du mois"):
        st.markdown("""
Sous le calendrier, un tableau récapitule toutes les réservations du mois avec :
- Client, plateforme, dates, nuits du mois
- CA Brut · Commission · Ménage · CA Net · Payé

**⚠️ Important** : chaque réservation est rattachée à son **mois d'arrivée** (même si elle déborde sur le mois suivant).

Ligne de totaux en bas : Réservations · Nuits louées · CA Brut · Commissions · CA Net.
""")

    with st.expander("🔒 Bloquer des dates"):
        st.markdown("""
Section « 🔒 Bloquer des dates » en bas du calendrier.
Saisissez la période et le motif (ménage, travaux, usage personnel...).
Ces blocs apparaissent en gris et sont exclus des calculs de CA.
""")

    st.divider()

    # ─────────────────────────────────────────────────────────────────────
    # 5. ANALYSES
    # ─────────────────────────────────────────────────────────────────────
    if section == "5. Analyses":
        st.subheader("5. Analyses")

    with st.expander("📊 Bilan annuel"):
        st.markdown("""
KPIs : CA Brut, CA Net, Commissions, Ménages, Rev/nuit, Nuits, Taux occupation, Nb réservations

- Graphique CA mensuel (brut vs net)
- Répartition plateformes (camembert)
- Revenu moyen/nuit (courbe mensuelle)
- Tableau détail mensuel
""")

    with st.expander("📅 Comparaison pluriannuelle (5 ans)"):
        st.markdown("""
Compare l'année de référence avec les 4 années précédentes, mois par mois :

| Tableau | Contenu |
|---------|---------|
| 💶 Revenus Bruts | Somme annuelle + ligne TOTAL |
| 💵 Revenus Nets | Somme annuelle + ligne TOTAL |
| 🌙 Nuitées | Somme annuelle + ligne TOTAL |
| 📊 Taux d'occupation | Moyenne annuelle + ligne TOTAL |

**Filtres** : plateforme (multi-sélection) · propriété (foyer fiscal)
""")

    st.divider()

    # ─────────────────────────────────────────────────────────────────────
    # 6. MESSAGES & MODÈLES
    # ─────────────────────────────────────────────────────────────────────
    if section == "6. Messages & Modèles":
        st.subheader("6. Messages & Modèles")

    with st.expander("🎯 Vue d'ensemble — Les 4 canaux de communication"):
        st.markdown("""
LodgePro gère 4 canaux de communication :

| Canal | Pour quoi | Service | Configuration |
|---|---|---|---|
| 📧 **Email** | Confirmation, relances, rapports | Brevo (ex-Sendinblue) | Secret `BREVO_API_KEY` |
| 💬 **SMS** | Rappels, check-in | Brevo SMS | Secret `BREVO_API_KEY` |
| 🟢 **WhatsApp** | Communications client (riche) | wa.me (lien) OU Twilio (API) | Twilio optionnel |
| 📱 **Pushover** | Notifications **admin** (nouvelles résas, arrivées) | Pushover | Secrets `PUSHOVER_API_TOKEN` + `PUSHOVER_USER_KEY` |

**Tous les envois sont tracés** dans la nouvelle page **📨 Historique msgs** (admin uniquement).
""")

    with st.expander("📱 Envoyer un message client (WhatsApp / SMS)"):
        st.markdown("""
Menu **📧 Messages** :

1. Recherchez le client par nom (barre de recherche)
2. Choisissez le modèle (chargé depuis la base de données)
3. L'aperçu du message rempli s'affiche avec toutes les variables remplacées
4. Cliquez « 📱 Ouvrir WhatsApp » (lien wa.me) ou « 💬 Envoyer SMS »

**Mode WhatsApp lien** (`wa.me`) : WhatsApp s'ouvre avec le message pré-rempli, tu valides l'envoi toi-même. Gratuit, pas d'API requise.

**Mode WhatsApp API** (Twilio) : envoi automatique en arrière-plan. Nécessite un compte Twilio (secrets `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_WHATSAPP_FROM`).
""")

    with st.expander("📝 Créer / modifier un modèle (menu 📝 Modèles msgs)"):
        st.markdown("""
Dans **📝 Modèles msgs** tu gères tes templates :

1. Choisis le **canal** (WhatsApp / SMS)
2. Choisis le **moment d'envoi** : confirmation, J-3, arrivée, départ, post-départ, paiement, fidélité, autre
3. Saisis le **nom** et le **contenu** du modèle
4. Utilise les variables entre accolades (voir la liste ci-dessous)
5. Pour les SMS : compteur de caractères et nombre de SMS affiché en temps réel

**10 modèles par défaut** ont été pré-chargés en base en décembre 2026 :
confirmation, J-3, arrivée, départ, post-départ (demande d'avis), rappel paiement,
offre fidélité, versions SMS courtes, etc.

Tu peux les modifier à ta sauce pour y mettre tes vraies infos
(code wifi, code porte, numéro de téléphone...).
""")

    with st.expander("📋 Variables disponibles dans les modèles"):
        variables = [
            ("{prenom}", "Prénom du client (1er mot du nom)"),
            ("{nom}", "Nom complet du client"),
            ("{email}", "Email du client"),
            ("{telephone}", "Téléphone du client"),
            ("{pays}", "Pays du client (ex: France)"),
            ("{drapeau}", "Drapeau du pays (ex: 🇫🇷)"),
            ("{date_arrivee}", "Date d'arrivée (jj/mm/aaaa)"),
            ("{date_depart}", "Date de départ"),
            ("{nuitees}", "Nombre de nuits"),
            ("{plateforme}", "Airbnb, Booking..."),
            ("{numero_reservation}", "Référence réservation"),
            ("{prix_brut}", "Montant total (€)"),
            ("{prix_net}", "Montant net hôte (€)"),
            ("{propriete}", "Nom du logement"),
            ("{ville}", "Ville du logement"),
            ("{lien_questionnaire}", "Lien questionnaire satisfaction (livre d'or)"),
            ("{signataire}", "Signataire (configuré dans la fiche propriété)"),
        ]
        for var, desc in variables:
            st.markdown(f"- `{var}` — {desc}")

    with st.expander("📨 Historique des messages envoyés (NOUVEAU)"):
        st.markdown("""
**Menu 📨 Historique msgs** (admin uniquement) — ajouté en décembre 2026.

Trace **TOUS les envois** automatiquement :
- 📧 Emails Brevo
- 💬 SMS Brevo
- 🟢 WhatsApp Twilio
- 📱 Notifications Pushover (y compris celles déclenchées par Muse)

**Métriques 30 derniers jours** : total par canal + échecs à surveiller.

**Filtres** : canal / propriété / statut (envoyé/échec) / période (7/30/90/365 jours).

**Détail d'un envoi** :
- Date exacte, canal, moment (confirmation/J-3/etc.)
- Destinataire (nom + email/téléphone)
- Propriété et réservation liées
- Statut + erreur éventuelle
- Contenu complet (HTML rendu pour les emails, texte brut pour SMS/WhatsApp)

*⚠️ Seuls les envois à partir du 23/12/2026 sont tracés. L'historique n'est pas rétroactif.*
""")

    with st.expander("📱 Notifications Pushover automatiques"):
        st.markdown("""
Ton app LodgePro envoie des **notifications push sur ton téléphone** pour :

| Événement | Priorité | Déclenchement |
|---|---|---|
| 🏖️ Nouvelle réservation (via Muse ou manuelle) | Normale | Automatique |
| 🚫 Annulation de réservation | Normale | Automatique (via Muse) |
| 🏠 Arrivée demain (J-1) | Normale | Via cron matin |
| 💳 Paiement manquant | Haute | Manuel ou cron |

**Configuration** : installe l'app Pushover sur ton téléphone, crée ton compte sur
https://pushover.net, récupère ton **User Key** et crée une **Application** pour avoir un
**API Token**. Mets les 2 dans :
- **Streamlit Secrets** (pour les envois depuis l'app)
- **Supabase Edge Function Secrets** (pour les notifications Muse → voir expander Muse dans la section Nouveautés)

**Filtrage anti-spam** : les réservations de test (`TEST_*`, `DEBUG_*`) ne déclenchent PAS
de notification.
""")

    st.divider()

    # ─────────────────────────────────────────────────────────────────────
    # 7. TARIFS
    # ─────────────────────────────────────────────────────────────────────
    if section == "7. Tarifs":
        st.subheader("7. Tarifs")

    with st.expander("🎯 Vue d'ensemble"):
        st.markdown("""
Le menu **💶 Tarifs** permet de définir la grille tarifaire de chaque propriété :
- **Une grille par propriété** (Villa Tobias et Le Turenne ont leurs propres tarifs)
- **Plusieurs saisons par propriété** (basse / moyenne / haute / Noël / été...)
- **Dates précises** début/fin pour chaque saison
- **Prix par nuit + frais de ménage** par saison
- **Couleur** pour l'affichage visuel dans le calendrier et les diagrammes

Les tarifs sont utilisés pour :
- Afficher les prix suggérés dans le calendrier
- Calculer le CA prévisionnel dans la page Revenus & Pricing
- Proposer un prix lors de la création d'une réservation manuelle
""")

    with st.expander("💶 Créer et modifier une saison"):
        st.markdown("""
Dans l'onglet **➕ Nouvelle saison** :

1. Choisis la **propriété**
2. Saisis le **nom de la saison** (ex : « Haute saison été », « Noël », « Vacances Toussaint »)
3. Choisis les **dates début et fin** (format JJ/MM/AAAA)
4. Saisis le **prix par nuit** en euros
5. Saisis les **frais de ménage** éventuels
6. Choisis une **couleur** (pour la visualisation)
7. Clique **💾 Enregistrer**

**Astuce** : pour copier une saison sur plusieurs années, duplique-la en changeant juste
l'année dans les dates.
""")

    with st.expander("📊 Visualisation tarifaire"):
        st.markdown("""
Dans l'onglet **📊 Visualisation tarifaire** :

- **Diagramme Gantt** : voir toutes les saisons d'un coup d'œil sur une timeline
- **Tableau éditable** : clique directement sur une cellule pour modifier
  - Dates : sélecteur calendrier (format JJ/MM/AAAA)
  - Prix : saisie directe
  - Clique **💾 Enregistrer les modifications** pour sauvegarder tout d'un coup
- **Suppression** : coche la ligne + bouton 🗑️ Supprimer

**Calculateur de prix** (en bas de page) :
- Saisis des dates d'arrivée et de départ → le prix total est calculé automatiquement
  en tenant compte de chaque saison traversée
- Idéal pour vérifier qu'un client paie le bon prix sur un séjour à cheval entre 2 saisons
""")

    with st.expander("📅 Bonnes pratiques"):
        st.markdown("""
- **Mettre à jour les tarifs chaque année** (idéalement avant janvier)
- **Prévoir les saisons spéciales** : Noël/Jour de l'An, vacances scolaires, événements locaux
  (festivals, congrès, fête de la musique...)
- **Vérifier le chevauchement** : deux saisons ne doivent pas se chevaucher
- **Prix cohérents** : utilise la page **📈 Revenus & Pricing** pour comparer tes prix
  avec la demande historique et ajuster
""")

    st.divider()

    # ─────────────────────────────────────────────────────────────────────
    # 8. FISCAL LMNP
    # ─────────────────────────────────────────────────────────────────────
    if section == "8. Fiscal LMNP":
        st.subheader("8. Fiscal LMNP")

    st.warning("⚠️ Les calculs sont indicatifs — consultez un expert-comptable pour votre situation réelle.")

    with st.expander("🎯 Vue d'ensemble — À quoi sert cette page"):
        st.markdown("""
Le menu **🏛️ Fiscal LMNP** calcule automatiquement :
- Ton CA imposable selon le régime (micro-BIC ou réel)
- L'abattement forfaitaire applicable
- Le revenu imposable après abattement
- L'impôt estimé selon ta situation familiale
- Les prélèvements sociaux (17,2%)
- Le **net après impôt** pour comparer micro-BIC vs réel

**Chaque propriété = un foyer fiscal distinct** (sauf si tu possèdes en SCI).

Les calculs sont faits à partir des tes **réservations réelles** (page Réservations)
et des **barèmes fiscaux** chargés en base (page Barèmes fiscaux).
""")

    with st.expander("📊 Paramètres à configurer en haut de page"):
        st.markdown("""
| Paramètre | Options |
|-----------|---------|
| **Année fiscale** | 2023 à 2026 (et années suivantes si tu ajoutes les barèmes) |
| **Classement** | Classé (meublé de tourisme) / Gîte · Non classé (location saisonnière classique) |
| **Situation familiale** | Célibataire · Marié/pacsé · Marié + 1 enfant · Marié + 2 enfants · Parent isolé... |
| **Autres revenus** | Salaires, pensions, autres BIC (impacte la tranche marginale) |
| **Filtre plateforme** | Multi-sélection (Airbnb, Booking, Direct, Abritel) |
""")

    with st.expander("📐 Changement LFR 2024 (revenus 2025+)"):
        st.markdown("""
Depuis la Loi de Finances pour 2025, les seuils et abattements du micro-BIC
ont été réduits pour les locations saisonnières :

| Régime | Avant 2025 | 2025+ |
|--------|-----------|-------|
| Classé / Gîte | 71% — seuil 188 700 € | **50%** — seuil **77 700 €** |
| Non classé | 50% — seuil 77 700 € | **30%** — seuil **15 000 €** |

Ces nouveaux seuils peuvent rendre le **régime réel beaucoup plus intéressant**
que le micro-BIC — la page Fiscal LMNP compare automatiquement les deux.

Mets à jour le barème dans **📐 Barèmes fiscaux** dès parution de la Loi de Finances
pour que les calculs restent exacts.
""")

    with st.expander("📑 Micro-BIC vs Réel — Frais déductibles"):
        st.markdown("""
Dans l'onglet **Micro-BIC vs Réel**, sélectionne la propriété puis :

**Saisie des frais déductibles** (régime réel uniquement) :
- Ajoute chaque frais avec **catégorie**, **libellé** et **montant**
- Catégories disponibles : Travaux, Entretien, Charges copropriété, Taxes foncières,
  Assurances, Honoraires expertise-comptable, Intérêts d'emprunt, Amortissements, etc.
- La colonne **« Rubrique déclaration IR »** s'affiche automatiquement
  (Ligne 236, 240, 250... du formulaire 2033-B)

**Tableau de synthèse** par ligne 2033-B pour remplir facilement ta déclaration fiscale.

**Comparaison automatique** : le tableau en bas affiche :
- Régime micro-BIC : CA – abattement – IR – PS = net
- Régime réel : CA – frais réels – IR – PS = net
- **Gain net** du régime optimal : tu sais lequel choisir

**Amortissements du bien immobilier** (régime réel) : à saisir en frais annuels récurrents,
calculés sur la valeur du bien hors terrain + travaux, répartis sur 25-30 ans pour le bâti.
""")

    with st.expander("📐 Mise à jour annuelle des barèmes"):
        st.markdown("""
Menu **📐 Barèmes fiscaux** → onglet **Ajouter / Modifier** :

1. Sélectionne l'**année**
2. Saisis :
   - **Seuils micro-BIC** (plafond annuel pour chaque régime)
   - **Taux d'abattement** (50%, 30%, 71%, etc.)
   - **Tranches de l'impôt sur le revenu** (seuils + taux)
   - **Décote** et autres paramètres
3. Note la **source** dans le champ dédié (ex : *LFI 2027 — JO du 30/12/2026*)
4. **Enregistre** — le tableau de bord fiscal utilise immédiatement les nouvelles valeurs

**Barèmes déjà chargés** : 2023, 2024, 2025, 2026.

**Sources officielles** :
- impots.gouv.fr
- legifrance.gouv.fr
- bofip.impots.gouv.fr
""")

    with st.expander("📤 Export pour expert-comptable"):
        st.markdown("""
Le menu **📊 Export comptable** génère un fichier Excel prêt pour ton expert-comptable :

1. Choisis la propriété et l'année
2. Clique **🔄 Générer**
3. Télécharge le fichier Excel

Le fichier contient :
- Récapitulatif annuel (CA, commissions, ménage, net)
- Détail mensuel
- Liste de toutes les réservations
- Tableau par plateforme
- Frais déductibles saisis
- Calculs micro-BIC vs réel

**À faire une fois par an**, avant la déclaration fiscale (avril-mai).
""")

    st.divider()

    # ─────────────────────────────────────────────────────────────────────
    # 9. REVENUS & PRICING
    # ─────────────────────────────────────────────────────────────────────
    if section == "9. Revenus & Pricing":
        st.subheader("9. Revenus & Pricing")

    with st.expander("🎯 Vue d'ensemble — À quoi sert cette page"):
        st.markdown("""
Le menu **📈 Revenus & Pricing** t'aide à :

1. **Optimiser tes tarifs** selon la demande historique
2. **Anticiper ton CA** pour l'année en cours
3. **Comparer** tes performances avec l'IA de Claude
4. **Détecter les opportunités** de hausse de prix

C'est un outil **d'aide à la décision** : les chiffres restent des suggestions,
tu décides au final d'appliquer ou non les prix proposés.

Les calculs s'appuient sur :
- Tes réservations réelles (3 à 5 dernières années si disponibles)
- Les événements locaux saisis
- Les grilles tarifaires actuelles
""")

    with st.expander("💡 Pricing dynamique — Comment ça marche"):
        st.markdown("""
Saisis ton **prix de base** (ex : 150€/nuit) → l'application calcule un prix suggéré
pour **chaque mois** selon le taux d'occupation historique :

| Taux occupation historique | Ajustement suggéré |
|---------------------------|-----|
| > 85% (très forte demande) | **+15%** |
| 70–85% (forte demande) | **+8%** |
| 40–70% (demande normale) | **0%** |
| 25–40% (faible demande) | **-10%** |
| < 25% (très faible demande) | **-20%** |

**Événements locaux** (festivals, congrès, vacances scolaires...) ajoutent un
pourcentage supplémentaire — à configurer dans la page **🎪 Événements**.

**Tableau de résultat** : Taux occ. historique · Revenu moyen/nuit ·
CA moyen mensuel · Prix suggéré · CA suggéré · Variation (en % vs année précédente)
— avec une ligne **TOTAL annuel** en bas.

**À quoi ça sert** : savoir **quand monter tes prix** (juillet-août sur Villa Tobias par ex.)
et **quand les baisser** (février-mars) pour maximiser ton CA tout en restant compétitif.
""")

    with st.expander("🤖 Analyse IA (Claude Anthropic)"):
        st.markdown("""
Bouton **« 🤖 Générer l'analyse IA »** en bas de la page.

Claude (IA d'Anthropic) analyse :
- Ton **historique complet** de réservations
- Les **événements locaux** à venir
- Les **tendances saisonnières** de ta région (Nice, Bordeaux...)
- Les **écarts avec les prix suggérés**

Et produit en 30 secondes :
- **Diagnostic** de tes performances actuelles
- **Opportunités** de hausse de prix identifiées (avec périodes précises)
- **Points d'attention** (ex : chute d'occupation en mars 2027 à surveiller)
- **3 recommandations concrètes** avec chiffres (ex : « Augmenter de 10% en juillet,
  peut générer +1 200€ sur le trimestre »)

**Note** : nécessite la configuration de la clé `ANTHROPIC_API_KEY` dans Streamlit Secrets.
Le coût par analyse est d'environ 0.05€ (facturé par Anthropic).
""")

    with st.expander("🔮 Prévisions de revenus"):
        st.markdown("""
Pour l'année sélectionnée (12 mois complets) :

- **CA confirmé** (en bleu foncé) : réservations déjà enregistrées pour l'année
- **Projection** (en bleu clair) : moyenne des 3 dernières années pour les mois restants
- **CA total prévu** = confirmé + projection

**Graphique barres** : mois par mois avec les 2 couleurs superposées,
+ une **courbe du taux d'occupation**,
+ **3 lignes horizontales** représentant les seuils fiscaux (15k€, 77,7k€, 188,7k€)
  pour visualiser dans quel régime tu te situes.

**Tableau détaillé** mensuel avec :
- Mois
- Réservations confirmées / nuitées / CA confirmé
- Projection / taux d'occupation moyen
- CA total prévu
- **Ligne TOTAL** annuelle en bas

**À quoi ça sert** : savoir **début d'année** si tu vas atteindre tes objectifs
de CA, et si tu dois accentuer la promotion sur les mois faibles.
""")

    with st.expander("🎪 Lien avec les événements locaux"):
        st.markdown("""
La page **Revenus & Pricing** utilise les **événements** que tu saisis dans
le menu **🎪 Événements** pour :

- **Augmenter les prix suggérés** sur les périodes d'événements majeurs
- **Signaler** à l'IA Claude les événements à considérer dans son analyse

**Événements à saisir** :
- Festivals (Nice Jazz Festival, Carnaval, Jazz à Vienne...)
- Congrès professionnels (MIPIM, MIDEM...)
- Vacances scolaires (toutes zones)
- Jours fériés
- Événements sportifs (JO 2024, Mondial...)

**Impact sur le prix** : chaque événement peut avoir son propre pourcentage
d'augmentation (ex : +30% pour Carnaval de Nice, +20% pour MIPIM, +10% pour
vacances d'hiver).
""")

    st.divider()

    # ─────────────────────────────────────────────────────────────────────
    # 10. SÉCURITÉ
    # ─────────────────────────────────────────────────────────────────────
    if section == "10. Sécurité":
        st.subheader("10. Sécurité & Mots de passe")

    with st.expander("🔐 Deux niveaux de protection"):
        st.markdown("""
**Niveau 1 — Mot de passe global** (`APP_PASSWORD` dans les Secrets Streamlit)
Protège l'accès à toute l'application. Configurez-le dans Streamlit Cloud → Settings → Secrets.

**Niveau 2 — Mot de passe par propriété**
Protège l'accès aux données d'un bien spécifique.
- Configuration : 🏠 Propriétés → section « 🔐 Mots de passe »
- Saisissez le mot de passe et cliquez « 💾 Appliquer »
- Pour supprimer : laissez vide et cliquez Appliquer
- Pour verrouiller manuellement : cliquez 🔒 dans la barre latérale

🔒 Les mots de passe sont stockés **hashés SHA-256** — jamais en clair.
""")

    st.divider()

    # ─────────────────────────────────────────────────────────────────────
    # 11. CONFIGURATION
    # ─────────────────────────────────────────────────────────────────────
    if section == "11. Configuration":
        st.subheader("11. Configuration Technique")

    with st.expander("🔑 Secrets Streamlit Cloud"):
        secrets = [
            ("SUPABASE_URL",         "URL de votre projet Supabase"),
            ("SUPABASE_KEY",         "Clé anonyme Supabase"),
            ("BREVO_API_KEY",        "Clé API Brevo (email/SMS)"),
            ("EMAIL_FROM",           "Adresse expéditeur emails"),
            ("APP_URL",              "URL de l'application (sans / final)"),
            ("APP_PASSWORD",         "Mot de passe global d'accès"),
            ("TWILIO_ACCOUNT_SID",   "SID Twilio (optionnel, WhatsApp API)"),
            ("TWILIO_AUTH_TOKEN",    "Token Twilio (optionnel)"),
            ("TWILIO_WHATSAPP_FROM", "Numéro Twilio WhatsApp (optionnel)"),
        ]
        for key, desc in secrets:
            st.markdown(f"- `{key}` — {desc}")

    with st.expander("📁 Structure des fichiers"):
        st.markdown("""
```
vacances-locations-pro/
├── app.py                    # Routing principal + login global
├── config.py                 # Lecture des Secrets
├── requirements.txt
├── .streamlit/config.toml
├── pages/                    # Un fichier par module
├── services/                 # Logique métier
├── database/                 # Accès Supabase
├── components/               # Sidebar, KPI cards
├── integrations/             # Brevo, WhatsApp, iCal
└── static/                   # README.docx
```
""")

    with st.expander("🗄️ Migrations SQL"):
        st.markdown("""
Exécutez ces scripts dans l'ordre dans l'éditeur SQL Supabase :

| Script | Contenu |
|--------|---------|
| 001 → 004 | Tables de base (réservations, propriétés, avis...) |
| 005 | message_templates |
| 006 | Colonne signataire dans propriétés |
| 007 | frais_deductibles |
| 008 | evenements_locaux + prix_concurrents |
| 009 | baremes_fiscaux |
| 010 | Colonne mot_de_passe dans propriétés |
""")

    st.divider()

    # ─────────────────────────────────────────────────────────────────────
    # 12. FAQ
    # ─────────────────────────────────────────────────────────────────────
    if section == "12. FAQ":
        st.subheader("12. Questions Fréquentes")

    faqs = [
        ("L'application est lente au premier chargement",
         "Normal — Streamlit Cloud met l'app en veille après inactivité. Le premier chargement prend 15-30 secondes. Ensuite c'est fluide."),
        ("Les données ne s'affichent pas",
         "Vérifiez que les Secrets SUPABASE_URL et SUPABASE_KEY sont corrects. Le bandeau vert « 🟢 Supabase connecté » doit apparaître dans la sidebar."),
        ("Comment ajouter une nouvelle propriété ?",
         "Menu 🏠 Propriétés → « ➕ Ajouter une propriété ». Elle apparaît immédiatement dans le sélecteur."),
        ("Comment exporter pour mon comptable ?",
         "Menu 📊 Export comptable → propriété + année → « 🔄 Générer » → « ⬇️ Télécharger »"),
        ("Les barèmes fiscaux sont-ils à jour ?",
         "2023 à 2026 sont pré-chargés. Pour les années suivantes, utilisez 📐 Barèmes fiscaux dès parution de la Loi de Finances."),
        ("Comment le questionnaire satisfaction est-il envoyé ?",
         "Générez un lien depuis ⭐ Livre d'or, envoyez-le au client par WhatsApp/email. Pas de connexion requise. Lien valable 30 jours."),
        ("Comment modifier un prix dans le tableau des tarifs ?",
         "Menu 💶 Tarifs → 📊 Visualisation tarifaire → cliquez directement dans la cellule Prix/nuit ou Date → 💾 Enregistrer."),
        ("Comment mettre à jour les barèmes fiscaux chaque année ?",
         "Menu 📐 Barèmes fiscaux → onglet Ajouter/Modifier → saisissez les nouvelles tranches IR et seuils dès publication de la LFI → Enregistrer."),
        ("Les réservations Airbnb/Booking arrivent-elles automatiquement ?",
         "Oui, depuis décembre 2026. Muse.ai surveille ta boîte Gmail et les extranets toutes les heures, et pousse les nouvelles réservations/annulations dans LodgePro via une API sécurisée. Tu les vois apparaître automatiquement dans 📋 Réservations avec source_import='muse'."),
        ("Comment savoir si Muse fonctionne bien ?",
         "Menu 🔑 Tokens API → onglet « 📊 Journal des appels ». Tu vois tous les appels API avec leur statut (200 ✅ = OK, 401/403/500 = erreur). Si pas d'appel depuis plusieurs jours alors que tu sais qu'il y a eu des réservations, dis-le à Muse pour qu'il vérifie."),
        ("Comment voir l'historique des emails/SMS envoyés ?",
         "Menu 📨 Historique msgs (admin uniquement). Filtres par canal (email/SMS/WhatsApp/Pushover), par propriété, par statut, par période. Tu peux voir le contenu complet de chaque message envoyé."),
        ("Comment régénérer le token API pour Muse ?",
         "Menu 🔑 Tokens API → révoque l'ancien (🔒) → onglet ➕ Nouveau token → crée-en un neuf → copie-colle dans le coffre sécurisé de Muse. Le token ne s'affiche qu'UNE seule fois."),
        ("Où sont stockés les backups de la base ?",
         "Dans ton repo GitHub, dossier `backups/YYYY-MM-DD/`. Un ZIP par jour, rétention 30 jours. Backup auto à 3h du matin. Tu peux aussi en lancer un manuellement via 💾 Sauvegarde → « Backup complet ZIP »."),
        ("Pourquoi je ne reçois pas la notification Pushover quand Muse ajoute une résa ?",
         "Vérifier : (1) l'app Pushover est installée sur ton téléphone et connectée ; (2) les secrets PUSHOVER_API_TOKEN et PUSHOVER_USER_KEY sont bien dans Supabase Edge Functions Secrets (pas Streamlit) ; (3) le numéro de réservation n'est pas un test (TEST_* ou DEBUG_* sont filtrés)."),
    ]

    for question, reponse in faqs:
        with st.expander(f"❓ {question}"):
            st.markdown(reponse)

    st.divider()

    # ─────────────────────────────────────────────────────────────────────
    # Crédits
    # ─────────────────────────────────────────────────────────────────────
    st.markdown("""
<div style='text-align:center;padding:2rem;background:var(--bg-card,#F8FBFF);border-radius:12px;margin-top:1rem'>
    <div style='font-size:36px'>🏖️</div>
    <h3 style='color:#1565C0;margin:0.5rem 0'>Vacances-Locations Pro</h3>
    <p style='color:var(--text-secondary,#555);margin:0.3rem 0'>Développé par <strong>Charley Trigano</strong></p>
    <p style='color:#888;font-size:13px;margin:0'>Version 3.0 — 2026 · © Tous droits réservés</p>
</div>
""", unsafe_allow_html=True)
