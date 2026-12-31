"""
Page Réservations - Liste + Filtres + Formulaire Ajout/Modification/Suppression + Import CSV.
"""
import streamlit as st
import pandas as pd
from datetime import date, timedelta
from services.reservation_service import load_reservations
from services.proprietes_service import get_proprietes_dict
from database.proprietes_repo import fetch_all as _fetch_all_props
from services.auth_service import is_unlocked

def _get_props_autorises() -> dict:
    """Retourne uniquement les propriétés déverrouillées."""
    return {
        p["id"]: p["nom"] for p in _fetch_all_props()
        if not p.get("mot_de_passe") or is_unlocked(p["id"])
    }
from services.import_service import import_csv_file, preview_csv
from database.supabase_client import is_connected
import database.reservations_repo as repo


PLATEFORMES = ["Booking", "Airbnb", "Direct", "Abritel", "Fermeture"]

COLONNES_AFFICHAGE = [
    "id", "propriete_nom", "nom_client", "plateforme",
    "date_arrivee", "heure_arrivee", "date_depart", "heure_depart",
    "nuitees", "prix_brut", "commissions", "prix_net",
    "menage", "taxes_sejour", "paye", "statut_paiement", "pays"
]


def show():
    st.title("📋 Réservations")

    # ── Onglets principaux ────────────────────────────────────────────────
    tab_liste, tab_ajout, tab_modifier, tab_import = st.tabs([
        "📋 Liste", "➕ Nouvelle réservation", "✏️ Modifier / Supprimer", "📤 Import CSV"
    ])

    with tab_liste:
        _show_liste()

    with tab_ajout:
        _show_formulaire_ajout()

    with tab_modifier:
        _show_formulaire_modifier()

    with tab_import:
        _show_import()


# ──────────────────────────────────────────────────────────────────────────────
# TAB 1 : LISTE
# ──────────────────────────────────────────────────────────────────────────────

def _euro(x) -> str:
    try:
        return f"{float(x):,.0f} €".replace(",", " ")
    except Exception:
        return "0 €"


def _show_kpis(df: pd.DataFrame, annee: int | None = None) -> None:
    """Affiche les KPIs calculés depuis le DataFrame filtré."""
    if df.empty:
        return

    nb_res = len(df)
    nb_props = df["propriete_id"].nunique() if "propriete_id" in df.columns else 1

    def _s(col: str) -> float:
        if col not in df.columns:
            return 0.0
        return float(pd.to_numeric(df[col], errors="coerce").fillna(0).sum())

    ca_brut = _s("prix_brut") or _s("ca_brut")
    commission = _s("commissions") or _s("commission")
    frais_cb = _s("frais_cb")
    prix_net = _s("prix_net")
    menage = _s("menage")
    taxes = _s("taxes_sejour")
    nuitees = int(_s("nuitees"))
    rev_nuit = prix_net / nuitees if nuitees else 0

    # Taux d'occupation : nuitées / (365 × nb propriétés) si année fixée, sinon moyenne grossière
    if annee and nb_props > 0:
        taux = min(100.0, nuitees / (365 * nb_props) * 100)
    else:
        taux = 0

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("📅 Réservations", nb_res)
    c2.metric("🌙 Nuitées", nuitees)
    c3.metric("💰 CA Brut", _euro(ca_brut))
    c4.metric("💵 Prix Net", _euro(prix_net))
    c5.metric("📈 Revenu / nuit", _euro(rev_nuit))

    c6, c7, c8, c9, c10 = st.columns(5)
    c6.metric("🔖 Commissions", _euro(commission))
    c7.metric("💳 Frais CB", _euro(frais_cb))
    c8.metric("🧹 Ménage", _euro(menage))
    c9.metric("🏛️ Taxes séjour", _euro(taxes))
    c10.metric("💶 Panier moyen", _euro(ca_brut / nb_res) if nb_res else "0 €")

    c11, c12, _c13, _c14, _c15 = st.columns(5)
    if annee:
        c11.metric("🏡 Taux occupation", f"{taux:.0f} %")
        c12.metric("🏠 Propriétés", nb_props)
    else:
        c11.metric("🏠 Propriétés", nb_props)

    st.divider()


