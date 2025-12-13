"""Client per Lodgify API con supporto mock mode."""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional
from unittest.mock import Mock

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from ...config.settings import get_settings

logger = logging.getLogger(__name__)


class LodgifyAPIError(Exception):
    """Errore generico API Lodgify."""
    pass


class LodgifyAuthenticationError(LodgifyAPIError):
    """Errore autenticazione (401)."""
    pass


class LodgifyForbiddenError(LodgifyAPIError):
    """Errore accesso negato (403)."""
    pass


class LodgifyRateLimitError(LodgifyAPIError):
    """Errore rate limit (429)."""
    pass


class LodgifyClient:
    """Client per Lodgify API con supporto mock mode."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        mock_mode: Optional[bool] = None,
    ) -> None:
        """
        Inizializza client Lodgify API.
        
        Args:
            api_key: API key Lodgify (opzionale se mock_mode=True)
            base_url: Base URL API (default: https://api.lodgify.com)
            mock_mode: Se True, usa mock responses invece di chiamate reali
        """
        self._settings = get_settings()
        self.api_key = api_key
        self.base_url = base_url or "https://api.lodgify.com"
        
        # Mock mode se non c'è API key o esplicitamente richiesto
        self.mock_mode = (
            mock_mode if mock_mode is not None else not bool(self.api_key)
        )
        
        if self.mock_mode:
            logger.info("[LodgifyClient] Initialized in MOCK MODE - using mock responses")
            self._init_mock_responses()
        else:
            logger.info(f"[LodgifyClient] Initialized in PRODUCTION MODE - API: {self.base_url}")
            self._init_session()
    
    def _init_session(self) -> None:
        """Inizializza session HTTP con retry logic."""
        self.session = requests.Session()
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "POST", "DELETE"],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("https://", adapter)
    
    def _init_mock_responses(self) -> None:
        """Inizializza mock responses per sviluppo senza credenziali."""
        self._mock_responses = {
            "booking_details": {
                "id": 12345,
                "type": "Booking",
                "status": "Booked",
                "source": "Airbnb",
                "source_text": "Airbnb",
                "property": {
                    "id": 100,
                    "name": "Mock Property",
                },
                "date_arrival": "2025-02-01T14:00:00Z",
                "date_departure": "2025-02-05T11:00:00Z",
                "guest": {
                    "name": "Mock Guest",
                    "email": "guest@example.com",
                    "phone": "+1234567890",
                },
                "messages": [
                    {
                        "subject": "Test",
                        "message": "Hello",
                        "type": "Renter",
                        "created_at": "2025-01-15T10:00:00Z",
                    }
                ],
            },
            "webhook_subscribe": {
                "id": "mock-webhook-id-123",
                "secret": "mock-webhook-secret-123",
            },
            "webhook_list": [
                {
                    "id": "mock-webhook-id-123",
                    "target_url": "https://example.com/webhook",
                    "event": "booking_change",
                }
            ],
        }
    
    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        json_data: Optional[Dict[str, Any]] = None,
    ) -> requests.Response:
        """
        Esegue richiesta HTTP con gestione errori e retry.
        
        Args:
            method: HTTP method (GET, POST, DELETE)
            endpoint: Endpoint path (es: "/v1/reservation/booking/123")
            params: Query parameters
            json_data: JSON body per POST
            
        Returns:
            Response object
            
        Raises:
            LodgifyAuthenticationError: 401
            LodgifyForbiddenError: 403
            LodgifyRateLimitError: 429
            LodgifyAPIError: Altri errori
        """
        if self.mock_mode:
            # Ritorna mock response
            mock_response = Mock(spec=requests.Response)
            mock_response.status_code = 200
            mock_response.json.return_value = self._get_mock_response(method, endpoint, json_data)
            mock_response.raise_for_status = lambda: None
            logger.debug(f"[MOCK] {method} {endpoint} -> mock response")
            return mock_response
        
        url = f"{self.base_url}{endpoint}"
        headers = {
            "accept": "application/json",
            "X-ApiKey": self.api_key,
        }
        
        if json_data:
            headers["content-type"] = "application/json"
        
        try:
            response = self.session.request(
                method=method,
                url=url,
                headers=headers,
                params=params,
                json=json_data,
                timeout=30,
            )
            
            # Gestione errori HTTP
            if response.status_code == 401:
                raise LodgifyAuthenticationError(f"Authentication failed: {response.text}")
            elif response.status_code == 403:
                raise LodgifyForbiddenError(f"Access denied: {response.text}")
            elif response.status_code == 429:
                retry_after = int(response.headers.get("Retry-After", 60))
                logger.warning(f"Rate limit exceeded, waiting {retry_after}s")
                raise LodgifyRateLimitError(f"Rate limit exceeded: {response.text}")
            elif response.status_code >= 500:
                logger.error(f"Server error {response.status_code}: {response.text}")
                response.raise_for_status()
            
            response.raise_for_status()
            return response
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed: {e}")
            raise LodgifyAPIError(f"Request failed: {e}") from e
    
    def _get_mock_response(
        self,
        method: str,
        endpoint: str,
        json_data: Optional[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Ritorna mock response per endpoint."""
        if method == "GET" and "/v1/reservation/booking/" in endpoint:
            return self._mock_responses["booking_details"]
        elif method == "POST" and endpoint == "/webhooks/v1/subscribe":
            return self._mock_responses["webhook_subscribe"]
        elif method == "GET" and endpoint == "/webhooks/v1/list":
            return self._mock_responses["webhook_list"]
        # Default empty response
        return {}
    
    def test_connection(self) -> bool:
        """
        Testa connessione API Lodgify.
        
        Returns:
            True se connessione OK
            
        Raises:
            LodgifyAPIError: Se connessione fallisce
        """
        try:
            # Prova a recuperare lista webhook (endpoint semplice che non richiede parametri)
            response = self._request("GET", "/webhooks/v1/list")
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            raise LodgifyAPIError(f"Connection test failed: {e}") from e
    
    def get_booking_details(self, booking_id: int) -> Dict[str, Any]:
        """
        Recupera dettagli booking.
        
        Args:
            booking_id: ID booking Lodgify
            
        Returns:
            Dict con dettagli booking (include messages[])
        """
        response = self._request("GET", f"/v1/reservation/booking/{booking_id}")
        return response.json()
    
    def add_message_to_booking(
        self,
        booking_id: int,
        message: str,
        subject: Optional[str] = None,
        send_notification: bool = True,
    ) -> Dict[str, Any]:
        """
        Aggiunge messaggio a booking.
        
        Args:
            booking_id: ID booking Lodgify
            message: Contenuto messaggio
            subject: Subject messaggio (opzionale)
            send_notification: Se True, invia notifica al guest (default: True)
            
        Returns:
            Response JSON
        """
        json_data = [
            {
                "message": message,
                "subject": subject,
                "type": "Owner",  # Tipo Owner per risposte da host
                "send_notification": send_notification,
            }
        ]
        response = self._request("POST", f"/v1/reservation/booking/{booking_id}/messages", json_data=json_data)
        return response.json()
    
    def subscribe_webhook(
        self,
        target_url: str,
        event: str,
    ) -> Dict[str, Any]:
        """
        Sottoscrive webhook per un evento.
        
        Args:
            target_url: URL callback (deve essere unico)
            event: Tipo evento (es. "guest_message_received", "booking_change")
            
        Returns:
            Dict con webhook id e secret
        """
        json_data = {
            "target_url": target_url,
            "event": event,
        }
        response = self._request("POST", "/webhooks/v1/subscribe", json_data=json_data)
        return response.json()
    
    def unsubscribe_webhook(self, webhook_id: str) -> None:
        """
        Rimuove sottoscrizione webhook.
        
        Args:
            webhook_id: ID webhook da rimuovere
        """
        self._request("DELETE", f"/webhooks/v1/unsubscribe/{webhook_id}")
    
    def get_webhooks(self) -> list[Dict[str, Any]]:
        """
        Recupera lista webhook configurati.
        
        Returns:
            Lista di webhook configurati
        """
        response = self._request("GET", "/webhooks/v1/list")
        data = response.json()
        # La response potrebbe essere una lista o un dict con lista
        if isinstance(data, list):
            return data
        elif isinstance(data, dict) and "data" in data:
            return data["data"]
        return []





