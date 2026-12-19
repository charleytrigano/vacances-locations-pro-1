"""
Page Admin — Gestion des tokens d'API externes (Muse.ai et autres).

Permet à l'admin de :
  • Lister les tokens actifs et révoqués
  • Voir la dernière utilisation + le journal d'audit
  • Générer un nouveau token (affiché UNE SEULE FOIS, à copier immédiatement)
  • Révoquer un token existant

Accès : admin uniquement.
"""
from __future__ import annotations

import hashlib
import secrets
from datetime import datetime

import pandas as pd
import streamlit as st

from database.supabase_client import get_supabase


SCOPES_DISPOS = [
    "insert_reservation",
    "update_reservation",
    "cancel_reservation",
]


def _sha256(s: str) -> str:
    return hashlib.sha256(s.strip().encode()).hexdigest()


def show() -> None:
    st.title("🔑 Tokens API externes")
    st.caption("Gestion des clés d'accès pour les services externes (Muse.ai, intégrations tierces).")

    if not st.session_state.get("is_admin", False):
        st.error("⛔ Accès réservé à l'administrateur.")
        return

    sb = get_supabase()
    if sb is None:
        st.error("Connexion Supabase requise.")
        return

    # ─── Affichage unique du token fraîchement créé (si en session) ─────
    if "new_token_display" in st.session_state:
        token_str = st.session_state["new_token_display"]
        token_name = st.session_state.get("new_token_name", "")
        st.success(f"🎉 Nouveau token créé : **{token_name}**")
        st.warning(
            "⚠️ **Copie-le MAINTENANT** — il ne sera plus jamais affiché. "
            "Colle-le dans le coffre sécurisé de Muse.ai."
        )
        st.code(token_str, language="text")
        if st.button("✅ J'ai copié le token, le masquer"):
            del st.session_state["new_token_display"]
            st.session_state.pop("new_token_name", None)
            st.rerun()
        st.divider()

    # ─── Tabs : Liste / Créer / Journal ─────────────────────────────────
    tab_list, tab_create, tab_audit = st.tabs([
        "📋 Tokens existants", "➕ Nouveau token", "📊 Journal des appels"
    ])

    with tab_list:
        _show_tokens_list(sb)

    with tab_create:
        _show_create_token(sb)

    with tab_audit:
        _show_audit_log(sb)


# ────────────────────────────────────────────────────────────
# Liste des tokens
# ────────────────────────────────────────────────────────────

def _show_tokens_list(sb) -> None:
    st.subheader("Tokens existants")

    try:
        tokens = sb.table("api_tokens").select("*").order("created_at", desc=True).execute().data or []
    except Exception as e:
        st.error(f"Erreur lecture : {e}")
        return

    if not tokens:
        st.info("Aucun token créé pour l'instant. Va dans l'onglet **➕ Nouveau token**.")
        return

    for t in tokens:
        with st.container(border=True):
            col1, col2 = st.columns([3, 1])
            with col1:
                status_icon = "🟢" if t.get("active") else "🔴"
                st.markdown(f"### {status_icon} {t.get('name', '?')}")
                scopes = ", ".join(t.get("scopes") or [])
                st.caption(f"Scopes : `{scopes}`")
                created = t.get("created_at", "")[:19].replace("T", " ")
                st.caption(f"Créé le : {created}")
                last = t.get("last_used_at")
                if last:
                    st.caption(f"Dernière utilisation : {last[:19].replace('T', ' ')}")
                else:
                    st.caption("Jamais utilisé")
                if t.get("notes"):
                    st.caption(f"📝 {t['notes']}")

            with col2:
                if t.get("active"):
                    if st.button("🔒 Révoquer", key=f"revoke_{t['id']}", type="secondary"):
                        try:
                            sb.table("api_tokens").update({
                                "active": False,
                                "notes": (t.get("notes") or "") + f" [Révoqué le {datetime.now().date()}]"
                            }).eq("id", t["id"]).execute()
                            st.success("Token révoqué.")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Erreur : {e}")
                else:
                    st.caption("🔴 Révoqué")
                    if st.button("🗑️ Supprimer définitivement", key=f"del_{t['id']}"):
                        try:
                            sb.table("api_tokens").delete().eq("id", t["id"]).execute()
                            st.success("Token supprimé.")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Erreur : {e}")