def _show_liste():
    # Toggle pour afficher ou non les annulations (en haut, discret)
    col_t1, col_t2 = st.columns([3, 1])
    with col_t2:
        afficher_annulees = st.checkbox("🚫 Afficher annulées", value=False,
                                        key="chk_annulees",
                                        help="Inclure les réservations annulées dans la liste")

    # Chargement : par défaut sans annulations
    if afficher_annulees:
        df = load_reservations(include_cancelled=True)
    else:
        df = load_reservations()

    if df.empty:
        st.warning("Aucune réservation disponible.")
        return
    # Restreindre aux propriétés autorisées
    _autorises = list(_get_props_autorises().keys())
    df = df[df["propriete_id"].isin(_autorises)]
    if df.empty:
        st.warning("Aucune réservation disponible pour vos propriétés.")
        return

    # Ajouter le NOM de la propriété pour affichage
    _props_all = get_proprietes_dict()
    df = df.copy()
    df["propriete_nom"] = df["propriete_id"].map(_props_all).fillna("—")

    with st.expander("🔍 Filtres", expanded=True):
        # Recherche par nom — en premier, bien visible
        search_nom = st.text_input(
            "🔎 Rechercher un client",
            placeholder="Tapez un nom...",
            key="filt_nom"
        )
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            plateforme = st.multiselect("Plateforme", PLATEFORMES, key="filt_plat")
        with col2:
            from datetime import date as _date
            if "annee" in df.columns:
                annees_options = sorted(df["annee"].dropna().astype(int).unique().tolist(), reverse=True)
            else:
                annees_options = list(range(_date.today().year, 2013, -1))
            annee = st.selectbox("Année", ["Toutes"] + annees_options, key="filt_annee")
        with col3:
            statut_paye = st.selectbox("Paiement", ["Tous", "Payés", "En attente"], key="filt_paye")
        with col4:
            _props = _get_props_autorises()
            prop_labels  = ["Toutes"] + list(_props.values())
            prop_choix   = st.selectbox("Propriété", prop_labels, key="filt_prop")

    if search_nom:
        df = df[df["nom_client"].str.contains(search_nom, case=False, na=False)]
    if plateforme:
        df = df[df["plateforme"].isin(plateforme)]
    if annee != "Toutes":
        df = df[df["annee"] == int(annee)]
    if statut_paye == "Payés":
        df = df[df["paye"] == True]
    elif statut_paye == "En attente":
        df = df[df["paye"] == False]
    if prop_choix != "Toutes":
        _props = get_proprietes_dict()
        prop_id = next((k for k, v in _props.items() if v == prop_choix), None)
        if prop_id:
            df = df[df["propriete_id"] == prop_id]

    # ─── KPIs (calculés sur le df filtré) ─────────────────────────────────
    _show_kpis(df, annee if annee != "Toutes" else None)

    cols = [c for c in COLONNES_AFFICHAGE if c in df.columns]
    st.markdown(f"**{len(df)} réservation(s)**")

    st.dataframe(
        df[cols].sort_values("date_arrivee", ascending=False),
        use_container_width=True,
        hide_index=True,
        column_config={
            "propriete_nom": st.column_config.TextColumn("🏠 Propriété", width="medium"),
            "nom_client":  st.column_config.TextColumn("Client"),
            "heure_arrivee": st.column_config.TextColumn("H. arrivée", width="small"),
            "heure_depart":  st.column_config.TextColumn("H. départ",  width="small"),
            "prix_brut":   st.column_config.NumberColumn("Prix brut",    format="%.2f €"),
            "prix_net":    st.column_config.NumberColumn("Prix net",     format="%.2f €"),
            "commissions": st.column_config.NumberColumn("Commissions",  format="%.2f €"),
            "menage":      st.column_config.NumberColumn("Ménage",       format="%.2f €"),
            "taxes_sejour":st.column_config.NumberColumn("Taxes séjour", format="%.2f €"),
            "paye":        st.column_config.CheckboxColumn("Payé"),
        }
    )

    csv_data = df[cols].to_csv(index=False).encode("utf-8")
    st.download_button(
        "⬇️ Exporter CSV", csv_data,
        file_name="reservations_export.csv", mime="text/csv"
    )


