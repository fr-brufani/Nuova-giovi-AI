"""Test unitari per LodgifyIntegrationsRepository."""

import pytest
from unittest.mock import Mock, MagicMock

from email_agent_service.repositories.lodgify_integrations import LodgifyIntegrationsRepository


@pytest.fixture
def mock_firestore_client():
    """Mock Firestore client."""
    client = Mock()
    collection = Mock()
    client.collection.return_value = collection
    return client


@pytest.fixture
def repository(mock_firestore_client):
    """Repository con mock client."""
    return LodgifyIntegrationsRepository(mock_firestore_client)


def test_save_integration(repository, mock_firestore_client):
    """Test salvataggio integrazione."""
    doc_ref = Mock()
    mock_firestore_client.collection.return_value.document.return_value = doc_ref
    
    repository.save_integration("host-123", "api-key-test", lodgify_enabled=True)
    
    # Verifica che document().set() sia stato chiamato
    doc_ref.set.assert_called_once()
    call_args = doc_ref.set.call_args[0][0]
    
    assert call_args["hostId"] == "host-123"
    assert call_args["lodgifyEnabled"] is True
    assert call_args["status"] == "active"
    assert "encryptedApiKey" in call_args


def test_get_integration_exists(repository, mock_firestore_client):
    """Test recupero integrazione esistente."""
    doc = Mock()
    doc.exists = True
    doc.to_dict.return_value = {
        "hostId": "host-123",
        "encryptedApiKey": "encrypted-key",
        "lodgifyEnabled": True,
        "status": "active",
    }
    
    mock_firestore_client.collection.return_value.document.return_value.get.return_value = doc
    
    result = repository.get_integration("host-123")
    
    assert result is not None
    assert result["hostId"] == "host-123"
    # API key viene decifrata (mock non decifra, ma il campo è presente)
    assert "apiKey" in result


def test_get_integration_not_exists(repository, mock_firestore_client):
    """Test recupero integrazione non esistente."""
    doc = Mock()
    doc.exists = False
    
    mock_firestore_client.collection.return_value.document.return_value.get.return_value = doc
    
    result = repository.get_integration("host-123")
    
    assert result is None


def test_is_enabled_for_host_true(repository, mock_firestore_client):
    """Test is_enabled_for_host quando è attivo."""
    doc = Mock()
    doc.exists = True
    doc.to_dict.return_value = {
        "lodgifyEnabled": True,
        "status": "active",
    }
    
    mock_firestore_client.collection.return_value.document.return_value.get.return_value = doc
    
    result = repository.is_enabled_for_host("host-123")
    
    assert result is True


def test_is_enabled_for_host_false(repository, mock_firestore_client):
    """Test is_enabled_for_host quando non è attivo."""
    doc = Mock()
    doc.exists = True
    doc.to_dict.return_value = {
        "lodgifyEnabled": False,
        "status": "inactive",
    }
    
    mock_firestore_client.collection.return_value.document.return_value.get.return_value = doc
    
    result = repository.is_enabled_for_host("host-123")
    
    assert result is False


def test_update_enabled(repository, mock_firestore_client):
    """Test aggiornamento flag enabled."""
    doc_ref = Mock()
    mock_firestore_client.collection.return_value.document.return_value = doc_ref
    
    repository.update_enabled("host-123", True)
    
    doc_ref.update.assert_called_once()
    call_args = doc_ref.update.call_args[0][0]
    
    assert call_args["lodgifyEnabled"] is True
    assert call_args["status"] == "active"


def test_update_webhook_ids(repository, mock_firestore_client):
    """Test aggiornamento webhook IDs."""
    doc_ref = Mock()
    mock_firestore_client.collection.return_value.document.return_value = doc_ref
    
    webhook_ids = {
        "booking_change": "webhook-id-123",
        "guest_message_received": "webhook-id-456",
    }
    
    repository.update_webhook_ids("host-123", webhook_ids)
    
    doc_ref.update.assert_called_once()
    call_args = doc_ref.update.call_args[0][0]
    
    assert call_args["webhookIds"] == webhook_ids





