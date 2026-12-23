"""
Page Admin — Historique de tous les messages envoyés
(emails, SMS, WhatsApp, notifications Pushover).

Permet à l'admin de :
  • Voir les derniers envois avec filtres (canal, propriété, dates)
  • Voir les métriques (nb par canal sur 30 jours)
  • Repérer les échecs (envois qui ont planté)
  • Consulter le contenu complet d'un message
"""
from __future__ import annotations

from datetime import date, datetime, timedelta

import pandas as pd
import streamlit as st

from database.envois_messages_repo import fetch_envois, count_envois_last_30d
from database.proprietes_repo import get_proprietes_dict


CANAL_ICONS = {
    "email": "📧",
    "sms": "💬",
    "whatsapp": "🟢",
    "pushover": "📱",
}

MOMENT_LABELS = {
    "confirmation":   "✅ Confirmation",
    "j-3":            "📅 J-3",
    "arrivee":        "🏠 Arrivée",
    "depart":         "🧳 Départ",
    "post_depart":    "⭐ Post-départ",
    "paiement":       "💳 Paiement",
    "fidelite":       "🎁 Fidélité",
    "manuel":         "✉️ Manuel",
    "notif_interne":  "🔔 Notif admin",
    "test":           "🧪 Test",
    "autre":          "📝 Autre",
}


def show() -> None:
    st.title("📨 Historique des messages envoyés")

    if not st.session_state.get("is_admin", False):
        st.error("⛔ Accès réservé à l'administrateur.")
        return

    # ─── Métriques 30 derniers jours ──────────────────────────────────────
    counts = count_envois_last_30d()
    st.caption(f"📊 Derniers 30 jours — Total : **{counts.get('total', 0)}** envois")
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric(f"{CANAL_ICONS['email']} Emails", counts.get("email", 0))
    c2.metric(f"{CANAL_ICONS['sms']} SMS", counts.get("sms", 0))
    c3.metric(f"{CANAL_ICONS['whatsapp']} WhatsApp", counts.get("whatsapp", 0))
    c4.metric(f"{CANAL_ICONS['pushover']} Pushover", counts.get("pushover", 0))
    c5.metric("❌ Échecs", counts.get("echecs", 0))

    st.divider()

    # ─── Filtres ──────────────────────────────────────────────────────────
    props_dict = get_proprietes_dict()
    props_options = {0: "Toutes"} | {pid: nom for pid, nom in props_dict.items()}

    with st.expander("🔍 Filtres", expanded=True):
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            canal_filtre = st.selectbox(
                "Canal",
                ["Tous", "email", "sms", "whatsapp", "pushover"],
                key="hist_canal",
            )
        with col2:
            prop_id_filtre = st.selectbox(
                "Propriété",
                list(props_options.keys()),
                format_func=lambda k: props_options[k],
                key="hist_prop",
            )
        with col3:
            statut_filtre = st.selectbox(
                "Statut",
                ["Tous", "envoye", "echec"],
                key="hist_statut",
            )
        with col4:
            jours = st.selectbox(
                "Période",
                [7, 30, 90, 365, 9999],
                index=1,
                format_func=lambda j: f"{j} jours" if j < 9999 else "Toutes",
                key="hist_jours",
            )

    # ─── Récupération ────────────────────────────────────────────────────
    date_min = (datetime.utcnow() - timedelta(days=jours)).isoformat() if jours < 9999 else None

    envois = fetch_envois(
        limit=500,
        canal=None if canal_filtre == "Tous" else canal_filtre,
        propriete_id=None if prop_id_filtre == 0 else prop_id_filtre,
        statut=None if statut_filtre == "Tous" else statut_filtre,
        date_min=date_min,
    )

    if not envois:
        st.info("Aucun envoi trouvé avec ces filtres.")
        return

    # ─── Tableau ──────────────────────────────────────────────────────────
    st.markdown(f"**{len(envois)} envoi(s)**")

    rows = []
    for e in envois:
        prop_nom = props_dict.get(e.get("propriete_id"), "—") if e.get("propriete_id") else "—"
        rows.append({
            "Date":         e.get("created_at", "")[:19].replace("T", " "),
            "Canal":        CANAL_ICONS.get(e.get("canal"), "❓") + " " + e.get("canal", ""),
            "Moment":       MOMENT_LABELS.get(e.get("moment"), e.get("moment") or "—"),
            "Destinataire": f"{e.get('destinataire_nom') or ''} ({e.get('destinataire_adresse') or '—'})".strip(),
            "Propriété":    prop_nom,
            "Statut":       "✅" if e.get("statut") == "envoye" else "❌",
            "Sujet/Titre":  e.get("sujet") or "(sans sujet)",
        })

    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True, hide_index=True,
                 column_config={
                     "Date": st.column_config.TextColumn("Date", width="small"),
                     "Canal": st.column_config.TextColumn("Canal", width="small"),
                     "Statut": st.column_config.TextColumn("", width="small"),
                 })

    st.divider()

    # ─── Détail d'un message ─────────────────────────────────────────────
    st.subheader("🔎 Voir le contenu d'un message")
    options = {
        e["id"]: f"{e.get('created_at','')[:16].replace('T',' ')} — "
                 f"{CANAL_ICONS.get(e.get('canal'),'')} {e.get('canal','')} — "
                 f"{e.get('destinataire_nom') or e.get('destinataire_adresse') or '?'}"
        for e in envois
    }
    selected_id = st.selectbox(
        "Sélectionne un message pour voir son contenu complet",
        options=list(options.keys()),
        format_func=lambda k: options[k],
        key="hist_select_msg",
    )

    if selected_id:
        msg = next((e for e in envois if e["id"] == selected_id), None)
        if msg:
            with st.container(border=True):
                st.markdown(f"**📅 Date** : {msg.get('created_at', '')[:19].replace('T', ' ')}")
                st.markdown(f"**📡 Canal** : {CANAL_ICONS.get(msg.get('canal'), '')} {msg.get('canal', '')}")
                st.markdown(f"**📌 Moment** : {MOMENT_LABELS.get(msg.get('moment'), msg.get('moment') or '—')}")
                st.markdown(f"**👤 Destinataire** : {msg.get('destinataire_nom') or '(sans nom)'} — "
                            f"`{msg.get('destinataire_adresse') or '—'}`")
                if msg.get("propriete_id"):
                    st.markdown(f"**🏠 Propriété** : {props_dict.get(msg.get('propriete_id'), '?')}")
                if msg.get("reservation_id"):
                    st.markdown(f"**🎟️ Réservation ID** : {msg.get('reservation_id')}")
                st.markdown(f"**📨 Envoyé par** : {msg.get('envoye_par', '—')}")
                st.markdown(f"**✉️ Statut** : {'✅ ' + msg.get('statut') if msg.get('statut') == 'envoye' else '❌ ' + msg.get('statut')}")
                if msg.get("erreur"):
                    st.error(f"Erreur : {msg.get('erreur')}")
                if msg.get("sujet"):
                    st.markdown(f"**Sujet** : {msg.get('sujet')}")

                st.divider()
                st.markdown("**Contenu :**")
                contenu = msg.get("contenu", "") or "(contenu vide)"
                if msg.get("canal") == "email":
                    # Les emails sont en HTML, on les rend
                    st.components.v1.html(contenu, height=400, scrolling=True)
                else:
                    st.code(contenu, language="text")


if __name__ == "__main__":
    show()
