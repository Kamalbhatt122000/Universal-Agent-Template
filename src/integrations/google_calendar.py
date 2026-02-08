"""
Google Calendar Integration for Hospital Booking

This module provides OAuth authentication and calendar operations
for booking appointments in hospital calendars.
"""

import os
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List, Dict, Any

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

logger = logging.getLogger(__name__)

# OAuth 2.0 scopes for Calendar access
SCOPES = ['https://www.googleapis.com/auth/calendar']

# Path to store credentials
CREDENTIALS_DIR = Path("./config/credentials")
CREDENTIALS_DIR.mkdir(parents=True, exist_ok=True)


class GoogleCalendarIntegration:
    """
    Google Calendar integration for a specific hospital/client.
    
    Each hospital has their own OAuth credentials stored separately.
    """
    
    def __init__(self, client_id: str):
        """
        Initialize calendar integration for a specific client.
        
        Args:
            client_id: Unique identifier for the hospital/client
        """
        self.client_id = client_id
        self.credentials_file = CREDENTIALS_DIR / f"{client_id}_credentials.json"
        self.creds: Optional[Credentials] = None
        self.service = None
        
        # Load existing credentials if available
        self._load_credentials()
    
    def _load_credentials(self):
        """Load saved credentials for this client."""
        if self.credentials_file.exists():
            try:
                self.creds = Credentials.from_authorized_user_file(
                    str(self.credentials_file), SCOPES
                )
                if self.creds and self.creds.valid:
                    self._build_service()
                elif self.creds and self.creds.expired and self.creds.refresh_token:
                    self.creds.refresh(Request())
                    self._save_credentials()
                    self._build_service()
            except Exception as e:
                logger.error(f"Error loading credentials for {self.client_id}: {e}")
                self.creds = None
    
    def _save_credentials(self):
        """Save credentials for this client."""
        if self.creds:
            with open(self.credentials_file, 'w') as f:
                f.write(self.creds.to_json())
    
    def _build_service(self):
        """Build the Google Calendar service."""
        if self.creds and self.creds.valid:
            self.service = build('calendar', 'v3', credentials=self.creds)
    
    def is_connected(self) -> bool:
        """Check if calendar is connected and credentials are valid."""
        return self.creds is not None and self.creds.valid
    
    def get_auth_url(self, redirect_uri: str) -> str:
        """
        Get the OAuth authorization URL for connecting Google Calendar.
        
        Args:
            redirect_uri: URL to redirect after authorization
            
        Returns:
            Authorization URL for the user to visit
        """
        # Load client secrets from environment or file
        client_config = {
            "web": {
                "client_id": os.getenv("GOOGLE_OAUTH_CLIENT_ID"),
                "client_secret": os.getenv("GOOGLE_OAUTH_CLIENT_SECRET"),
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": [redirect_uri]
            }
        }
        
        flow = Flow.from_client_config(client_config, scopes=SCOPES)
        flow.redirect_uri = redirect_uri
        
        auth_url, _ = flow.authorization_url(
            access_type='offline',
            include_granted_scopes='true',
            prompt='consent',
            state=self.client_id  # Pass client_id in state for callback
        )
        
        return auth_url
    
    def handle_callback(self, authorization_code: str, redirect_uri: str) -> bool:
        """
        Handle OAuth callback and save credentials.
        
        Args:
            authorization_code: Code from OAuth callback
            redirect_uri: The redirect URI used
            
        Returns:
            True if successful, False otherwise
        """
        try:
            client_config = {
                "web": {
                    "client_id": os.getenv("GOOGLE_OAUTH_CLIENT_ID"),
                    "client_secret": os.getenv("GOOGLE_OAUTH_CLIENT_SECRET"),
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": [redirect_uri]
                }
            }
            
            flow = Flow.from_client_config(client_config, scopes=SCOPES)
            flow.redirect_uri = redirect_uri
            flow.fetch_token(code=authorization_code)
            
            self.creds = flow.credentials
            self._save_credentials()
            self._build_service()
            
            logger.info(f"Calendar connected for client: {self.client_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error handling OAuth callback: {e}")
            return False
    
    def get_calendar_info(self) -> Optional[Dict[str, Any]]:
        """Get information about the connected calendar."""
        if not self.is_connected():
            return None
        
        try:
            calendar = self.service.calendars().get(calendarId='primary').execute()
            return {
                "id": calendar.get("id"),
                "summary": calendar.get("summary"),
                "timezone": calendar.get("timeZone")
            }
        except HttpError as e:
            logger.error(f"Error getting calendar info: {e}")
            return None
    
    def get_available_slots(
        self, 
        date: str, 
        duration_minutes: int = 30,
        start_hour: int = 9,
        end_hour: int = 17
    ) -> List[Dict[str, str]]:
        """
        Get available appointment slots for a given date.
        
        Args:
            date: Date in YYYY-MM-DD format
            duration_minutes: Appointment duration
            start_hour: Start of business hours (24h)
            end_hour: End of business hours (24h)
            
        Returns:
            List of available time slots
        """
        if not self.is_connected():
            logger.warning("Calendar not connected in get_available_slots")
            return []
        
        try:
            # Parse the date
            target_date = datetime.strptime(date, "%Y-%m-%d")
            
            # Define time range in local time
            time_min = target_date.replace(hour=start_hour, minute=0, second=0)
            time_max = target_date.replace(hour=end_hour, minute=0, second=0)
            
            logger.info(f"Querying calendar for slots on {date}, {time_min} to {time_max}")
            
            # Use RFC3339 format with timezone offset for IST (+05:30)
            # This tells Google the times are in IST, not UTC
            time_min_str = time_min.strftime("%Y-%m-%dT%H:%M:%S") + "+05:30"
            time_max_str = time_max.strftime("%Y-%m-%dT%H:%M:%S") + "+05:30"
            
            # Get existing events
            events_result = self.service.events().list(
                calendarId='primary',
                timeMin=time_min_str,
                timeMax=time_max_str,
                singleEvents=True,
                orderBy='startTime',
                timeZone='Asia/Kolkata'  # Request times in IST
            ).execute()
            
            events = events_result.get('items', [])
            logger.info(f"Found {len(events)} existing events in calendar")
            
            # Build list of busy times (convert to naive datetime for comparison)
            busy_times = []
            for event in events:
                start = event['start'].get('dateTime', event['start'].get('date'))
                end = event['end'].get('dateTime', event['end'].get('date'))
                
                # Parse the datetime and extract just the time components
                # Google returns times in the requested timezone (IST)
                try:
                    # Handle various datetime formats
                    if '+' in start:
                        start_dt = datetime.fromisoformat(start.replace('+05:30', '').replace('+00:00', ''))
                    else:
                        start_dt = datetime.fromisoformat(start.replace('Z', ''))
                    
                    if '+' in end:
                        end_dt = datetime.fromisoformat(end.replace('+05:30', '').replace('+00:00', ''))
                    else:
                        end_dt = datetime.fromisoformat(end.replace('Z', ''))
                    
                    busy_times.append((start_dt, end_dt))
                except Exception as e:
                    logger.warning(f"Error parsing event time: {e}")
                    continue
            
            # Generate available slots
            available_slots = []
            current_time = time_min
            
            while current_time + timedelta(minutes=duration_minutes) <= time_max:
                slot_end = current_time + timedelta(minutes=duration_minutes)
                
                # Check if slot overlaps with any busy time
                is_available = True
                for busy_start, busy_end in busy_times:
                    if not (slot_end <= busy_start or current_time >= busy_end):
                        is_available = False
                        break
                
                if is_available:
                    available_slots.append({
                        "start": current_time.strftime("%H:%M"),
                        "end": slot_end.strftime("%H:%M"),
                        "datetime": current_time.isoformat()
                    })
                
                current_time += timedelta(minutes=30)  # 30-minute intervals
            
            return available_slots
            
        except HttpError as e:
            logger.error(f"Error getting available slots: {e}")
            return []
    
    def book_appointment(
        self,
        date: str,
        time: str,
        patient_name: str,
        patient_phone: str = "",
        reason: str = "",
        duration_minutes: int = 30
    ) -> Optional[Dict[str, Any]]:
        """
        Book an appointment in the calendar.
        
        Args:
            date: Date in YYYY-MM-DD format
            time: Time in HH:MM format
            patient_name: Name of the patient
            patient_phone: Patient's phone number
            reason: Reason for appointment
            duration_minutes: Duration of appointment
            
        Returns:
            Event details if successful, None otherwise
        """
        if not self.is_connected():
            return None
        
        try:
            # Parse date and time
            start_datetime = datetime.strptime(f"{date} {time}", "%Y-%m-%d %H:%M")
            end_datetime = start_datetime + timedelta(minutes=duration_minutes)
            
            logger.info(f"Booking appointment: {patient_name} at {date} {time}")
            logger.info(f"Start datetime: {start_datetime.isoformat()}, End: {end_datetime.isoformat()}")
            
            # Create event with explicit IST timezone
            event = {
                'summary': f'Appointment: {patient_name}',
                'description': f'Patient: {patient_name}\nPhone: {patient_phone}\nReason: {reason}',
                'start': {
                    'dateTime': start_datetime.isoformat(),
                    'timeZone': 'Asia/Kolkata',
                },
                'end': {
                    'dateTime': end_datetime.isoformat(),
                    'timeZone': 'Asia/Kolkata',
                },
            }
            
            logger.info(f"Event to create: {event}")
            
            created_event = self.service.events().insert(
                calendarId='primary', 
                body=event
            ).execute()
            
            logger.info(f"Appointment booked successfully! Event ID: {created_event.get('id')}")
            
            return {
                "event_id": created_event.get('id'),
                "summary": created_event.get('summary'),
                "start": date + " " + time,
                "patient_name": patient_name,
                "confirmation": f"Appointment confirmed for {patient_name} on {date} at {time}"
            }
            
        except HttpError as e:
            logger.error(f"Error booking appointment: {e}")
            return None
    
    def cancel_appointment(self, event_id: str) -> bool:
        """
        Cancel an appointment.
        
        Args:
            event_id: Google Calendar event ID
            
        Returns:
            True if successful, False otherwise
        """
        if not self.is_connected():
            return False
        
        try:
            self.service.events().delete(
                calendarId='primary',
                eventId=event_id
            ).execute()
            
            logger.info(f"Appointment {event_id} cancelled")
            return True
            
        except HttpError as e:
            logger.error(f"Error cancelling appointment: {e}")
            return False
    
    def disconnect(self):
        """Disconnect and remove credentials."""
        if self.credentials_file.exists():
            self.credentials_file.unlink()
        self.creds = None
        self.service = None
        logger.info(f"Calendar disconnected for client: {self.client_id}")


# Cache of calendar integrations per client
_calendar_cache: Dict[str, GoogleCalendarIntegration] = {}


def get_calendar_for_client(client_id: str) -> GoogleCalendarIntegration:
    """
    Get or create a calendar integration for a client.
    
    Args:
        client_id: The client/hospital ID
        
    Returns:
        GoogleCalendarIntegration instance
    """
    if client_id not in _calendar_cache:
        _calendar_cache[client_id] = GoogleCalendarIntegration(client_id)
    return _calendar_cache[client_id]
