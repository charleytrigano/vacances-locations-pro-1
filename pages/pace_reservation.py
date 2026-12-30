"""
Page Admin — Pace de réservation (comparaison N vs N-1)

2 modes d'analyse :
  1. Par DATE DE SÉJOUR : compare le nombre/CA de résas pour chaque mois d'arrivée,
     année par année. Fonctionne tout de suite avec les données existantes.

  2. Par DATE DE PRISE : compare le rythme d'enregistrement des réservations
     (courbes cumulées). Nécessite la colonne date_prise_reservation
     remplie — utilisable à partir de 2027 pour comparer 2026 vs 2027.
"""
from __future__ import annotations

from datetime import date, datetime

import pandas as pd
import streamlit as st

from database.reservations_repo import fetch_all as fetch_reservations
from database.proprietes_repo import get_proprietes_dict


def _fa() -> pd.DataFrame:
    try:
        df = fetch_reservations()
    except Exception as e:
        st.error(f"Erreur lecture réservations : {e}")
        return pd.DataFrame()
    if df is None or (isinstance(df, pd.DataFrame) and df.empty):
        return pd.DataFrame()
    if not isinstance(df, pd.DataFrame):
        df = pd.DataFrame(df or [])
        if df.empty:
            return df
    for col in ("date_arrivee", "date_depart", "date_prise_reservation"):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")
    for col in ("prix_brut", "commissions", "prix_net", "nuitees"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
    return df


def _euro(x) -> str:
    try:
        return f"{float(x):,.0f} €".replace(",", " ")
    except Exception:
        return "0 €"


def show() -> None:
    st.title("📊 Pace de réservation (N vs N-1)")

    if not st.session_state.get("is_admin", False):
        st.error("⛔ Accès réservé à l'administrateur.")
        return

    df = _fa()
    if df.empty:
        st.info("Aucune réservation disponible.")
        return

    # Exclure les annulations
    if "annulee" in df.columns:
        df = df[df["annulee"] != True]

    props = get_proprietes_dict()
    props_options = {0: "Toutes"} | {pid: nom for pid, nom in props.items()}

    # ─── Filtres ─────────────────────────────────────────────────────────
    col1, col2 = st.columns(2)
    with col1:
        prop_id_filtre = st.selectbox(
            "Propriété",
            list(props_options.keys()),
            format_func=lambda k: props_options[k],
            key="pace_prop",
        )
    with col2:
        mode = st.radio(
            "Mode d'analyse",
            ["🏠 Par date de séjour", "📅 Par date de prise de résa"],
            key="pace_mode",
            horizontal=True,
        )

    if prop_id_filtre != 0:
        df = df[df["propriete_id"] == prop_id_filtre]
    df = df.copy()

    if df.empty:
        st.info("Aucune réservation pour ces filtres.")
        return

    st.divider()

    # ═══════════════════════════════════════════════════════════════════
    # MODE 1 : par date de séjour (date_arrivee)
    # ═══════════════════════════════════════════════════════════════════
    if "date de séjour" in mode:
        _show_pace_by_sejour(df)
    else:
        _show_pace_by_prise(df)


def _show_pace_by_sejour(df: pd.DataFrame) -> None:
    st.subheader("🏠 Comparaison par date de séjour")
    st.caption("Pour chaque mois d'arrivée, on compte le nombre de réservations et le CA.")

    df = df[df["date_arrivee"].notna()].copy()
    df["annee"] = df["date_arrivee"].dt.year
    df["mois"] = df["date_arrivee"].dt.month

    annees_dispo = sorted(df["annee"].unique(), reverse=True)
    if len(annees_dispo) < 1:
        st.info("Pas assez d'historique pour une comparaison.")
        return

    # Sélecteur année de référence
    col1, col2 = st.columns(2)
    with col1:
        annee_n = st.selectbox(
            "Année de référence (N)",
            annees_dispo, index=0, key="pace_sejour_n",
        )
    with col2:
        annees_autres = [a for a in annees_dispo if a != annee_n]
        annee_nm1 = st.selectbox(
            "Comparer avec (N-1)",
            annees_autres,
            index=0 if annees_autres else None,
            key="pace_sejour_nm1",
        ) if annees_autres else None

    mois_labels = {1: "Jan", 2: "Fév", 3: "Mar", 4: "Avr", 5: "Mai", 6: "Juin",
                   7: "Juil", 8: "Août", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Déc"}

    def _agg_annee(annee):
        df_a = df[df["annee"] == annee]
        return df_a.groupby("mois").agg(
            nb_reservations=("id", "count"),
            ca_brut=("prix_brut", "sum"),
            nuitees=("nuitees", "sum"),
        ).reset_index()

    df_n = _agg_annee(annee_n)
    df_n_dict = {int(r["mois"]): r for _, r in df_n.iterrows()}

    if annee_nm1:
        df_nm1 = _agg_annee(annee_nm1)
        df_nm1_dict = {int(r["mois"]): r for _, r in df_nm1.iterrows()}
    else:
        df_nm1_dict = {}

    # Construction du tableau comparatif
    rows = []
    total_n = {"nb": 0, "ca": 0, "nuits": 0}
    total_nm1 = {"nb": 0, "ca": 0, "nuits": 0}

    for m in range(1, 13):
        r_n = df_n_dict.get(m)
        r_nm1 = df_nm1_dict.get(m)

        nb_n = int(r_n["nb_reservations"]) if r_n is not None else 0
        ca_n = float(r_n["ca_brut"]) if r_n is not None else 0
        nu_n = int(r_n["nuitees"]) if r_n is not None else 0

        nb_nm1 = int(r_nm1["nb_reservations"]) if r_nm1 is not None else 0
        ca_nm1 = float(r_nm1["ca_brut"]) if r_nm1 is not None else 0
        nu_nm1 = int(r_nm1["nuitees"]) if r_nm1 is not None else 0

        total_n["nb"] += nb_n
        total_n["ca"] += ca_n
        total_n["nuits"] += nu_n
        total_nm1["nb"] += nb_nm1
        total_nm1["ca"] += ca_nm1
        total_nm1["nuits"] += nu_nm1

        evol_nb = f"{((nb_n - nb_nm1) / nb_nm1 * 100):+.0f}%" if nb_nm1 else ("—" if not nb_n else "+∞")
        evol_ca = f"{((ca_n - ca_nm1) / ca_nm1 * 100):+.0f}%" if ca_nm1 else ("—" if not ca_n else "+∞")

        rows.append({
            "Mois": mois_labels[m],
            f"{annee_n} — Résa": nb_n,
            f"{annee_nm1 or '-'} — Résa": nb_nm1 if annee_nm1 else "—",
            "Δ Résa": evol_nb if annee_nm1 else "—",
            f"{annee_n} — CA": _euro(ca_n),
            f"{annee_nm1 or '-'} — CA": _euro(ca_nm1) if annee_nm1 else "—",
            "Δ CA": evol_ca if annee_nm1 else "—",
            f"{annee_n} — Nuitées": nu_n,
            f"{annee_nm1 or '-'} — Nuitées": nu_nm1 if annee_nm1 else "—",
        })

    # Ligne TOTAL
    evol_nb_t = f"{((total_n['nb'] - total_nm1['nb']) / total_nm1['nb'] * 100):+.0f}%" if total_nm1['nb'] else "—"
    evol_ca_t = f"{((total_n['ca'] - total_nm1['ca']) / total_nm1['ca'] * 100):+.0f}%" if total_nm1['ca'] else "—"
    rows.append({
        "Mois": "TOTAL",
        f"{annee_n} — Résa": total_n["nb"],
        f"{annee_nm1 or '-'} — Résa": total_nm1["nb"] if annee_nm1 else "—",
        "Δ Résa": evol_nb_t if annee_nm1 else "—",
        f"{annee_n} — CA": _euro(total_n["ca"]),
        f"{annee_nm1 or '-'} — CA": _euro(total_nm1["ca"]) if annee_nm1 else "—",
        "Δ CA": evol_ca_t if annee_nm1 else "—",
        f"{annee_n} — Nuitées": total_n["nuits"],
        f"{annee_nm1 or '-'} — Nuitées": total_nm1["nuits"] if annee_nm1 else "—",
    })

    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    # KPIs annuels
    if annee_nm1:
        st.divider()
        st.subheader(f"📈 Évolution annuelle {annee_nm1} → {annee_n}")
        c1, c2, c3 = st.columns(3)
        delta_nb = total_n["nb"] - total_nm1["nb"]
        delta_ca = total_n["ca"] - total_nm1["ca"]
        delta_nu = total_n["nuits"] - total_nm1["nuits"]
        c1.metric(f"📅 Réservations {annee_n}", total_n["nb"], f"{delta_nb:+d} vs {annee_nm1}")
        c2.metric(f"💰 CA Brut {annee_n}", _euro(total_n["ca"]), f"{delta_ca:+,.0f} €".replace(",", " "))
        c3.metric(f"🌙 Nuitées {annee_n}", total_n["nuits"], f"{delta_nu:+d} vs {annee_nm1}")

    # Graphique
    if annee_nm1:
        st.divider()
        st.subheader("📊 Graphique comparatif")
        import pandas as _pd
        chart_df = _pd.DataFrame({
            "Mois": [mois_labels[m] for m in range(1, 13)],
            str(annee_n): [df_n_dict.get(m, {}).get("ca_brut", 0) if df_n_dict.get(m) is not None else 0 for m in range(1, 13)],
            str(annee_nm1): [df_nm1_dict.get(m, {}).get("ca_brut", 0) if df_nm1_dict.get(m) is not None else 0 for m in range(1, 13)],
        })
        st.bar_chart(chart_df, x="Mois", y=[str(annee_n), str(annee_nm1)])


def _show_pace_by_prise(df: pd.DataFrame) -> None:
    st.subheader("📅 Comparaison par date de prise de réservation")
    st.caption("Le rythme d'enregistrement : combien de résa ont été prises depuis le "
               "1er janvier de chaque année, cumulé jour après jour.")

    if "date_prise_reservation" not in df.columns:
        st.warning("⚠️ La colonne `date_prise_reservation` n'existe pas encore. "
                   "Mettez à jour l'app Streamlit.")
        return

    df_prise = df[df["date_prise_reservation"].notna()].copy()
    nb_prise = len(df_prise)
    nb_total = len(df)
    pct = (nb_prise / nb_total * 100) if nb_total else 0

    st.info(f"📊 **{nb_prise} réservations sur {nb_total}** ont une date de prise renseignée "
            f"({pct:.0f}%). Les autres ont été importées sans cette info. Muse remplit ce champ "
            f"automatiquement pour les nouvelles résa et pour l'historique 2025-2026.")

    if df_prise.empty:
        st.warning("Aucune réservation avec une date de prise renseignée pour l'instant. "
                   "Attendez que Muse ait traité l'historique, ou saisissez quelques résa "
                   "manuellement avec la date de prise.")
        return

    df_prise["annee_prise"] = df_prise["date_prise_reservation"].dt.year
    df_prise["jour_annee"] = df_prise["date_prise_reservation"].dt.dayofyear

    annees_dispo = sorted(df_prise["annee_prise"].unique(), reverse=True)

    col1, col2 = st.columns(2)
    with col1:
        annee_n = st.selectbox("Année de référence (N)", annees_dispo, index=0, key="pace_prise_n")
    with col2:
        annees_autres = [a for a in annees_dispo if a != annee_n]
        annee_nm1 = st.selectbox(
            "Comparer avec (N-1)",
            annees_autres,
            index=0 if annees_autres else None,
            key="pace_prise_nm1",
        ) if annees_autres else None

    # Courbe cumulée
    def _cumul(annee):
        df_a = df_prise[df_prise["annee_prise"] == annee].copy()
        df_a = df_a.sort_values("date_prise_reservation")
        df_a["cumul_nb"] = range(1, len(df_a) + 1)
        df_a["cumul_ca"] = df_a["prix_brut"].cumsum()
        return df_a

    df_n = _cumul(annee_n)
    df_nm1 = _cumul(annee_nm1) if annee_nm1 else pd.DataFrame()

    st.subheader("📈 Cumul de résa prises depuis le 1er janvier")
    chart_n = df_n[["jour_annee", "cumul_nb"]].rename(columns={"cumul_nb": f"{annee_n}"})
    if not df_nm1.empty:
        chart_nm1 = df_nm1[["jour_annee", "cumul_nb"]].rename(columns={"cumul_nb": f"{annee_nm1}"})
        chart = pd.merge(chart_n, chart_nm1, on="jour_annee", how="outer").sort_values("jour_annee")
    else:
        chart = chart_n
    st.line_chart(chart, x="jour_annee")

    # Point du jour
    jour_actuel = date.today().timetuple().tm_yday
    nb_n_a_ce_jour = len(df_n[df_n["jour_annee"] <= jour_actuel])
    if annee_nm1:
        nb_nm1_a_ce_jour = len(df_nm1[df_nm1["jour_annee"] <= jour_actuel])
        c1, c2, c3 = st.columns(3)
        c1.metric(f"Au {date.today().strftime('%d/%m')} {annee_n}", nb_n_a_ce_jour)
        c2.metric(f"Au {date.today().strftime('%d/%m')} {annee_nm1}", nb_nm1_a_ce_jour)
        delta = nb_n_a_ce_jour - nb_nm1_a_ce_jour
        pct = (delta / nb_nm1_a_ce_jour * 100) if nb_nm1_a_ce_jour else 0
        c3.metric("Évolution", f"{delta:+d}", f"{pct:+.0f}%")


if __name__ == "__main__":
    show()
