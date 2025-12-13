"""API routes per inviare messaggi dal PM ai guest."""

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from firebase_admin import firestore
from pydantic import BaseModel, Field

from ...dependencies.firebase import get_firestore_client
from ...repositories import HostEmailIntegrationRepository
from ...services.gmail_service import GmailService

logger = logging.getLogger(__name__)

router = APIRouter()


class SendMessageRequest(BaseModel):
    """Request per inviare un messaggio dal PM al guest."""
    
    host_id: str = Field(..., alias="hostId")
    property_id: str = Field(..., alias="propertyId")
    client_id: str = Field(..., alias="clientId")
    reservation_id: Optional[str] = Field(None, alias="reservationId")
    message: str = Field(..., min_length=1)


class SendMessageResponse(BaseModel):
    """Response dopo invio messaggio."""
    
    success: bool
    message_id: Optional[str] = None
    channel: Optional[str] = None
    error: Optional[str] = None


@router.post(
    "/send",
    response_model=SendMessageResponse,
    status_code=status.HTTP_200_OK,
)
def send_message_from_pm(
    payload: SendMessageRequest,
    firestore_client: firestore.Client = Depends(get_firestore_client),
) -> SendMessageResponse:
    """
    Invia un messaggio dal PM al guest.
    
    Determina automaticamente il canale (Gmail o Booking.com) in base ai messaggi esistenti
    nella conversazione e invia il messaggio tramite il canale appropriato.
    
    Args:
        payload: Richiesta con hostId, propertyId, clientId, reservationId (opzionale), message
        firestore_client: Client Firestore
        
    Returns:
        SendMessageResponse con esito dell'invio
    """
    try:
        # 1. Recupera il client per ottenere l'email
        client_doc = firestore_client.collection("clients").document(payload.client_id).get()
        if not client_doc.exists:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Cliente {payload.client_id} non trovato",
            )
        
        client_data = client_doc.to_dict()
        client_email = client_data.get("email")
        assigned_host_id = client_data.get("assignedHostId")
        
        # Verifica che il cliente appartenga all'host
        if assigned_host_id != payload.host_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cliente non appartiene all'host specificato",
            )
        
        # Gestione clienti test: salva direttamente senza inviare email
        if client_data.get("isTest"):
            messages_ref = (
                firestore_client
                .collection("properties")
                .document(payload.property_id)
                .collection("conversations")
                .document(payload.client_id)
                .collection("messages")
            )
            
            message_data = {
                "sender": "host_manual",
                "text": payload.message,
                "timestamp": firestore.SERVER_TIMESTAMP,
                "source": "manual_reply",
                "reservationId": payload.reservation_id,
                "channel": "test",
                "isTest": True,
            }
            
            _, message_doc_ref = messages_ref.add(message_data)
            message_id = message_doc_ref.id
            
            logger.info(f"[MESSAGES] ✅ Messaggio TEST PM salvato: id={message_id}")
            
            return SendMessageResponse(
                success=True,
                message_id=message_id,
                channel="test",
            )
        
        if not client_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email cliente non trovata",
            )
        
        # 2. Determina il canale guardando i messaggi esistenti nella conversazione
        messages_ref = (
            firestore_client
            .collection("properties")
            .document(payload.property_id)
            .collection("conversations")
            .document(payload.client_id)
            .collection("messages")
        )
        
        # Recupera gli ultimi messaggi per determinare il canale
        try:
            query = messages_ref.order_by("timestamp", direction=firestore.Query.DESCENDING).limit(10)
            existing_messages = list(query.get())
        except Exception:
            # Se non ci sono indici o messaggi, prova senza order_by
            existing_messages = list(messages_ref.limit(10).get())
        
        channel = None
        last_gmail_message_id = None
        last_gmail_thread_id = None
        last_subject = None
        
        for msg_doc in existing_messages:
            msg_data = msg_doc.to_dict()
            
            # Se trovi un gmailMessageId, è un canale Gmail
            if msg_data.get("gmailMessageId"):
                channel = "gmail"
                last_gmail_message_id = msg_data.get("gmailMessageId")
                # Cerca thread_id o references nel messaggio
                last_gmail_thread_id = msg_data.get("threadId") or msg_data.get("references")
                # Cerca subject se disponibile
                last_subject = msg_data.get("subject") or msg_data.get("emailSubject")
                break
            
            # Se trovi un bookingMessageId, è un canale Booking.com
            if msg_data.get("bookingMessageId"):
                channel = "booking"
                # TODO: Implementare supporto Booking.com
                break
        
        # Se non hai trovato canale, usa Gmail come default (assumiamo che ci sia un'integrazione email)
        if not channel:
            channel = "gmail"
        
        # 3. Invia il messaggio tramite il canale appropriato
        if channel == "gmail":
            # Recupera l'integrazione Gmail per l'host
            integration_repo = HostEmailIntegrationRepository(firestore_client)
            
            # Cerca l'integrazione email dell'host (potrebbe essere più di una)
            # Per ora prendiamo la prima integrazione attiva dell'host
            # TODO: Migliorare la logica per trovare l'integrazione corretta
            integrations = list(
                firestore_client.collection("hostEmailIntegrations")
                .where("hostId", "==", payload.host_id)
                .where("status", "==", "connected")
                .limit(1)
                .get()
            )
            
            if not integrations:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Nessuna integrazione Gmail attiva trovata per questo host",
                )
            
            integration_doc = integrations[0]
            integration_data = integration_doc.to_dict()
            email_address = integration_data.get("emailAddress")
            
            if not email_address:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Indirizzo email integrazione non trovato",
                )
            
            # Costruisci la subject (usa "Re:" se c'era una subject precedente, altrimenti crea nuova)
            if last_subject:
                subject = last_subject
                if not subject.lower().startswith("re:"):
                    subject = f"Re: {subject}"
            else:
                # Se non c'è subject precedente, creane uno nuovo
                subject = f"Messaggio da {email_address}"
            
            # Carica l'integrazione
            integration = integration_repo.get_by_email(email_address)
            if not integration:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Integrazione Gmail non trovata per {email_address}",
                )
            
            # Invia il messaggio tramite GmailService
            gmail_service = GmailService()
            
            send_result = gmail_service.send_reply(
                integration=integration,
                to_email=client_email,
                subject=subject,
                body=payload.message,
                in_reply_to=last_gmail_message_id,
                references=last_gmail_thread_id or last_gmail_message_id,
            )
            
            message_id = send_result.get("messageId")
            
            # 4. Salva il messaggio in Firestore
            message_data = {
                "sender": "host_manual",  # Distingue dai messaggi AI
                "text": payload.message,
                "timestamp": firestore.SERVER_TIMESTAMP,
                "source": "manual_reply",
                "gmailMessageId": message_id,
                "replyMessageId": message_id,
                "reservationId": payload.reservation_id,
                "channel": "gmail",
            }
            
            messages_ref.add(message_data)
            
            logger.info(
                f"[MESSAGES] ✅ Messaggio PM inviato: "
                f"host={payload.host_id}, client={payload.client_id}, "
                f"messageId={message_id}"
            )
            
            return SendMessageResponse(
                success=True,
                message_id=message_id,
                channel="gmail",
            )
        
        elif channel == "booking":
            # TODO: Implementare supporto Booking.com
            raise HTTPException(
                status_code=status.HTTP_501_NOT_IMPLEMENTED,
                detail="Invio messaggi tramite Booking.com non ancora implementato",
            )
        
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Canale sconosciuto: {channel}",
            )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[MESSAGES] ❌ Errore invio messaggio PM: {e}", exc_info=True)
        return SendMessageResponse(
            success=False,
            error=str(e),
        )

