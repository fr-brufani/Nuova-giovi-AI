"""Repository per gestire integrazioni Lodgify (API keys e configurazione)."""

from __future__ import annotations

from typing import Optional

from firebase_admin import firestore

from ..utils.crypto import decrypt_text, encrypt_text


class LodgifyIntegrationsRepository:
    """Repository per gestire integrazioni Lodgify salvate in collection dedicata."""
    
    COLLECTION = "lodgifyIntegrations"
    
    def __init__(self, client: firestore.Client):
        self._collection = client.collection(self.COLLECTION)
    
    def save_integration(
        self,
        host_id: str,
        api_key: str,
        lodgify_enabled: bool = True,
    ) -> None:
        """
        Salva integrazione Lodgify per un host.
        
        Args:
            host_id: ID host
            api_key: API key Lodgify (viene cifrata)
            lodgify_enabled: Flag per abilitare/disabilitare Lodgify
        """
        encrypted_api_key = encrypt_text(api_key)
        
        doc_ref = self._collection.document(host_id)
        doc_ref.set(
            {
                "hostId": host_id,
                "encryptedApiKey": encrypted_api_key,
                "status": "active" if lodgify_enabled else "inactive",
                "lodgifyEnabled": lodgify_enabled,
                "webhookIds": {},
                "webhookSecrets": {},
                "createdAt": firestore.SERVER_TIMESTAMP,
                "updatedAt": firestore.SERVER_TIMESTAMP,
            },
            merge=True,
        )
    
    def get_integration(self, host_id: str) -> Optional[dict]:
        """
        Recupera integrazione Lodgify per un host.
        
        Args:
            host_id: ID host
            
        Returns:
            Dict con dati integrazione (decifra API key automaticamente) o None
        """
        doc = self._collection.document(host_id).get()
        if not doc.exists:
            return None
        
        data = doc.to_dict() or {}
        
        # Decifra API key se presente
        encrypted_api_key = data.get("encryptedApiKey")
        if encrypted_api_key:
            try:
                data["apiKey"] = decrypt_text(encrypted_api_key)
            except Exception:
                # Se decifratura fallisce, mantieni None
                data["apiKey"] = None
        else:
            data["apiKey"] = None
        
        return data
    
    def get_api_key(self, host_id: str) -> Optional[str]:
        """
        Recupera API key Lodgify decifrata per un host.
        
        Args:
            host_id: ID host
            
        Returns:
            API key decifrata o None
        """
        integration = self.get_integration(host_id)
        if not integration:
            return None
        return integration.get("apiKey")
    
    def is_enabled_for_host(self, host_id: str) -> bool:
        """
        Verifica se Lodgify è attivo e abilitato per un host.
        
        Args:
            host_id: ID host
            
        Returns:
            True se lodgifyEnabled=True e status="active"
        """
        doc = self._collection.document(host_id).get()
        if not doc.exists:
            return False
        
        data = doc.to_dict() or {}
        return (
            data.get("lodgifyEnabled", False) is True and
            data.get("status") == "active"
        )
    
    def update_webhook_ids(
        self,
        host_id: str,
        webhook_ids: dict[str, str],
        webhook_secrets: Optional[dict[str, str]] = None,
    ) -> None:
        """
        Aggiorna webhook IDs e secrets per un host.
        
        Args:
            host_id: ID host
            webhook_ids: Dict con {event_type: webhook_id}
            webhook_secrets: Dict opzionale con {event_type: secret}
        """
        doc_ref = self._collection.document(host_id)
        update_data: dict = {
            "webhookIds": webhook_ids,
            "updatedAt": firestore.SERVER_TIMESTAMP,
        }
        
        if webhook_secrets:
            # Cifra i secrets prima di salvarli
            encrypted_secrets = {
                event: encrypt_text(secret)
                for event, secret in webhook_secrets.items()
            }
            update_data["webhookSecrets"] = encrypted_secrets
        
        doc_ref.update(update_data)
    
    def get_webhook_secret(self, host_id: str, event_type: str) -> Optional[str]:
        """
        Recupera webhook secret decifrato per un evento specifico.
        
        Args:
            host_id: ID host
            event_type: Tipo evento (es. "guest_message_received")
            
        Returns:
            Secret decifrato o None
        """
        doc = self._collection.document(host_id).get()
        if not doc.exists:
            return None
        
        data = doc.to_dict() or {}
        webhook_secrets = data.get("webhookSecrets", {})
        encrypted_secret = webhook_secrets.get(event_type)
        
        if not encrypted_secret:
            return None
        
        try:
            return decrypt_text(encrypted_secret)
        except Exception:
            return None
    
    def update_enabled(self, host_id: str, enabled: bool) -> None:
        """
        Aggiorna flag lodgifyEnabled per un host.
        
        Args:
            host_id: ID host
            enabled: True per abilitare, False per disabilitare
        """
        doc_ref = self._collection.document(host_id)
        doc_ref.update(
            {
                "lodgifyEnabled": enabled,
                "status": "active" if enabled else "inactive",
                "updatedAt": firestore.SERVER_TIMESTAMP,
            }
        )
    
    def remove_integration(self, host_id: str) -> None:
        """
        Rimuove integrazione Lodgify per un host.
        
        Args:
            host_id: ID host
        """
        doc_ref = self._collection.document(host_id)
        doc_ref.delete()
    
    def get_all_hosts_with_integration(self) -> list[tuple[str, str]]:
        """
        Recupera tutti gli host con integrazione Lodgify configurata.
        
        Returns:
            Lista di tuple (host_id, api_key decifrata)
        """
        docs = list(self._collection.get())
        
        hosts = []
        for doc in docs:
            api_key = self.get_api_key(doc.id)
            if api_key:
                hosts.append((doc.id, api_key))
        
        return hosts

