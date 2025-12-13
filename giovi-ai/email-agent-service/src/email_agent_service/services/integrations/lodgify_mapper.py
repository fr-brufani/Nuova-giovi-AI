"""Mapper per convertire webhook Lodgify a ParsedEmail."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Optional

from dateutil import parser as date_parser

from ...models import GuestMessageInfo, ParsedEmail, ParsedEmailMetadata, ReservationInfo

logger = logging.getLogger(__name__)


class LodgifyMapper:
    """Mapper per convertire payload webhook Lodgify a ParsedEmail."""

    @staticmethod
    def map_booking_webhook_to_parsed_email(
        payload: dict,
        host_id: str,
    ) -> ParsedEmail:
        """
        Mappa webhook booking_change a ParsedEmail.
        
        Args:
            payload: Payload webhook Lodgify con campo "booking"
            host_id: ID host proprietario
            
        Returns:
            ParsedEmail con kind="lodgify_confirmation"
        """
        booking = payload.get("booking", {})
        
        # Estrai dati booking
        booking_id = booking.get("id")
        reservation_id = str(booking_id) if booking_id else "unknown"
        
        # Estrai property
        property_data = booking.get("property") or {}
        property_name = booking.get("property_name") or property_data.get("name")
        property_id = booking.get("property_id") or property_data.get("id")
        property_external_id = str(property_id) if property_id else None
        
        # Estrai date
        date_arrival = booking.get("arrival") or booking.get("date_arrival")
        date_departure = booking.get("departure") or booking.get("date_departure")
        check_in = _parse_date(date_arrival)
        check_out = _parse_date(date_departure)
        
        # Estrai guest info
        guest_data = booking.get("guest") or {}
        guest_name_obj = guest_data.get("guest_name") or {}
        guest_name = guest_name_obj.get("name") or guest_data.get("name") or guest_name_obj.get("first_name")
        guest_email = guest_data.get("email")
        phone_numbers = guest_data.get("phone_numbers") or []
        guest_phone = phone_numbers[0] if phone_numbers else guest_data.get("phone")
        
        # Estrai breakdown ospiti
        total_breakdown = booking.get("total_guest_breakdown") or {}
        adults = total_breakdown.get("adults")
        children = total_breakdown.get("children")
        
        # Estrai importo
        total_amount = booking.get("total_amount")
        currency = booking.get("currency", {}).get("code") if isinstance(booking.get("currency"), dict) else None
        
        # Estrai source (canale: Airbnb, Booking.com, direct, ecc.)
        source_text = booking.get("source_text") or booking.get("source", "")
        source_channel = _normalize_source_channel(source_text)
        
        reservation = ReservationInfo(
            reservationId=reservation_id,
            source="lodgify",
            sourceChannel=source_channel,
            propertyName=property_name,
            propertyExternalId=property_external_id,
            checkIn=check_in,
            checkOut=check_out,
            guestName=guest_name,
            guestEmail=guest_email,
            guestPhone=guest_phone,
            adults=adults,
            children=children,
            totalAmount=total_amount,
            currency=currency,
        )
        
        # Metadata minimale (non abbiamo email)
        metadata = ParsedEmailMetadata(
            subject=f"Lodgify Booking {reservation_id}",
            sender="lodgify@lodgify.com",
            receivedAt=datetime.utcnow(),
        )
        
        return ParsedEmail(
            kind="lodgify_confirmation",
            reservation=reservation,
            metadata=metadata,
        )
    
    @staticmethod
    def map_message_webhook_to_parsed_email(
        payload: dict,
        booking_details: dict,
        host_id: str,
    ) -> ParsedEmail:
        """
        Mappa webhook guest_message_received a ParsedEmail.
        
        Args:
            payload: Payload webhook Lodgify con campi "inbox_uid", "thread_uid", ecc.
            booking_details: Dettagli booking completi (da API)
            host_id: ID host proprietario
            
        Returns:
            ParsedEmail con kind="lodgify_message"
        """
        # Estrai dati dal payload webhook
        inbox_uid = payload.get("inbox_uid")  # Es. "B12345"
        thread_uid = payload.get("thread_uid")
        
        # Estrai booking ID da inbox_uid (rimuovi prefisso "B")
        booking_id = None
        if inbox_uid:
            try:
                booking_id = int(inbox_uid.lstrip("B"))
            except (ValueError, AttributeError):
                logger.warning(f"Could not extract booking ID from inbox_uid: {inbox_uid}")
        
        reservation_id = str(booking_id) if booking_id else "unknown"
        
        # Estrai messaggio dal payload o booking_details
        message_text = payload.get("message") or ""
        subject = payload.get("subject")
        
        # Se non c'è nel payload, cerca nei messaggi del booking
        if not message_text and booking_details:
            messages = booking_details.get("messages") or []
            if messages:
                # Prendi l'ultimo messaggio di tipo "Renter" (guest)
                renter_messages = [m for m in messages if m.get("type") == "Renter"]
                if renter_messages:
                    last_message = renter_messages[-1]
                    message_text = last_message.get("message") or message_text
                    if not subject:
                        subject = last_message.get("subject")
        
        # Estrai guest info da booking_details
        guest_name = None
        guest_email = None
        
        if booking_details:
            guest_data = booking_details.get("guest") or {}
            guest_name_obj = guest_data.get("guest_name") or {}
            guest_name = guest_name_obj.get("name") or guest_data.get("name") or guest_name_obj.get("first_name")
            guest_email = guest_data.get("email")
        
        guest_message = GuestMessageInfo(
            reservationId=reservation_id,
            source="lodgify",
            message=message_text,
            threadId=thread_uid,
            guestName=guest_name,
            guestEmail=guest_email,
        )
        
        # Metadata minimale
        metadata = ParsedEmailMetadata(
            subject=subject or f"Lodgify Message {reservation_id}",
            sender="lodgify@lodgify.com",
            receivedAt=datetime.utcnow(),
        )
        
        return ParsedEmail(
            kind="lodgify_message",
            guestMessage=guest_message,
            metadata=metadata,
        )


def _parse_date(date_str: Optional[str]) -> Optional[datetime]:
    """Parsa data stringa Lodgify (yyyy-MM-dd) a datetime."""
    if not date_str:
        return None
    
    try:
        # Lodgify usa formato yyyy-MM-dd
        if isinstance(date_str, str):
            # Aggiungi orario se mancante
            if "T" not in date_str:
                date_str = f"{date_str}T00:00:00Z"
            return date_parser.parse(date_str)
    except (ValueError, TypeError) as e:
        logger.warning(f"Could not parse date '{date_str}': {e}")
    
    return None


def _normalize_source_channel(source_text: Optional[str]) -> Optional[str]:
    """
    Normalizza source_text Lodgify a source_channel standard.
    
    Lodgify può avere source_text come:
    - "Airbnb"
    - "Booking.com"
    - "Booking"
    - "Direct" o "Website"
    
    Returns:
        "airbnb", "booking", o None per direct/website
    """
    if not source_text:
        return None
    
    source_lower = source_text.lower()
    
    if "airbnb" in source_lower:
        return "airbnb"
    elif "booking" in source_lower:
        return "booking"
    
    # Direct bookings, website, ecc. → None (no source_channel)
    return None





