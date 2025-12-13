"""Test unitari per LodgifyMapper."""

import pytest
from datetime import datetime

from email_agent_service.services.integrations.lodgify_mapper import LodgifyMapper
from email_agent_service.models.parsing import ParsedEmail


def test_map_booking_webhook_to_parsed_email():
    """Test mapping webhook booking_change a ParsedEmail."""
    payload = {
        "event": "booking_change",
        "booking": {
            "id": 12345,
            "type": "Booking",
            "status": "Booked",
            "source": "Airbnb",
            "source_text": "Airbnb",
            "property": {
                "id": 100,
                "name": "Test Property",
            },
            "property_id": 100,
            "property_name": "Test Property",
            "arrival": "2025-02-01T14:00:00Z",
            "departure": "2025-02-05T11:00:00Z",
            "guest": {
                "name": "Test Guest",
                "email": "guest@example.com",
                "phone_numbers": ["+1234567890"],
            },
            "total_guest_breakdown": {
                "adults": 2,
                "children": 1,
            },
            "total_amount": 500.0,
            "currency": {
                "code": "EUR",
            },
        },
    }
    
    parsed_email = LodgifyMapper.map_booking_webhook_to_parsed_email(payload, "host-123")
    
    assert parsed_email.kind == "lodgify_confirmation"
    assert parsed_email.reservation is not None
    assert parsed_email.reservation.reservation_id == "12345"
    assert parsed_email.reservation.source == "lodgify"
    assert parsed_email.reservation.source_channel == "airbnb"
    assert parsed_email.reservation.property_name == "Test Property"
    assert parsed_email.reservation.guest_name == "Test Guest"
    assert parsed_email.reservation.guest_email == "guest@example.com"
    assert parsed_email.reservation.adults == 2
    assert parsed_email.reservation.children == 1
    assert parsed_email.reservation.total_amount == 500.0
    assert parsed_email.reservation.currency == "EUR"


def test_map_message_webhook_to_parsed_email():
    """Test mapping webhook guest_message_received a ParsedEmail."""
    payload = {
        "event": "guest_message_received",
        "inbox_uid": "B12345",
        "thread_uid": "thread-123",
        "message": "Hello, this is a test message",
        "subject": "Test Subject",
    }
    
    booking_details = {
        "id": 12345,
        "guest": {
            "name": "Test Guest",
            "email": "guest@example.com",
        },
        "messages": [
            {
                "message": "Hello, this is a test message",
                "subject": "Test Subject",
                "type": "Renter",
                "created_at": "2025-01-15T10:00:00Z",
            },
        ],
    }
    
    parsed_email = LodgifyMapper.map_message_webhook_to_parsed_email(
        payload,
        booking_details,
        "host-123",
    )
    
    assert parsed_email.kind == "lodgify_message"
    assert parsed_email.guest_message is not None
    assert parsed_email.guest_message.reservation_id == "12345"
    assert parsed_email.guest_message.source == "lodgify"
    assert parsed_email.guest_message.message == "Hello, this is a test message"
    assert parsed_email.guest_message.thread_id == "thread-123"
    assert parsed_email.guest_message.guest_name == "Test Guest"
    assert parsed_email.guest_message.guest_email == "guest@example.com"


def test_map_booking_webhook_booking_source():
    """Test mapping con source Booking.com."""
    payload = {
        "event": "booking_change",
        "booking": {
            "id": 12345,
            "source": "Booking.com",
            "source_text": "Booking.com",
            "property": {
                "id": 100,
                "name": "Test Property",
            },
            "arrival": "2025-02-01",
            "departure": "2025-02-05",
            "guest": {
                "name": "Test Guest",
                "email": "guest@example.com",
            },
        },
    }
    
    parsed_email = LodgifyMapper.map_booking_webhook_to_parsed_email(payload, "host-123")
    
    assert parsed_email.reservation.source_channel == "booking"


def test_map_booking_webhook_direct_source():
    """Test mapping con source direct (nessun source_channel)."""
    payload = {
        "event": "booking_change",
        "booking": {
            "id": 12345,
            "source": "Website",
            "source_text": "Website",
            "property": {
                "id": 100,
                "name": "Test Property",
            },
            "arrival": "2025-02-01",
            "departure": "2025-02-05",
            "guest": {
                "name": "Test Guest",
                "email": "guest@example.com",
            },
        },
    }
    
    parsed_email = LodgifyMapper.map_booking_webhook_to_parsed_email(payload, "host-123")
    
    # Direct bookings non hanno source_channel
    assert parsed_email.reservation.source_channel is None





