"""Helper utilities per verificare stato integrazione Lodgify."""

from __future__ import annotations

from firebase_admin import firestore

from ...repositories.lodgify_integrations import LodgifyIntegrationsRepository


def is_lodgify_active_for_host(
    host_id: str,
    firestore_client: firestore.Client,
) -> bool:
    """
    Verifica se Lodgify è attivo e abilitato per un host.
    
    Se Lodgify è attivo, Gmail parsing/watch deve essere disabilitato.
    
    Args:
        host_id: ID dell'host
        firestore_client: Client Firestore
        
    Returns:
        True se lodgifyEnabled=True e status="active", False altrimenti
    """
    repo = LodgifyIntegrationsRepository(firestore_client)
    return repo.is_enabled_for_host(host_id)

