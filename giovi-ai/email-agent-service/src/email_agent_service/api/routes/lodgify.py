"""API routes per integrazione Lodgify."""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from firebase_admin import firestore

from ...dependencies.firebase import get_firestore_client
from ...models.integrations import (
    LodgifyConfigureRequest,
    LodgifyConfigureResponse,
    LodgifyStatusResponse,
    LodgifyTestRequest,
    LodgifyTestResponse,
    LodgifyToggleRequest,
)
from ...repositories import LodgifyIntegrationsRepository, PropertiesRepository
from ...services.integrations.lodgify_client import LodgifyClient
from ...services.integrations.lodgify_helper import is_lodgify_active_for_host
from ...services.integrations.lodgify_mapper import LodgifyMapper
from ...services.guest_message_pipeline import GuestMessagePipelineService
from ...services.persistence_service import PersistenceService
from ...config.settings import get_settings

logger = logging.getLogger(__name__)

router = APIRouter()


def verify_webhook_signature(
    payload_body: bytes,
    signature_header: Optional[str],
    secret: str,
) -> bool:
    """
    Verifica signature HMAC SHA256 del webhook Lodgify.
    
    Args:
        payload_body: Body della richiesta (bytes)
        signature_header: Valore header ms-signature (formato: "sha256=SIGNATURE")
        secret: Secret del webhook
        
    Returns:
        True se signature valida, False altrimenti
    """
    if not signature_header or not secret:
        return False
    
    try:
        # Estrai signature dall'header (formato: "sha256=SIGNATURE")
        if "sha256=" in signature_header.lower():
            received_signature = signature_header.split("sha256=", 1)[1].strip()
        else:
            received_signature = signature_header.strip()
        
        # Calcola signature attesa
        expected_signature = hmac.new(
            secret.encode("utf-8"),
            payload_body,
            hashlib.sha256,
        ).hexdigest().upper()
        
        # Confronta (Lodgify usa uppercase)
        received_signature_upper = received_signature.upper()
        return hmac.compare_digest(expected_signature, received_signature_upper)
    except Exception as e:
        logger.error(f"Errore verifica signature: {e}")
        return False


def extract_host_id_from_payload(
    payload: dict,
    firestore_client: firestore.Client,
) -> Optional[str]:
    """
    Estrae host_id dal payload webhook Lodgify.
    
    Per booking_change: da booking.property_id → property → hostId
    Per guest_message_received: da inbox_uid → booking_id → booking_details → property_id → hostId
    
    Args:
        payload: Payload webhook
        firestore_client: Client Firestore
        
    Returns:
        host_id o None se non trovato
    """
    event = payload.get("event")
    
    if event == "booking_change":
        booking = payload.get("booking", {})
        property_id = booking.get("property_id") or (booking.get("property") or {}).get("id")
        
        if property_id:
            # Cerca property in Firestore
            properties_repo = PropertiesRepository(firestore_client)
            # Lodgify usa property_id come external_id o id
            # Cerca per property_external_id o name
            property_data = properties_repo.get_by_id(str(property_id))
            if property_data:
                return property_data.get("hostId")
            
            # Se non trovata, cerca per external_id
            # TODO: potrebbe essere necessario mapping property Lodgify → giovi_ai
    
    elif event == "guest_message_received":
        # Per guest_message_received, abbiamo bisogno di booking_id
        # da inbox_uid (es. "B12345" → 12345)
        inbox_uid = payload.get("inbox_uid")
        if inbox_uid:
            try:
                booking_id = int(inbox_uid.lstrip("B"))
                # TODO: recuperare booking_details da Lodgify API per ottenere property_id
                # Per ora, ritorna None (sarà gestito nel webhook handler)
            except (ValueError, AttributeError):
                pass
    
    return None


