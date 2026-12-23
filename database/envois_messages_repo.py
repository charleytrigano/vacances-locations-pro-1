"""
database/envois_messages_repo.py
───────────────────────────────────────────────
Dépôt pour l'historique des messages envoyés aux clients.

API:
    log_envoi(canal, destinataire_adresse, ...) -> None
        Trace un envoi (email, SMS, WhatsApp, Pushover).
        Fire-and-forget : n'échoue jamais pour ne pas bloquer l'envoi réel.

    fetch_envois(...) -> list[dict]
        Récupère l'historique avec filtres (canal, propriete_id, dates, etc.).
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from database.supabase_client import get_supabase

TABLE = "envois_messages"


def log_envoi(
    canal: str,                                   # 'email' | 'sms' | 'whatsapp' | 'pushover'
    destinataire_adresse: str = "",              # email, +33xxx, user_key pushover
    destinataire_nom: str = "",
    contenu: str = "",
    sujet: str = "",
    moment: str = "manuel",                       # 'confirmation', 'j-3', 'arrivee', 'manuel', etc.
    statut: str = "envoye",                       # 'envoye', 'echec'
    erreur: Optional[str] = None,
    propriete_id: Optional[int] = None,
    reservation_id: Optional[int] = None,
    template_id: Optional[int] = None,
    source_id: Optional[str] = None,
    envoye_par: str = "systeme",
) -> None:
    """Trace un envoi dans la table envois_messages.

    Fire-and-forget : si l'insertion échoue (Supabase down, etc.), on log
    l'erreur mais on ne propage pas — pour ne pas casser l'envoi réel.
    """
    try:
        sb = get_supabase()
        if sb is None:
            return

        data = {
            "canal":                canal,
            "destinataire_adresse": destinataire_adresse or None,
            "destinataire_nom":     destinataire_nom or None,
            "contenu":              (contenu or "")[:5000],   # évite les contenus trop longs
            "sujet":                sujet or None,
            "moment":               moment or None,
            "statut":               statut,
            "erreur":               erreur,
            "propriete_id":         propriete_id,
            "reservation_id":       reservation_id,
            "template_id":          template_id,
            "source_id":            source_id,
            "envoye_par":           envoye_par,
        }
        sb.table(TABLE).insert(data).execute()
    except Exception as e:
        # Ne JAMAIS planter l'envoi réel à cause du log
        try:
            print(f"[envois_messages_repo] log_envoi error: {e}")
        except Exception:
            pass


def fetch_envois(
    limit: int = 500,
    canal: Optional[str] = None,
    propriete_id: Optional[int] = None,
    reservation_id: Optional[int] = None,
    statut: Optional[str] = None,
    date_min: Optional[str] = None,       # ISO date
    date_max: Optional[str] = None,       # ISO date
) -> list[dict]:
    """Retourne l'historique filtré, le plus récent en premier."""
    sb = get_supabase()
    if sb is None:
        return []

    try:
        q = sb.table(TABLE).select("*").order("created_at", desc=True).limit(limit)
        if canal:
            q = q.eq("canal", canal)
        if propriete_id is not None:
            q = q.eq("propriete_id", propriete_id)
        if reservation_id is not None:
            q = q.eq("reservation_id", reservation_id)
        if statut:
            q = q.eq("statut", statut)
        if date_min:
            q = q.gte("created_at", date_min)
        if date_max:
            q = q.lte("created_at", date_max)
        return q.execute().data or []
    except Exception as e:
        print(f"[envois_messages_repo] fetch_envois error: {e}")
        return []


def count_envois_last_30d() -> dict:
    """Compteurs rapides pour la page admin."""
    sb = get_supabase()
    if sb is None:
        return {"total": 0, "email": 0, "sms": 0, "whatsapp": 0, "pushover": 0}

    from datetime import timedelta
    cutoff = (datetime.utcnow() - timedelta(days=30)).isoformat()

    try:
        rows = (sb.table(TABLE)
                  .select("canal, statut")
                  .gte("created_at", cutoff)
                  .execute().data) or []
        counts = {"total": len(rows), "email": 0, "sms": 0, "whatsapp": 0, "pushover": 0,
                  "echecs": 0}
        for r in rows:
            c = r.get("canal", "")
            if c in counts:
                counts[c] += 1
            if r.get("statut") == "echec":
                counts["echecs"] += 1
        return counts
    except Exception:
        return {"total": 0, "email": 0, "sms": 0, "whatsapp": 0, "pushover": 0, "echecs": 0}