# ────────────────────────────────────────────────────────────
# Création d'un token
# ────────────────────────────────────────────────────────────

def _show_create_token(sb) -> None:
    st.subheader("Créer un nouveau token")

    st.info(
        "Le token sera affiché **UNE SEULE FOIS** après création. "
        "Copie-le immédiatement et colle-le dans le coffre sécurisé du service qui l'utilisera."
    )

    with st.form("new_token_form"):
        name = st.text_input(
            "Nom du token *",
            placeholder="ex: muse-reservations-2026",
            help="Identifiant lisible. Doit être unique."
        )
        prefix = st.text_input(
            "Préfixe du token",
            value="muse_",
            help="Préfixe pour identifier visuellement l'usage. Ex: muse_, make_, api_"
        )
        scopes = st.multiselect(
            "Scopes autorisés *",
            options=SCOPES_DISPOS,
            default=["insert_reservation", "update_reservation", "cancel_reservation"],
        )
        notes = st.text_area(
            "Notes (visibles dans la liste)",
            placeholder="Ex: Token pour Muse.ai — insertion automatique Gmail/Airbnb/Booking",
        )
        submit = st.form_submit_button("🔑 Créer le token", type="primary",
                                        use_container_width=True)

    if submit:
        if not name:
            st.error("Nom obligatoire.")
            return
        if not scopes:
            st.error("Sélectionne au moins un scope.")
            return

        # Génération d'un token aléatoire cryptographiquement fort
        random_part = secrets.token_hex(24)  # 48 caractères hex = 192 bits
        token = f"{prefix}{random_part}"
        token_hash = _sha256(token)

        try:
            sb.table("api_tokens").insert({
                "name":       name,
                "token_hash": token_hash,
                "scopes":     scopes,
                "notes":      notes or None,
                "active":     True,
            }).execute()

            # Stocker en session pour affichage unique sur le prochain render
            st.session_state["new_token_display"] = token
            st.session_state["new_token_name"]    = name
            st.rerun()
        except Exception as e:
            if "duplicate key" in str(e).lower() or "unique" in str(e).lower():
                st.error(f"Un token avec ce nom ou ce hash existe déjà : {e}")
            else:
                st.error(f"Erreur : {e}")


# ────────────────────────────────────────────────────────────
# Journal d'audit
# ────────────────────────────────────────────────────────────

def _show_audit_log(sb) -> None:
    st.subheader("Journal des appels d'API externes")
    st.caption("Les 100 derniers appels reçus sur l'Edge Function. "
               "Permet de surveiller qui a appelé quoi et avec quel résultat.")

    try:
        logs = (sb.table("api_audit_log")
                  .select("id, created_at, token_name, endpoint, status, response")
                  .order("created_at", desc=True)
                  .limit(100)
                  .execute().data) or []
    except Exception as e:
        st.error(f"Erreur : {e}")
        return

    if not logs:
        st.info("Aucun appel enregistré pour l'instant.")
        return

    rows = []
    for log in logs:
        resp = log.get("response") or {}
        action = resp.get("action") if isinstance(resp, dict) else None
        rows.append({
            "Date":     log.get("created_at", "")[:19].replace("T", " "),
            "Service":  log.get("token_name") or "—",
            "Endpoint": log.get("endpoint", ""),
            "Statut":   log.get("status"),
            "Action":   action or "—",
        })

    df = pd.DataFrame(rows)
    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Statut": st.column_config.NumberColumn("Statut HTTP", format="%d"),
        }
    )

    nb_ok = sum(1 for l in logs if 200 <= (l.get("status") or 0) < 300)
    nb_err = len(logs) - nb_ok
    c1, c2, c3 = st.columns(3)
    c1.metric("Total appels", len(logs))
    c2.metric("✅ Succès (2xx)", nb_ok)
    c3.metric("❌ Erreurs", nb_err)


if __name__ == "__main__":
    show()