@router.post(
    "/webhook",
    status_code=status.HTTP_200_OK,
)
async def lodgify_webhook(
    request: Request,
    firestore_client: firestore.Client = Depends(get_firestore_client),
) -> Response:
    """
    Endpoint webhook Lodgify per ricevere eventi real-time.
    
    Supporta eventi:
    - booking_change: Nuova/modificata prenotazione
    - guest_message_received: Nuovo messaggio guest
    
    Verifica signature HMAC SHA256 e processa payload.
    """
    try:
        # Leggi body raw per verifica signature
        body_bytes = await request.body()
        payload = await request.json()
        
        # Estrai signature header
        signature_header = request.headers.get("ms-signature")
        event = payload.get("event")
        
        logger.info(f"[LODGIFY_WEBHOOK] Evento ricevuto: {event}")
        
        # Estrai host_id
        host_id = extract_host_id_from_payload(payload, firestore_client)
        
        if not host_id:
            logger.warning(f"[LODGIFY_WEBHOOK] Host ID non trovato nel payload")
            # Ritorna 200 OK ma non processa (evita retry Lodgify)
            return Response(status_code=status.HTTP_200_OK)
        
        # Verifica se Lodgify è attivo per questo host
        if not is_lodgify_active_for_host(host_id, firestore_client):
            logger.info(f"[LODGIFY_WEBHOOK] Lodgify non attivo per host {host_id}, ignora webhook")
            return Response(status_code=status.HTTP_200_OK)
        
        # Recupera secret per verifica signature
        integrations_repo = LodgifyIntegrationsRepository(firestore_client)
        webhook_secret = integrations_repo.get_webhook_secret(host_id, event)
        
        # Verifica signature se secret disponibile
        if webhook_secret:
            if not verify_webhook_signature(body_bytes, signature_header, webhook_secret):
                logger.warning(f"[LODGIFY_WEBHOOK] Signature non valida per host {host_id}")
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid webhook signature",
                )
        else:
            logger.warning(f"[LODGIFY_WEBHOOK] Secret non disponibile per host {host_id}, salta verifica signature")
        
        # Processa evento
        mapper = LodgifyMapper()
        persistence_service = PersistenceService(firestore_client)
        
        if event == "booking_change":
            # Mappa booking a ParsedEmail
            parsed_email = mapper.map_booking_webhook_to_parsed_email(payload, host_id)
            # Salva in Firestore
            persistence_service.save_parsed_email(parsed_email, host_id)
            logger.info(f"[LODGIFY_WEBHOOK] Booking salvato: {parsed_email.reservation.reservation_id if parsed_email.reservation else 'N/A'}")
        
        elif event == "guest_message_received":
            # Recupera booking_details da Lodgify API
            integration = integrations_repo.get_integration(host_id)
            if not integration or not integration.get("apiKey"):
                logger.error(f"[LODGIFY_WEBHOOK] API key non disponibile per host {host_id}")
                return Response(status_code=status.HTTP_200_OK)
            
            api_key = integration["apiKey"]
            client = LodgifyClient(api_key=api_key)
            
            # Estrai booking_id da inbox_uid
            inbox_uid = payload.get("inbox_uid")
            booking_id = None
            if inbox_uid:
                try:
                    booking_id = int(inbox_uid.lstrip("B"))
                except (ValueError, AttributeError):
                    logger.warning(f"[LODGIFY_WEBHOOK] Could not extract booking_id from inbox_uid: {inbox_uid}")
            
            if booking_id:
                # Recupera booking_details
                booking_details = client.get_booking_details(booking_id)
                
                # Mappa messaggio a ParsedEmail
                parsed_email = mapper.map_message_webhook_to_parsed_email(
                    payload,
                    booking_details,
                    host_id,
                )
                
                # Salva in Firestore
                persistence_service.save_parsed_email(parsed_email, host_id)
                
                # Processa messaggio per AI reply se necessario
                pipeline_service = GuestMessagePipelineService(firestore_client)
                should_process, client_id = pipeline_service.should_process_message(
                    parsed_email,
                    host_id,
                )
                
                if should_process and client_id:
                    # Estrarre contesto e generare risposta AI
                    context = pipeline_service.extract_context(
                        parsed_email,
                        host_id,
                        client_id,
                    )
                    if context:
                        # Trigger AI reply (questo sarà gestito dal sistema esistente)
                        logger.info(f"[LODGIFY_WEBHOOK] Messaggio processato per AI reply: client_id={client_id}")
                
                logger.info(f"[LODGIFY_WEBHOOK] Messaggio salvato e processato")
        
        return Response(status_code=status.HTTP_200_OK)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[LODGIFY_WEBHOOK] Errore processamento webhook: {e}", exc_info=True)
        # Ritorna 200 OK per evitare retry Lodgify (processeremo manualmente se necessario)
        return Response(status_code=status.HTTP_200_OK)


@router.post(
    "/test",
    response_model=LodgifyTestResponse,
    status_code=status.HTTP_200_OK,
)
def test_lodgify_connection(
    request: LodgifyTestRequest,
) -> LodgifyTestResponse:
    """
    Testa connessione API Lodgify senza salvare configurazione.
    """
    api_key = request.api_key
    
    if not api_key:
        return LodgifyTestResponse(
            connected=False,
            error="API key non fornita",
        )
    
    try:
        client = LodgifyClient(api_key=api_key)
        connected = client.test_connection()
        return LodgifyTestResponse(
            connected=connected,
            error=None if connected else "Connessione fallita",
        )
    except Exception as e:
        logger.error(f"Errore test connessione Lodgify: {e}", exc_info=True)
        return LodgifyTestResponse(
            connected=False,
            error=str(e),
        )