# ──────────────────────────────────────────────────────────────────────────────
# TAB 2 : FORMULAIRE AJOUT
# ──────────────────────────────────────────────────────────────────────────────

def _show_formulaire_ajout():
    st.subheader("➕ Nouvelle réservation")

    if not is_connected():
        st.error("⛔ Connexion Supabase requise pour ajouter une réservation.")
        return

    # ── Téléphone + Pays HORS formulaire (détection temps réel) ─────────
    # Un seul champ par info : plus besoin de saisir deux fois.
    st.markdown("**📞 Contact**")
    col_tel, col_pays = st.columns([3, 2])

    with col_tel:
        _tel_val = st.text_input(
            "Téléphone", key="add_tel",
            placeholder="+33 6 12 34 56 78",
        )

    try:
        from services.indicatifs_service import detect_pays as _dp
        _det = _dp(_tel_val) if _tel_val else None
    except Exception:
        _det = None

    _pays_detecte = _det[0] if _det else ""

    # Quand le téléphone a changé, re-synchroniser le pays depuis la détection
    _last_tel = st.session_state.get("_add_last_tel_seen")
    if _tel_val != _last_tel:
        st.session_state["_add_last_tel_seen"] = _tel_val
        if _pays_detecte:
            st.session_state["add_pays"] = _pays_detecte
        elif not _tel_val:
            st.session_state["add_pays"] = ""

    with col_pays:
        _pays_input = st.text_input(
            "Pays", key="add_pays",
            placeholder="Détecté depuis l'indicatif",
            help="Rempli automatiquement d'après l'indicatif. Tu peux l'écraser à la main.",
        )

    if _det:
        _iso = _det[1].lower()
        st.markdown(
            f"<div style='padding:6px 12px;border-radius:6px;font-size:13px;"
            f"background:#E3F2FD;display:inline-flex;align-items:center;gap:8px;margin:4px 0 0 0'>"
            f"<img src='https://flagcdn.com/20x15/{_iso}.png' width='20' height='15' "
            f"style='border-radius:2px'> <em>{_det[0]} détecté depuis l'indicatif</em></div>",
            unsafe_allow_html=True,
        )
    elif _tel_val:
        st.caption("ℹ️ Indicatif non reconnu — saisis le pays manuellement si besoin")

    st.divider()

    with st.form("form_ajout", clear_on_submit=True):
        col1, col2 = st.columns(2)

        with col1:
            st.markdown("**👤 Client**")
            nom_client  = st.text_input("Nom du client *", placeholder="Ex: DUPONT Jean")
            email       = st.text_input("Email", placeholder="jean@email.com")
            # Téléphone + Pays déjà saisis plus haut (hors form) — rappel visuel
            telephone = st.session_state.get("add_tel", "")
            pays = st.session_state.get("add_pays", "")
            st.caption(f"📞 Téléphone : **{telephone or '(non saisi plus haut)'}**")
            st.caption(f"🌍 Pays : **{pays or '(non saisi plus haut)'}**")

        with col2:
            st.markdown("**🏠 Séjour**")
            propriete_id = st.selectbox(
                "Propriété *",
                options=list(_get_props_autorises().keys()),
                format_func=lambda x: _get_props_autorises()[x]
            )
            plateforme = st.selectbox("Plateforme *", PLATEFORMES)
            date_arrivee = st.date_input("Date d'arrivée *", value=date.today())
            date_depart  = st.date_input(
                "Date de départ *",
                value=date.today() + timedelta(days=7)
            )
            # Heures d'arrivée et de départ
            from datetime import time as _time
            col_h1, col_h2 = st.columns(2)
            with col_h1:
                heure_arrivee = st.time_input(
                    "🕐 Heure d'arrivée", value=_time(16, 0),
                    key="add_heure_arrivee",
                    help="Heure prévue d'arrivée du client (par défaut 16h)"
                )
            with col_h2:
                heure_depart = st.time_input(
                    "🕐 Heure de départ", value=_time(11, 0),
                    key="add_heure_depart",
                    help="Heure prévue de départ du client (par défaut 11h)"
                )
            numero_reservation = st.text_input("N° réservation", placeholder="Ex: 4521234567")
            date_prise_reservation = st.date_input(
                "📅 Date de prise de réservation",
                value=date.today(),
                key="add_date_prise",
                help="Date à laquelle le client a effectué sa réservation (pour le pace de résa)"
            )

        st.divider()
        st.markdown("**💶 Finances**")

        col3, col4, col5 = st.columns(3)
        with col3:
            prix_brut    = st.number_input("Prix brut (€) *", min_value=0.0, step=10.0)
            commissions  = st.number_input("Commissions (€)", min_value=0.0, step=1.0)
            frais_cb     = st.number_input("Frais CB (€)", min_value=0.0, step=1.0)
        with col4:
            menage       = st.number_input("Ménage (€)", min_value=0.0, value=50.0, step=5.0)
            taxes_sejour = st.number_input("Taxes séjour (€)", min_value=0.0, step=1.0)
        with col5:
            paye         = st.checkbox("✅ Payé", value=False)
            prix_net_calc = max(0, prix_brut - commissions - frais_cb)
            st.metric("Prix net calculé", f"{prix_net_calc:.2f} €")

        submitted = st.form_submit_button("💾 Enregistrer", type="primary", use_container_width=True)

    if submitted:
        if not nom_client:
            st.error("Le nom du client est obligatoire.")
            return
        if date_depart <= date_arrivee:
            st.error("La date de départ doit être après la date d'arrivée.")
            return

        nuitees = (date_depart - date_arrivee).days
        pct_commission = round(commissions / prix_brut * 100, 2) if prix_brut > 0 else 0

        data = {
            "nom_client":        nom_client.strip(),
            "email":             email or None,
            "telephone":         telephone or None,
            "pays":              (pays.strip() if pays.strip() else (
                __import__('services.indicatifs_service', fromlist=['get_pays_from_tel'])
                .get_pays_from_tel(telephone) if telephone else ""
            )) or None,
            "propriete_id":      propriete_id,
            "plateforme":        plateforme,
            "date_arrivee":      str(date_arrivee),
            "date_depart":       str(date_depart),
            "heure_arrivee":     heure_arrivee.strftime("%H:%M:%S") if heure_arrivee else None,
            "heure_depart":      heure_depart.strftime("%H:%M:%S") if heure_depart else None,
            "date_prise_reservation": str(date_prise_reservation) if date_prise_reservation else None,
            "nuitees":           nuitees,
            "prix_brut":         prix_brut,
            "commissions":       commissions,
            "frais_cb":          frais_cb,
            "prix_net":          prix_net_calc,
            "menage":            menage,
            "taxes_sejour":      taxes_sejour,
            "base":              prix_brut - commissions - menage - taxes_sejour,
            "pct_commission":    pct_commission,
            "commissions_hote":  commissions,
            "frais_menage":      menage,
            "paye":              paye,
            "sms_envoye":        False,
            "post_depart_envoye": False,
            "numero_reservation": numero_reservation or None,
        }

        try:
            result = repo.insert_reservation(data)
            st.success(f"✅ Réservation ajoutée ! (ID: {result.get('id', '—')})")
            st.balloons()
            # Réinitialiser les champs téléphone + pays (hors form)
            for _k in ("add_tel", "add_pays", "_add_last_tel_seen"):
                st.session_state.pop(_k, None)
            # Notification push
            try:
                from services.pushover_service import notify_nouvelle_reservation
                from database.proprietes_repo import fetch_dict as _fd
                _props = _fd()
                _prop_nom = _props.get(int(data.get("propriete_id", 0) or 0), "")
                notify_nouvelle_reservation(
                    nom_client  = data.get("nom_client", ""),
                    plateforme  = data.get("plateforme", ""),
                    date_arrivee= str(data.get("date_arrivee", ""))[:10],
                    date_depart = str(data.get("date_depart", ""))[:10],
                    prix_net    = float(data.get("prix_net", 0) or 0),
                    prop_nom    = _prop_nom,
                )
            except Exception: pass
        except Exception as e:
            st.error(f"Erreur : {e}")


