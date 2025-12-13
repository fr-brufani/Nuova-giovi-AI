"""Test unitari per endpoint API Lodgify."""

import pytest
from datetime import datetime, timezone
from unittest.mock import Mock, MagicMock, patch
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from email_agent_service.app import create_app
from email_agent_service.config.settings import get_settings
from email_agent_service.repositories.lodgify_integrations import LodgifyIntegrationsRepository


@pytest.fixture()
def client(monkeypatch):
    """Test client con mock Firestore."""
    monkeypatch.setenv("TOKEN_ENCRYPTION_KEY", Fernet.generate_key().decode())
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_ID", "client-id")
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_SECRET", "client-secret")
    monkeypatch.setenv("GOOGLE_OAUTH_REDIRECT_URI", "https://example.com/callback")
    get_settings.cache_clear()
    
    # Mock Firestore client - deve essere prima di create_app
    mock_firestore = Mock()
    monkeypatch.setattr("email_agent_service.app.get_firestore_client", lambda: mock_firestore)
    monkeypatch.setattr("email_agent_service.api.routes.lodgify.get_firestore_client", lambda: mock_firestore)
    
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client
    
    get_settings.cache_clear()


@pytest.fixture
def mock_lodgify_client(monkeypatch):
    """Mock LodgifyClient."""
    mock_client = Mock()
    mock_client.test_connection.return_value = True
    mock_client.subscribe_webhook.return_value = {
        "id": "webhook-id-123",
        "secret": "webhook-secret-123",
    }
    mock_client.get_webhooks.return_value = []
    
    with patch("email_agent_service.api.routes.lodgify.LodgifyClient", return_value=mock_client):
        yield mock_client


def test_test_lodgify_connection_success(client, mock_lodgify_client):
    """Test endpoint test connessione con successo."""
    response = client.post(
        "/integrations/lodgify/test",
        json={"apiKey": "test-api-key"},
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["connected"] is True
    assert data["error"] is None


def test_test_lodgify_connection_no_api_key(client):
    """Test endpoint test senza API key."""
    response = client.post(
        "/integrations/lodgify/test",
        json={},
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["connected"] is False
    assert data["error"] is not None


def test_configure_lodgify_integration_success(client, mock_lodgify_client, monkeypatch):
    """Test configurazione integrazione Lodgify."""
    # Mock repository
    mock_repo = Mock()
    mock_repo.get_integration.return_value = None
    mock_repo.save_integration.return_value = None
    mock_repo.update_webhook_ids.return_value = None
    
    monkeypatch.setattr(
        "email_agent_service.api.routes.lodgify.LodgifyIntegrationsRepository",
        lambda _: mock_repo,
    )
    
    # Mock settings per webhook URL
    mock_settings = Mock()
    mock_settings.environment = "local"
    monkeypatch.setattr("email_agent_service.api.routes.lodgify.get_settings", lambda: mock_settings)
    
    response = client.post(
        "/integrations/lodgify/configure?hostId=host-123",
        json={
            "apiKey": "test-api-key",
            "enable": True,
        },
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["hostId"] == "host-123"
    assert data["connected"] is True
    assert data["lodgifyEnabled"] is True
    assert "webhookIds" in data


def test_get_lodgify_status_exists(client, monkeypatch):
    """Test recupero stato integrazione esistente."""
    mock_repo = Mock()
    mock_repo.get_integration.return_value = {
        "hostId": "host-123",
        "apiKey": "test-key",
        "lodgifyEnabled": True,
        "webhookIds": {"booking_change": "webhook-123"},
        "status": "active",
    }
    
    monkeypatch.setattr(
        "email_agent_service.api.routes.lodgify.LodgifyIntegrationsRepository",
        lambda _: mock_repo,
    )
    
    response = client.get("/integrations/lodgify/status?hostId=host-123")
    
    assert response.status_code == 200
    data = response.json()
    assert data["hostId"] == "host-123"
    assert data["connected"] is True
    assert data["lodgifyEnabled"] is True
    assert data["status"] == "active"


def test_get_lodgify_status_not_exists(client, monkeypatch):
    """Test recupero stato integrazione non esistente."""
    mock_repo = Mock()
    mock_repo.get_integration.return_value = None
    
    monkeypatch.setattr(
        "email_agent_service.api.routes.lodgify.LodgifyIntegrationsRepository",
        lambda _: mock_repo,
    )
    
    response = client.get("/integrations/lodgify/status?hostId=host-123")
    
    assert response.status_code == 200
    data = response.json()
    assert data["hostId"] == "host-123"
    assert data["connected"] is False
    assert data["lodgifyEnabled"] is False
    assert data["status"] == "inactive"


def test_toggle_lodgify_enable(client, monkeypatch):
    """Test toggle abilitazione Lodgify."""
    mock_repo = Mock()
    mock_repo.update_enabled.return_value = None
    mock_repo.get_integration.return_value = {
        "hostId": "host-123",
        "apiKey": "test-key",
        "webhookIds": {"booking_change": "webhook-123"},
    }
    
    monkeypatch.setattr(
        "email_agent_service.api.routes.lodgify.LodgifyIntegrationsRepository",
        lambda _: mock_repo,
    )
    
    response = client.put(
        "/integrations/lodgify/toggle?hostId=host-123",
        json={"enabled": True},
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["lodgifyEnabled"] is True
    assert data["status"] == "active"
    
    # Verifica che update_enabled sia stato chiamato
    mock_repo.update_enabled.assert_called_once_with("host-123", True)


def test_webhook_booking_change(client, monkeypatch):
    """Test webhook booking_change."""
    # Mock repository
    mock_repo = Mock()
    mock_repo.is_enabled_for_host.return_value = True
    mock_repo.get_webhook_secret.return_value = "test-secret"
    mock_repo.get_integration.return_value = {
        "apiKey": "test-key",
    }
    
    monkeypatch.setattr(
        "email_agent_service.api.routes.lodgify.LodgifyIntegrationsRepository",
        lambda _: mock_repo,
    )
    
    # Mock PropertiesRepository per estrarre host_id
    mock_props_repo = Mock()
    mock_props_repo.get_by_id.return_value = {"hostId": "host-123"}
    
    monkeypatch.setattr(
        "email_agent_service.api.routes.lodgify.PropertiesRepository",
        lambda _: mock_props_repo,
    )
    
    # Mock persistence service
    mock_persistence = Mock()
    mock_persistence.save_parsed_email.return_value = {"saved": True}
    
    monkeypatch.setattr(
        "email_agent_service.api.routes.lodgify.PersistenceService",
        lambda _: mock_persistence,
    )
    
    # Mock signature verification (sempre True per test)
    monkeypatch.setattr(
        "email_agent_service.api.routes.lodgify.verify_webhook_signature",
        lambda *args: True,
    )
    
    payload = {
        "event": "booking_change",
        "booking": {
            "id": 12345,
            "property_id": 100,
            "property": {"id": 100, "name": "Test Property"},
            "arrival": "2025-02-01",
            "departure": "2025-02-05",
            "guest": {
                "name": "Test Guest",
                "email": "guest@example.com",
            },
        },
    }
    
    response = client.post(
        "/integrations/lodgify/webhook",
        json=payload,
        headers={"ms-signature": "sha256=test-signature"},
    )
    
    # Il webhook ritorna sempre 200 (anche se host_id non trovato)
    assert response.status_code == 200

