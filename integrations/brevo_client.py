"""Client Brevo (ex-Sendinblue) pour envoi d'emails et SMS."""
import requests
from config import BREVO_API_KEY, EMAIL_FROM

BREVO_EMAIL_URL = "https://api.brevo.com/v3/smtp/email"
BREVO_SMS_URL   = "https://api.brevo.com/v3/transactionalSMS/sms"


def _log_envoi(**kwargs):
    """Trace un envoi dans l'historique. Fire-and-forget."""
    try:
        from database.envois_messages_repo import log_envoi
        log_envoi(**kwargs)
    except Exception:
        pass


def send_email(to_email: str, to_name: str, subject: str, html: str,
               moment: str = "manuel", propriete_id: int = None,
               reservation_id: int = None, template_id: int = None,
               envoye_par: str = "systeme") -> dict:
    """Envoie un email via Brevo. Retourne {'ok': bool, 'error': str|None}."""
    if not BREVO_API_KEY:
        _log_envoi(canal="email", destinataire_adresse=to_email, destinataire_nom=to_name,
                   contenu=html, sujet=subject, moment=moment, statut="echec",
                   erreur="BREVO_API_KEY non configurée",
                   propriete_id=propriete_id, reservation_id=reservation_id,
                   template_id=template_id, envoye_par=envoye_par)
        return {"ok": False, "error": "BREVO_API_KEY non configurée"}
    if not to_email:
        _log_envoi(canal="email", destinataire_nom=to_name, contenu=html, sujet=subject,
                   moment=moment, statut="echec", erreur="Email destinataire manquant",
                   propriete_id=propriete_id, reservation_id=reservation_id,
                   envoye_par=envoye_par)
        return {"ok": False, "error": "Email destinataire manquant"}

    headers = {
        "api-key": BREVO_API_KEY,
        "Content-Type": "application/json"
    }
    payload = {
        "sender":      {"email": EMAIL_FROM or "noreply@example.com", "name": "Vacances-Locations"},
        "to":          [{"email": to_email, "name": to_name}],
        "subject":     subject,
        "htmlContent": html,
    }
    try:
        r = requests.post(BREVO_EMAIL_URL, json=payload, headers=headers, timeout=10)
        if r.status_code in (200, 201):
            msg_id = r.json().get("messageId") if r.headers.get("Content-Type", "").startswith("application/json") else None
            _log_envoi(canal="email", destinataire_adresse=to_email, destinataire_nom=to_name,
                       contenu=html, sujet=subject, moment=moment, statut="envoye",
                       propriete_id=propriete_id, reservation_id=reservation_id,
                       template_id=template_id, source_id=str(msg_id or ""),
                       envoye_par=envoye_par)
            return {"ok": True, "error": None}
        err = f"HTTP {r.status_code}: {r.text[:200]}"
        _log_envoi(canal="email", destinataire_adresse=to_email, destinataire_nom=to_name,
                   contenu=html, sujet=subject, moment=moment, statut="echec", erreur=err,
                   propriete_id=propriete_id, reservation_id=reservation_id,
                   template_id=template_id, envoye_par=envoye_par)
        return {"ok": False, "error": err}
    except Exception as e:
        _log_envoi(canal="email", destinataire_adresse=to_email, destinataire_nom=to_name,
                   contenu=html, sujet=subject, moment=moment, statut="echec", erreur=str(e),
                   propriete_id=propriete_id, reservation_id=reservation_id,
                   template_id=template_id, envoye_par=envoye_par)
        return {"ok": False, "error": str(e)}


def send_sms(to_phone: str, message: str, sender: str = "VacLoc",
             moment: str = "manuel", to_name: str = "",
             propriete_id: int = None, reservation_id: int = None,
             template_id: int = None, envoye_par: str = "systeme") -> dict:
    """Envoie un SMS via Brevo."""
    if not BREVO_API_KEY:
        _log_envoi(canal="sms", destinataire_adresse=to_phone, destinataire_nom=to_name,
                   contenu=message, moment=moment, statut="echec",
                   erreur="BREVO_API_KEY non configurée",
                   propriete_id=propriete_id, reservation_id=reservation_id,
                   template_id=template_id, envoye_par=envoye_par)
        return {"ok": False, "error": "BREVO_API_KEY non configurée"}
    if not to_phone:
        _log_envoi(canal="sms", destinataire_nom=to_name, contenu=message, moment=moment,
                   statut="echec", erreur="Numéro de téléphone manquant",
                   propriete_id=propriete_id, reservation_id=reservation_id,
                   envoye_par=envoye_par)
        return {"ok": False, "error": "Numéro de téléphone manquant"}

    headers = {
        "api-key": BREVO_API_KEY,
        "Content-Type": "application/json"
    }
    # Nettoyage numéro : garder uniquement chiffres et +
    phone = "".join(c for c in to_phone if c.isdigit() or c == "+")
    if not phone.startswith("+"):
        phone = "+" + phone

    payload = {
        "sender":    sender[:11],
        "recipient": phone,
        "content":   message[:160],
        "type":      "transactional",
    }
    try:
        r = requests.post(BREVO_SMS_URL, json=payload, headers=headers, timeout=10)
        if r.status_code in (200, 201):
            sid = None
            try:
                sid = r.json().get("messageId")
            except Exception:
                pass
            _log_envoi(canal="sms", destinataire_adresse=phone, destinataire_nom=to_name,
                       contenu=message, moment=moment, statut="envoye",
                       propriete_id=propriete_id, reservation_id=reservation_id,
                       template_id=template_id, source_id=str(sid or ""),
                       envoye_par=envoye_par)
            return {"ok": True, "error": None}
        err = f"HTTP {r.status_code}: {r.text[:200]}"
        _log_envoi(canal="sms", destinataire_adresse=phone, destinataire_nom=to_name,
                   contenu=message, moment=moment, statut="echec", erreur=err,
                   propriete_id=propriete_id, reservation_id=reservation_id,
                   template_id=template_id, envoye_par=envoye_par)
        return {"ok": False, "error": err}
    except Exception as e:
        _log_envoi(canal="sms", destinataire_adresse=phone, destinataire_nom=to_name,
                   contenu=message, moment=moment, statut="echec", erreur=str(e),
                   propriete_id=propriete_id, reservation_id=reservation_id,
                   template_id=template_id, envoye_par=envoye_par)
        return {"ok": False, "error": str(e)}
