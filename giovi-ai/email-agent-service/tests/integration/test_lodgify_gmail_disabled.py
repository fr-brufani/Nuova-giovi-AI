"""Test integrazione: disabilitazione Gmail quando Lodgify attivo."""

import pytest
from unittest.mock import Mock, patch
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from email_agent_service.app import create_app
from email_agent_service.config.settings import get_settings


@pytest.fixture()
def client(monkeypatch):
    """Test client con mock Firestore."""
    monkeypatch.setenv("TOKEN_ENCRYPTION_KEY", Fernet.generate_key().decode())
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_ID", "client-id")
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_SECRET", "client-secret")
    monkeypatch.setenv("GOOGLE_OAUTH_REDIRECT_URI", "https://example.com/callback")
    get_settings.cache_clear()
    
    # Mock Firestore - prima di create_app
    mock_firestore = Mock()
    monkeypatch.setattr("email_agent_service.app.get_firestore_client", lambda: mock_firestore)
    
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client
    
    get_settings.cache_clear()


def test_backfill_blocked_when_lodgify_active(monkeypatch):
    """Test che backfill Gmail è bloccato quando Lodgify è attivo."""
    # Mock helper - mocka il modulo prima dell'import
    monkeypatch.setattr(
        "email_agent_service.services.integrations.lodgify_helper.is_lodgify_active_for_host",
        lambda host_id, firestore: True,
    )
    
    # Mock altri servizi necessari
    mock_integration_repo = Mock()
    mock_integration_repo.get_by_email.return_value = Mock(host_id="host-123")
    
    # Creiamo un service di backfill
    from email_agent_service.services.backfill_service import GmailBackfillService
    from email_agent_service.services.gmail_service import GmailService
    from email_agent_service.services.persistence_service import PersistenceService
    from email_agent_service.parsers import EmailParsingEngine
    
    service = GmailBackfillService(
        gmail_service=Mock(spec=GmailService),
        integration_repository=mock_integration_repo,
        processed_repository=Mock(),
        parsing_engine=Mock(spec=EmailParsingEngine),
        persistence_service=Mock(spec=PersistenceService),
    )
    
    # Mock firestore client
    mock_firestore = Mock()
    
    # Test che solleva HTTPException
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as exc_info:
        service.run_backfill("host-123", "test@example.com", firestore_client=mock_firestore)
    
    assert exc_info.value.status_code == 400
    assert "Lodgify è attivo" in str(exc_info.value.detail)


def test_gmail_watch_setup_blocked_when_lodgify_active(client, monkeypatch):
    """Test che setup Gmail Watch è bloccato quando Lodgify è attivo."""
    # Mock repository
    mock_integration_repo = Mock()
    mock_integration = Mock()
    mock_integration.host_id = "host-123"
    mock_integration_repo.get_by_email.return_value = mock_integration
    
    # Mock Lodgify attivo - mocka la funzione importata nel modulo
    monkeypatch.setattr(
        "email_agent_service.api.routes.integrations.is_lodgify_active_for_host",
        lambda host_id, firestore: True,
    )
    
    # Mock repository
    from email_agent_service.repositories.host_email_integrations import HostEmailIntegrationRepository
    monkeypatch.setattr(
        "email_agent_service.api.routes.integrations.HostEmailIntegrationRepository",
        lambda _: mock_integration_repo,
    )
    
    monkeypatch.setenv("GMAIL_PUBSUB_TOPIC", "projects/test/topics/test")
    get_settings.cache_clear()
    
    response = client.post(
        "/integrations/gmail/test@example.com/watch",
        json={"topicName": "test-topic"},
    )
    
    assert response.status_code == 400
    assert "Lodgify è attivo" in response.json()["detail"]
    
    get_settings.cache_clear()

