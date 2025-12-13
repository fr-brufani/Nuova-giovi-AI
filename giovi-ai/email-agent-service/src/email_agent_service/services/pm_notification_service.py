from __future__ import annotations

import logging
from typing import Optional

from firebase_admin import firestore

from ..config.settings import get_settings
from ..services.guest_message_pipeline import GuestMessageContext
from ..repositories.host_email_integrations import HostEmailIntegrationRepository
from ..services.gmail_service import GmailService

logger = logging.getLogger(__name__)


class PMNotificationService:
    """Service per inviare email di notifica ai property manager quando l'AI non può rispondere."""

    def __init__(self, firestore_client: firestore.Client):
        self._firestore_client = firestore_client
        self._settings = get_settings()
        self._integration_repo = HostEmailIntegrationRepository(firestore_client)
        self._gmail_service = GmailService(self._integration_repo)

    def send_notification(
        self,
        context: GuestMessageContext,
        guest_message: str,
        reason: Optional[str] = None,
    ) -> bool:
        """
        Invia email di notifica al property manager quando l'AI non può rispondere.
        
        Args:
            context: Contesto del messaggio guest
            guest_message: Messaggio originale del cliente
            reason: Motivo per cui l'AI non può rispondere
        
        Returns:
            True se email inviata con successo, False altrimenti
        """
        try:
            # Recupera email del PM dal documento host
            pm_email = self._get_pm_email(context.host_id)
            if not pm_email:
                logger.warning(
                    f"[PM_NOTIFICATION] Email PM non trovata per host_id={context.host_id}"
                )
                return False

            # Costruisci email
            email_subject = f"[Giovi AI] Richiede la tua attenzione: messaggio da {context.client_name or 'Cliente'}"
            email_body = self._build_email_body(context, guest_message, reason)

            # Invia email
            success = self._send_email(
                to_email=pm_email,
                subject=email_subject,
                body=email_body,
            )

            if success:
                logger.info(
                    f"[PM_NOTIFICATION] ✅ Email inviata a PM: {pm_email} "
                    f"(host_id={context.host_id}, client_id={context.client_id})"
                )
            else:
                logger.error(
                    f"[PM_NOTIFICATION] ❌ Errore invio email a PM: {pm_email}"
                )

            return success

        except Exception as e:
            logger.error(
                f"[PM_NOTIFICATION] Errore invio notifica PM: {e}",
                exc_info=True,
            )
            return False

    def _get_pm_email(self, host_id: str) -> Optional[str]:
        """Recupera l'email del property manager dal documento host."""
        try:
            host_doc = self._firestore_client.collection("hosts").document(host_id).get()
            if not host_doc.exists:
                return None

            host_data = host_doc.to_dict()
            # Cerca email in vari campi possibili
            email = (
                host_data.get("email") or
                host_data.get("pmEmail") or
                host_data.get("contactEmail")
            )
            
            return email.lower().strip() if email else None

        except Exception as e:
            logger.error(
                f"[PM_NOTIFICATION] Errore recupero email PM per host_id={host_id}: {e}",
                exc_info=True,
            )
            return None

    def _build_email_body(
        self,
        context: GuestMessageContext,
        guest_message: str,
        reason: Optional[str],
    ) -> str:
        """Costruisce il corpo dell'email di notifica."""
        
        pm_name = "Property Manager"  # Potremmo recuperarlo dal documento host se necessario
        
        # Costruisci summary del contesto disponibile
        context_summary = []
        if context.property_name:
            context_summary.append(f"Property: {context.property_name}")
        if context.property_data:
            property_data = context.property_data
            if property_data.get("address"):
                context_summary.append(f"Indirizzo: {property_data['address']}")
            if property_data.get("city"):
                context_summary.append(f"Città: {property_data['city']}")

        context_text = "\n".join(f"- {item}" for item in context_summary) if context_summary else "Nessun contesto disponibile"

        body = f"""Ciao {pm_name},

Un cliente ha inviato un messaggio che richiede la tua attenzione.

**Dettagli:**
- Cliente: {context.client_name or 'N/A'} ({context.client_email or 'N/A'})
- Property: {context.property_name or 'N/A'}
- Prenotazione ID: {context.reservation_id}
- Data messaggio: {self._format_timestamp()}

**Messaggio del cliente:**
"{guest_message}"

**Motivo richiesta manuale:**
{reason or "L'AI non ha le informazioni necessarie per rispondere."}

**Contesto disponibile:**
{context_text}

Puoi rispondere direttamente al cliente tramite la piattaforma Giovi AI o via email.

---
Giovi AI
"""
        return body

    def _format_timestamp(self) -> str:
        """Formatta il timestamp corrente."""
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def _send_email(self, to_email: str, subject: str, body: str) -> bool:
        """
        Invia email usando Gmail API tramite fr.brufani@gmail.com.
        
        Args:
            to_email: Email destinatario
            subject: Oggetto email
            body: Corpo email (testo)
        
        Returns:
            True se invio riuscito, False altrimenti
        """
        try:
            # Recupera email mittente da variabile d'ambiente (fr.brufani@gmail.com)
            giovi_email = self._settings.giovi_ai_email_address
            if not giovi_email:
                logger.warning(
                    "[PM_NOTIFICATION] GIOVI_AI_EMAIL_ADDRESS non configurato. "
                    "Impossibile inviare email di notifica."
                )
                return False

            # Recupera integrazione Gmail per fr.brufani@gmail.com
            integration = self._integration_repo.get_by_email(giovi_email)
            if not integration:
                logger.warning(
                    f"[PM_NOTIFICATION] Integrazione Gmail non trovata per {giovi_email}. "
                    "Assicurati che l'account sia stato autorizzato via OAuth."
                )
                return False

            # Invia email tramite Gmail API
            send_result = self._gmail_service.send_reply(
                integration=integration,
                to_email=to_email,
                subject=subject,
                body=body,
            )

            if send_result.get("messageId"):
                logger.info(
                    f"[PM_NOTIFICATION] ✅ Email inviata tramite Gmail API: messageId={send_result.get('messageId')}"
                )
                return True
            else:
                logger.error(
                    "[PM_NOTIFICATION] ❌ Email inviata ma messageId non presente nella risposta"
                )
                return False

        except Exception as e:
            logger.error(
                f"[PM_NOTIFICATION] Errore invio email via Gmail API: {e}",
                exc_info=True,
            )
            return False