# ──────────────────────────────────────────────────────────────────────────────
# TAB 3 : MODIFIER / SUPPRIMER
# ──────────────────────────────────────────────────────────────────────────────

def _show_formulaire_modifier():
    st.subheader("✏️ Modifier ou supprimer une réservation")

    if not is_connected():
        st.error("⛔ Connexion Supabase requise.")
        return

    # ─── Case à cocher : inclure les fiches annulées ───────────────────
    col_search, col_check = st.columns([3, 2])
    with col_search:
        search_mod = st.text_input("🔎 Rechercher un client", placeholder="Tapez un nom...", key="mod_search")
    with col_check:
        afficher_annulees_mod = st.checkbox(
            "🚫 Afficher les annulées",
            value=False,
            key="chk_annulees_modifier",
            help="Inclut les réservations annulées dans le menu de sélection, "
                 "pour pouvoir les éditer, les supprimer ou les réactiver.",
        )

    df = load_reservations(include_cancelled=afficher_annulees_mod)
    if df.empty:
        st.warning("Aucune réservation disponible.")
        return
    _autorises = list(_get_props_autorises().keys())
    df = df[df["propriete_id"].isin(_autorises)]

    df_sorted = df.sort_values("date_arrivee", ascending=False)
    if search_mod:
        df_sorted = df_sorted[df_sorted["nom_client"].str.contains(search_mod, case=False, na=False)]

    if df_sorted.empty:
        st.info("Aucune réservation trouvée pour ce nom.")
        return

    def _fmt_option(row) -> str:
        base = (f"{row['nom_client']}  |  "
                f"{row['date_arrivee'].strftime('%d/%m/%Y')} → {row['date_depart'].strftime('%d/%m/%Y')}  |  "
                f"{row['plateforme']}")
        if bool(row.get("annulee")):
            base += "  |  🚫 ANNULÉE"
        return base

    options = {row["id"]: _fmt_option(row) for _, row in df_sorted.iterrows()}

    selected_id = st.selectbox(
        "Choisir une réservation",
        options=list(options.keys()),
        format_func=lambda x: options[x],
        key="mod_selected_id",
    )

    if selected_id is None:
        return

    row = df[df["id"] == selected_id].iloc[0]
    is_annulee = bool(row.get("annulee"))

    # Bandeau explicite quand on édite une fiche annulée
    if is_annulee:
        st.warning(
            f"⚠️ Cette réservation est **ANNULÉE** (id #{selected_id}). "
            f"Numéro réservé : `{row.get('numero_reservation') or '(aucun)'}`. "
            "Tu peux la modifier, la réactiver ou la supprimer définitivement."
        )

    st.divider()

    with st.form("form_modifier"):
        col1, col2 = st.columns(2)

        with col1:
            st.markdown("**👤 Client**")
            nom_client  = st.text_input("Nom du client *", value=str(row.get("nom_client", "")))
            email       = st.text_input("Email", value=str(row.get("email", "") or ""))
            telephone = st.text_input("Téléphone",
                                    value=str(row.get("telephone","") or ""),
                                    key="tel_edit_form")
            # Pays auto depuis téléphone, ou valeur existante
            _tel_edit = st.session_state.get("tel_edit_form","") or str(row.get("telephone","") or "")
            try:
                from services.indicatifs_service import detect_pays
                _det_e = detect_pays(_tel_edit) if _tel_edit else None
                _pays_display_e = _det_e[0] if _det_e else str(row.get("pays","") or "")
                pays = _det_e[0] if _det_e else str(row.get("pays","") or "")
            except:
                _pays_display_e = str(row.get("pays","") or "")
                pays = str(row.get("pays","") or "")
            if _det_e:
                _iso_e = _det_e[1].lower()
                st.markdown(
                    f"<div style='padding:8px 16px;border-radius:8px;font-size:15px;font-weight:600;"
                    f"border:2px solid #1565C0;display:inline-flex;align-items:center;gap:10px'>"
                    f"<img src='https://flagcdn.com/24x18/{_iso_e}.png' width='24' height='18' "
                    f"style='border-radius:2px'> {_det_e[0]}</div>",
                    unsafe_allow_html=True
                )
            elif _pays_display_e:
                # Nettoyer les emojis éventuels dans les données existantes
                import re as _re2
                _pays_clean = _re2.sub(r'[\U0001F1E0-\U0001F1FF\U0001F300-\U0001FFFF]', '', _pays_display_e).strip()
                st.markdown(f"**{_pays_clean}**")

        with col2:
            st.markdown("**🏠 Séjour**")
            _props_auth = _get_props_autorises()
            _prop_ids = list(_props_auth.keys())
            _current_pid = int(row.get("propriete_id", _prop_ids[0] if _prop_ids else 1))
            _idx = _prop_ids.index(_current_pid) if _current_pid in _prop_ids else 0
            propriete_id = st.selectbox(
                "Propriété *",
                options=_prop_ids,
                format_func=lambda x: _props_auth[x],
                index=_idx,
            )
            plat_idx = PLATEFORMES.index(row["plateforme"]) if row.get("plateforme") in PLATEFORMES else 0
            plateforme   = st.selectbox("Plateforme *", PLATEFORMES, index=plat_idx)
            date_arrivee = st.date_input("Date d'arrivée *",
                                         value=row["date_arrivee"].date()
                                         if hasattr(row["date_arrivee"], "date")
                                         else row["date_arrivee"])
            date_depart  = st.date_input("Date de départ *",
                                         value=row["date_depart"].date()
                                         if hasattr(row["date_depart"], "date")
                                         else row["date_depart"])
            # Heures d'arrivée / départ — récupérer la valeur existante (format TIME → "HH:MM:SS")
            from datetime import time as _time
            def _parse_heure(val, default_h: int) -> _time:
                if val is None or val == "" or (isinstance(val, float) and pd.isna(val)):
                    return _time(default_h, 0)
                if isinstance(val, _time):
                    return val
                try:
                    s = str(val).strip()
                    parts = s.split(":")
                    return _time(int(parts[0]), int(parts[1]) if len(parts) > 1 else 0)
                except Exception:
                    return _time(default_h, 0)

            col_h1, col_h2 = st.columns(2)
            with col_h1:
                heure_arrivee = st.time_input(
                    "🕐 Heure d'arrivée",
                    value=_parse_heure(row.get("heure_arrivee"), 16),
                    key=f"edit_heure_arrivee_{selected_id}",
                )
            with col_h2:
                heure_depart = st.time_input(
                    "🕐 Heure de départ",
                    value=_parse_heure(row.get("heure_depart"), 11),
                    key=f"edit_heure_depart_{selected_id}",
                )
            numero_reservation = st.text_input(
                "N° réservation", value=str(row.get("numero_reservation", "") or "")
            )

        st.divider()
        st.markdown("**💶 Finances**")

        col3, col4, col5 = st.columns(3)
        with col3:
            prix_brut   = st.number_input("Prix brut (€) *",  value=float(row.get("prix_brut", 0)),   step=10.0)
            commissions = st.number_input("Commissions (€)",   value=float(row.get("commissions", 0)), step=1.0)
            frais_cb    = st.number_input("Frais CB (€)",      value=float(row.get("frais_cb", 0)),    step=1.0)
        with col4:
            menage       = st.number_input("Ménage (€)",       value=float(row.get("menage", 50)),     step=5.0)
            taxes_sejour = st.number_input("Taxes séjour (€)", value=float(row.get("taxes_sejour", 0)),step=1.0)
        with col5:
            paye = st.checkbox("✅ Payé", value=bool(row.get("paye", False)))
            prix_net_calc = max(0, prix_brut - commissions - frais_cb)
            st.metric("Prix net calculé", f"{prix_net_calc:.2f} €")

        # Ligne de boutons : variable selon le statut
        if is_annulee:
            col_btn1, col_btn2, col_btn3 = st.columns(3)
            with col_btn1:
                submitted = st.form_submit_button("💾 Enregistrer", type="primary",
                                                  use_container_width=True)
            with col_btn2:
                reactiver = st.form_submit_button("♻️ Réactiver", use_container_width=True,
                                                  help="Lève le statut annulée pour cette fiche")
            with col_btn3:
                demande_suppression = st.form_submit_button("🗑️ Supprimer définitivement",
                                                            use_container_width=True)
        else:
            col_btn1, col_btn2 = st.columns(2)
            with col_btn1:
                submitted = st.form_submit_button("💾 Enregistrer les modifications",
                                                  type="primary", use_container_width=True)
            with col_btn2:
                demande_suppression = st.form_submit_button("🗑️ Supprimer cette réservation",
                                                            use_container_width=True)
            reactiver = False

    # ─── Helper : interpréter les erreurs Postgres ────────────────────────
    def _format_db_error(e: Exception) -> str:
        """Rend les erreurs DB plus lisibles, en particulier le duplicate key."""
        msg = str(e)
        if "duplicate key" in msg.lower() or "23505" in msg:
            # Tenter d'identifier le numéro et la plateforme en conflit
            import re
            num_match = re.search(r"\(([^,]+),\s*([^)]+)\)=\(([^,]+),\s*([^)]+)\)", msg)
            if num_match:
                plat = num_match.group(4)
                num = num_match.group(3)
                # Chercher la fiche qui possède déjà ce numéro
                try:
                    df_all = load_reservations(include_cancelled=True)
                    conflits = df_all[(df_all["plateforme"] == plat) &
                                      (df_all["numero_reservation"] == num)]
                    if not conflits.empty:
                        c = conflits.iloc[0]
                        statut = "🚫 ANNULÉE" if bool(c.get("annulee")) else "active"
                        return (f"❌ Le numéro **{num}** ({plat}) est déjà pris par la fiche "
                                f"**#{c['id']}** — *{c['nom_client']}* ({statut}, "
                                f"{c['date_arrivee'].strftime('%d/%m/%Y')} → "
                                f"{c['date_depart'].strftime('%d/%m/%Y')}).\n\n"
                                f"👉 Coche « Afficher les annulées » et supprime ou renomme la fiche "
                                f"#{c['id']}, puis réessaie.")
                except Exception:
                    pass
            return f"❌ Ce numéro de réservation est déjà utilisé par une autre fiche (contrainte unique). Détails : {msg}"
        return f"Erreur : {msg}"

    if submitted:
        if date_depart <= date_arrivee:
            st.error("La date de départ doit être après la date d'arrivée.")
            return

        nuitees = (date_depart - date_arrivee).days
        pct_commission = round(commissions / prix_brut * 100, 2) if prix_brut > 0 else 0

        data = {
            "nom_client":        nom_client.strip(),
            "email":             email or None,
            "telephone":         telephone or None,
            "pays":              (pays.strip() if pays.strip() else (
                __import__('services.indicatifs_service', fromlist=['get_pays_from_tel'])
                .get_pays_from_tel(telephone) if telephone else ""
            )) or None,
            "propriete_id":      propriete_id,
            "plateforme":        plateforme,
            "date_arrivee":      str(date_arrivee),
            "date_depart":       str(date_depart),
            "heure_arrivee":     heure_arrivee.strftime("%H:%M:%S") if heure_arrivee else None,
            "heure_depart":      heure_depart.strftime("%H:%M:%S") if heure_depart else None,
            "nuitees":           nuitees,
            "prix_brut":         prix_brut,
            "commissions":       commissions,
            "frais_cb":          frais_cb,
            "prix_net":          prix_net_calc,
            "menage":            menage,
            "taxes_sejour":      taxes_sejour,
            "pct_commission":    pct_commission,
            "paye":              paye,
            "numero_reservation": numero_reservation or None,
        }

        try:
            repo.update_reservation(selected_id, data)
            st.success(f"✅ Réservation #{selected_id} mise à jour !")
            st.rerun()
        except Exception as e:
            st.error(_format_db_error(e))

    if reactiver:
        try:
            repo.update_reservation(selected_id, {
                "annulee": False,
                "date_annulation": None,
                "motif_annulation": None,
            })
            st.success(f"♻️ Réservation #{selected_id} réactivée (statut annulée levé).")
            st.rerun()
        except Exception as e:
            st.error(_format_db_error(e))

    # ─── Suppression avec confirmation explicite (hors form) ──────────────
    if demande_suppression:
        st.session_state["confirm_delete_id"] = selected_id

    if st.session_state.get("confirm_delete_id") == selected_id:
        with st.container(border=True):
            st.error("⚠️ **Confirmer la suppression définitive**")
            st.markdown(
                f"- **id** : #{selected_id}\n"
                f"- **Client** : {row.get('nom_client', '—')}\n"
                f"- **Dates** : {row['date_arrivee'].strftime('%d/%m/%Y')} → "
                f"{row['date_depart'].strftime('%d/%m/%Y')}\n"
                f"- **Plateforme** : {row.get('plateforme', '—')}\n"
                f"- **Numéro de réservation** : `{row.get('numero_reservation') or '(aucun)'}`\n"
                f"- **Statut** : {'🚫 annulée' if is_annulee else '✅ active'}\n\n"
                "Cette action est **irréversible**. La fiche sera supprimée de la base, "
                "et son numéro de réservation sera libéré."
            )
            col_ok, col_annul = st.columns(2)
            with col_ok:
                if st.button("✅ Oui, supprimer définitivement",
                             type="primary", use_container_width=True,
                             key=f"confirm_del_yes_{selected_id}"):
                    try:
                        repo.delete_reservation(selected_id)
                        st.session_state.pop("confirm_delete_id", None)
                        st.success(f"🗑️ Réservation #{selected_id} supprimée.")
                        st.rerun()
                    except Exception as e:
                        st.error(_format_db_error(e))
            with col_annul:
                if st.button("❌ Annuler", use_container_width=True,
                             key=f"confirm_del_no_{selected_id}"):
                    st.session_state.pop("confirm_delete_id", None)
                    st.rerun()


# ──────────────────────────────────────────────────────────────────────────────
# TAB 4 : IMPORT CSV
# ──────────────────────────────────────────────────────────────────────────────

def _show_import():
    st.subheader("📤 Importer un CSV")

    if not is_connected():
        st.error("⛔ Connexion Supabase requise pour l'import.")
        return

    uploaded = st.file_uploader("Choisir un fichier CSV", type=["csv"])
    if uploaded:
        preview = preview_csv(uploaded)
        st.write(f"**{len(preview)} lignes détectées**")
        st.dataframe(preview.head(5), use_container_width=True, hide_index=True)

        if st.button("✅ Importer dans Supabase", type="primary"):
            uploaded.seek(0)
            with st.spinner("Import en cours..."):
                result = import_csv_file(uploaded)
            st.success(
                f"✅ {result['importées']} réservations importées "
                f"({result['total_csv']} lignes dans le CSV)"
            )
            st.rerun()