@router.post(
    "/configure",
    response_model=LodgifyConfigureResponse,
    status_code=status.HTTP_200_OK,
)
def configure_lodgify_integration(
    request: LodgifyConfigureRequest,
    host_id: str,
    firestore_client: firestore.Client = Depends(get_firestore_client),
) -> LodgifyConfigureResponse:
    """
    Configura integrazione Lodgify per un host.
    
    - Testa API key
    - Cifra e salva API key
    - Sottoscrive webhook
    - Salva webhook IDs e secrets
    """
    api_key = request.api_key
    lodgify_enabled = request.enable
    
    # Testa connessione
    client = LodgifyClient(api_key=api_key)
    try:
        connected = client.test_connection()
        if not connected:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Connessione API Lodgify fallita",
            )
    except Exception as e:
        logger.error(f"Errore test connessione Lodgify: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Errore connessione API Lodgify: {str(e)}",
        )
    
    # Salva integrazione
    integrations_repo = LodgifyIntegrationsRepository(firestore_client)
    integrations_repo.save_integration(host_id, api_key, lodgify_enabled)
    
    # Genera URL webhook
    settings = get_settings()
    # TODO: usare URL backend configurato (es. da env o settings)
    webhook_base_url = settings.environment if hasattr(settings, 'environment') else "https://your-backend.com"
    webhook_url = f"{webhook_base_url}/integrations/lodgify/webhook"
    
    # Sottoscrivi webhook
    webhook_ids = {}
    webhook_secrets = {}
    
    events_to_subscribe = ["guest_message_received", "booking_change"]
    
    for event in events_to_subscribe:
        try:
            result = client.subscribe_webhook(webhook_url, event)
            webhook_id = result.get("id")
            webhook_secret = result.get("secret")
            
            if webhook_id:
                webhook_ids[event] = webhook_id
                if webhook_secret:
                    webhook_secrets[event] = webhook_secret
            
            logger.info(f"Webhook sottoscritto per evento {event}: {webhook_id}")
        except Exception as e:
            logger.error(f"Errore sottoscrizione webhook per evento {event}: {e}")
    
    # Salva webhook IDs e secrets
    if webhook_ids:
        integrations_repo.update_webhook_ids(host_id, webhook_ids, webhook_secrets)
    
    return LodgifyConfigureResponse(
        hostId=host_id,
        connected=True,
        lodgifyEnabled=lodgify_enabled,
        webhookIds=webhook_ids,
    )


@router.get(
    "/status",
    response_model=LodgifyStatusResponse,
    status_code=status.HTTP_200_OK,
)
def get_lodgify_status(
    hostId: str,
    firestore_client: firestore.Client = Depends(get_firestore_client),
) -> LodgifyStatusResponse:
    """
    Recupera stato integrazione Lodgify per un host.
    """
    integrations_repo = LodgifyIntegrationsRepository(firestore_client)
    integration = integrations_repo.get_integration(hostId)
    
    if not integration:
        return LodgifyStatusResponse(
            hostId=hostId,
            connected=False,
            lodgifyEnabled=False,
            webhookIds={},
            status="inactive",
        )
    
    return LodgifyStatusResponse(
        hostId=hostId,
        connected=bool(integration.get("apiKey")),
        lodgifyEnabled=integration.get("lodgifyEnabled", False),
        webhookIds=integration.get("webhookIds", {}),
        status=integration.get("status", "inactive"),
    )


@router.put(
    "/toggle",
    response_model=LodgifyStatusResponse,
    status_code=status.HTTP_200_OK,
)
def toggle_lodgify(
    request: LodgifyToggleRequest,
    hostId: str,
    firestore_client: firestore.Client = Depends(get_firestore_client),
) -> LodgifyStatusResponse:
    """
    Toggle abilitazione Lodgify per un host.
    
    Se enable=true → disabilita Gmail
    Se enable=false → abilita Gmail
    """
    integrations_repo = LodgifyIntegrationsRepository(firestore_client)
    integrations_repo.update_enabled(hostId, request.enabled)
    
    # TODO: Disabilitare Gmail Watch se lodgify_enabled=True
    
    integration = integrations_repo.get_integration(hostId)
    
    return LodgifyStatusResponse(
        hostId=hostId,
        connected=bool(integration.get("apiKey") if integration else False),
        lodgifyEnabled=request.enabled,
        webhookIds=integration.get("webhookIds", {}) if integration else {},
        status="active" if request.enabled else "inactive",
    )





