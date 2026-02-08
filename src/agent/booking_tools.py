"""
Hospital Booking Tools for AI Agent

These tools allow the AI agent to check availability and book 
appointments in the hospital's connected Google Calendar.
"""

import logging
from datetime import datetime, timedelta
from typing import Optional
from livekit.agents import function_tool

from ..integrations.google_calendar import get_calendar_for_client

logger = logging.getLogger(__name__)

# Current client context (set when call comes in)
_current_client_id: Optional[str] = None


def set_current_client(client_id: str):
    """Set the current client ID for tools to use."""
    global _current_client_id
    _current_client_id = client_id


def get_current_client() -> Optional[str]:
    """Get the current client ID."""
    return _current_client_id


@function_tool(
    description="""Check available appointment slots for a specific date. 
    Use this when a patient wants to book an appointment and needs to know available times.
    The date should be in YYYY-MM-DD format (e.g., 2024-02-15).
    Returns a list of available time slots."""
)
async def check_availability(date: str) -> str:
    """Check available appointment slots for a given date."""
    
    logger.info(f"check_availability called with date={date}, client_id={_current_client_id}")
    
    if not _current_client_id:
        logger.warning("No client_id set!")
        return "Sorry, I'm unable to check availability right now. Please try again later."
    
    # Validate date format
    try:
        target_date = datetime.strptime(date, "%Y-%m-%d")
        if target_date.date() < datetime.now().date():
            return "I cannot check availability for past dates. Please provide a future date."
    except ValueError:
        return f"I couldn't understand the date '{date}'. Please provide a date in YYYY-MM-DD format, like 2024-02-15."
    
    # Get calendar integration for this client
    calendar = get_calendar_for_client(_current_client_id)
    
    logger.info(f"Calendar connected: {calendar.is_connected()}")
    
    if not calendar.is_connected():
        logger.warning(f"Calendar not connected for client {_current_client_id}")
        return "I'm sorry, but our appointment system is not currently available. Please call back later or speak to our staff."
    
    # Get available slots
    slots = calendar.get_available_slots(date)
    
    logger.info(f"Found {len(slots)} slots for date {date}")
    
    if not slots:
        return f"I'm sorry, there are no available appointment slots on {date}. Would you like to check another date?"
    
    # Format response
    slot_list = ", ".join([f"{slot['start']}" for slot in slots[:6]])  # Show first 6 slots
    
    if len(slots) > 6:
        return f"On {date}, we have appointments available at: {slot_list}, and {len(slots) - 6} more slots. Which time works best for you?"
    else:
        return f"On {date}, we have appointments available at: {slot_list}. Which time works best for you?"


@function_tool(
    description="""Book an appointment for a patient. Use this after confirming the date, time, and patient details.
    Required information:
    - date: Date in YYYY-MM-DD format
    - time: Time in HH:MM format (24-hour, e.g., 14:30 for 2:30 PM)
    - patient_name: Full name of the patient
    - patient_phone: Patient's phone number (optional but recommended)
    - reason: Reason for the appointment (optional)"""
)
async def book_appointment(
    date: str,
    time: str,
    patient_name: str,
    patient_phone: str = "",
    reason: str = "General consultation"
) -> str:
    """Book an appointment in the hospital's calendar."""
    
    if not _current_client_id:
        return "Sorry, I'm unable to book appointments right now. Please try again later."
    
    # Validate inputs
    try:
        datetime.strptime(f"{date} {time}", "%Y-%m-%d %H:%M")
    except ValueError:
        return f"I couldn't understand the date or time. Please use format: date as 2024-02-15, time as 14:30."
    
    if not patient_name or len(patient_name) < 2:
        return "I need the patient's full name to book the appointment. Could you please provide that?"
    
    # Get calendar integration
    calendar = get_calendar_for_client(_current_client_id)
    
    if not calendar.is_connected():
        return "I'm sorry, but our booking system is not currently available. Please call back later."
    
    # Book the appointment
    result = calendar.book_appointment(
        date=date,
        time=time,
        patient_name=patient_name,
        patient_phone=patient_phone,
        reason=reason
    )
    
    if result:
        # Format time for display
        try:
            time_obj = datetime.strptime(time, "%H:%M")
            display_time = time_obj.strftime("%I:%M %p")
        except:
            display_time = time
        
        # Format date for display
        try:
            date_obj = datetime.strptime(date, "%Y-%m-%d")
            display_date = date_obj.strftime("%B %d, %Y")
        except:
            display_date = date
        
        return f"""Your appointment has been confirmed!

📅 Date: {display_date}
⏰ Time: {display_time}
👤 Patient: {patient_name}
📋 Reason: {reason}

Please arrive 10 minutes early. We'll send a reminder before your appointment. Is there anything else I can help you with?"""
    else:
        return "I'm sorry, I couldn't book that appointment. The time slot may no longer be available. Would you like to check for other available times?"


@function_tool(
    description="""Get today's date in YYYY-MM-DD format. Use this when the patient asks about 'today' or 'tomorrow'."""
)
async def get_current_date() -> str:
    """Get the current date."""
    today = datetime.now()
    tomorrow = today + timedelta(days=1)
    next_week = today + timedelta(days=7)
    
    return f"""Today is {today.strftime('%Y-%m-%d')} ({today.strftime('%A, %B %d')}).
Tomorrow is {tomorrow.strftime('%Y-%m-%d')} ({tomorrow.strftime('%A, %B %d')}).
Next week starts {next_week.strftime('%Y-%m-%d')} ({next_week.strftime('%A, %B %d')})."""


@function_tool(
    description="""Cancel an existing appointment. Use this when a patient wants to cancel their appointment.
    Requires the appointment event ID (from the original booking confirmation)."""
)
async def cancel_appointment(event_id: str) -> str:
    """Cancel an appointment."""
    
    if not _current_client_id:
        return "Sorry, I'm unable to cancel appointments right now. Please try again later."
    
    calendar = get_calendar_for_client(_current_client_id)
    
    if not calendar.is_connected():
        return "I'm sorry, but our system is not currently available. Please call back later."
    
    success = calendar.cancel_appointment(event_id)
    
    if success:
        return "Your appointment has been cancelled successfully. Would you like to reschedule for another time?"
    else:
        return "I couldn't find or cancel that appointment. Could you please confirm the appointment details?"


# List of all booking tools
BOOKING_TOOLS = [
    check_availability,
    book_appointment,
    get_current_date,
    cancel_appointment
]
