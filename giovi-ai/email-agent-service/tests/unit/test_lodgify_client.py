"""Test unitari per LodgifyClient."""

import pytest

from email_agent_service.services.integrations.lodgify_client import (
    LodgifyAPIError,
    LodgifyAuthenticationError,
    LodgifyClient,
    LodgifyForbiddenError,
    LodgifyRateLimitError,
)


def test_lodgify_client_init_mock_mode():
    """Test inizializzazione client in mock mode."""
    client = LodgifyClient(api_key=None, mock_mode=True)
    assert client.mock_mode is True
    assert client.api_key is None


def test_lodgify_client_init_production_mode():
    """Test inizializzazione client in production mode."""
    client = LodgifyClient(api_key="test-api-key", mock_mode=False)
    assert client.mock_mode is False
    assert client.api_key == "test-api-key"


def test_lodgify_client_test_connection_mock():
    """Test test_connection in mock mode."""
    client = LodgifyClient(api_key=None, mock_mode=True)
    result = client.test_connection()
    assert result is True


def test_lodgify_client_get_booking_details_mock():
    """Test get_booking_details in mock mode."""
    client = LodgifyClient(api_key=None, mock_mode=True)
    result = client.get_booking_details(12345)
    
    assert result["id"] == 12345
    assert result["type"] == "Booking"
    assert "property" in result
    assert "guest" in result


def test_lodgify_client_subscribe_webhook_mock():
    """Test subscribe_webhook in mock mode."""
    client = LodgifyClient(api_key=None, mock_mode=True)
    result = client.subscribe_webhook("https://example.com/webhook", "booking_change")
    
    assert "id" in result
    assert "secret" in result


def test_lodgify_client_add_message_mock():
    """Test add_message_to_booking in mock mode."""
    client = LodgifyClient(api_key=None, mock_mode=True)
    result = client.add_message_to_booking(
        booking_id=12345,
        message="Test message",
        subject="Test",
    )
    
    # In mock mode, ritorna dict vuoto ma senza errori
    assert isinstance(result, dict)


def test_lodgify_client_get_webhooks_mock():
    """Test get_webhooks in mock mode."""
    client = LodgifyClient(api_key=None, mock_mode=True)
    result = client.get_webhooks()
    
    assert isinstance(result, list)
    assert len(result) > 0
    assert "id" in result[0]
    assert "target_url" in result[0]





