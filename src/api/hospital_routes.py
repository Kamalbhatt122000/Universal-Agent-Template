"""
Hospital API Endpoints

This module provides REST API endpoints for hospital configuration,
Google Calendar OAuth, and appointment management.
"""

import os
import json
import logging
from pathlib import Path
from typing import Optional, List
from datetime import datetime

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel

from ..integrations.google_calendar import get_calendar_for_client, GoogleCalendarIntegration

logger = logging.getLogger(__name__)

# Router for hospital endpoints
router = APIRouter(prefix="/api/hospitals", tags=["hospitals"])

# Storage path for hospital configs
HOSPITAL_CONFIG_DIR = Path("./config/hospitals")
HOSPITAL_CONFIG_DIR.mkdir(parents=True, exist_ok=True)


# =============================================================================
# Request/Response Models
# =============================================================================

class LanguageConfig(BaseModel):
    language: str = "english"
    accent: str = "neutral"


class VoiceConfig(BaseModel):
    tone: str = "calm"
    speech_rate: float = 1.0


class SectorConfig(BaseModel):
    sector: str = "healthcare"


class RoleConfig(BaseModel):
    role: str = "receptionist"


class HospitalConfig(BaseModel):
    client_id: str
    client_name: str
    greeting: Optional[str] = None
    phone_numbers: List[str] = []
    language: Optional[LanguageConfig] = None
    voice: Optional[VoiceConfig] = None
    sector: Optional[SectorConfig] = None
    role: Optional[RoleConfig] = None
    custom_instructions: Optional[str] = None


class HospitalResponse(BaseModel):
    client_id: str
    client_name: str
    greeting: Optional[str] = None
    phone_numbers: List[str] = []
    language: Optional[dict] = None
    voice: Optional[dict] = None
    sector: Optional[dict] = None
    role: Optional[dict] = None
    calendar_connected: bool = False
    calendar_email: Optional[str] = None


class CalendarAuthResponse(BaseModel):
    auth_url: str


# =============================================================================
# Helper Functions
# =============================================================================

def get_hospital_config_path(client_id: str) -> Path:
    """Get the config file path for a hospital."""
    return HOSPITAL_CONFIG_DIR / f"{client_id}.json"


def load_hospital_config(client_id: str) -> Optional[dict]:
    """Load hospital configuration from file."""
    config_path = get_hospital_config_path(client_id)
    if config_path.exists():
        with open(config_path, 'r') as f:
            return json.load(f)
    return None


def save_hospital_config(config: dict):
    """Save hospital configuration to file."""
    config_path = get_hospital_config_path(config['client_id'])
    
    # Add metadata
    config['updated_at'] = datetime.now().isoformat()
    if 'created_at' not in config:
        config['created_at'] = config['updated_at']
    
    with open(config_path, 'w') as f:
        json.dump(config, f, indent=2)


def list_all_hospitals() -> List[dict]:
    """List all hospital configurations."""
    hospitals = []
    for config_file in HOSPITAL_CONFIG_DIR.glob("*.json"):
        try:
            with open(config_file, 'r') as f:
                config = json.load(f)
                
                # Check calendar status
                calendar = get_calendar_for_client(config['client_id'])
                config['calendar_connected'] = calendar.is_connected()
                if calendar.is_connected():
                    cal_info = calendar.get_calendar_info()
                    config['calendar_email'] = cal_info.get('id') if cal_info else None
                
                hospitals.append(config)
        except Exception as e:
            logger.error(f"Error loading config {config_file}: {e}")
    
    return hospitals


def get_hospital_by_phone(phone_number: str) -> Optional[str]:
    """Find hospital client_id by phone number."""
    # Clean phone number
    clean_phone = phone_number.replace(" ", "").replace("-", "")
    
    for config_file in HOSPITAL_CONFIG_DIR.glob("*.json"):
        try:
            with open(config_file, 'r') as f:
                config = json.load(f)
                phone_numbers = config.get('phone_numbers', [])
                
                for num in phone_numbers:
                    clean_num = num.replace(" ", "").replace("-", "")
                    if clean_phone.endswith(clean_num[-10:]) or clean_num.endswith(clean_phone[-10:]):
                        return config['client_id']
        except Exception as e:
            logger.error(f"Error checking config {config_file}: {e}")
    
    return None


# =============================================================================
# API Endpoints
# =============================================================================

@router.get("", response_model=List[HospitalResponse])
async def list_hospitals():
    """List all configured hospitals."""
    hospitals = list_all_hospitals()
    return hospitals


@router.get("/{client_id}", response_model=HospitalResponse)
async def get_hospital(client_id: str):
    """Get a specific hospital configuration."""
    config = load_hospital_config(client_id)
    
    if not config:
        raise HTTPException(status_code=404, detail="Hospital not found")
    
    # Check calendar status
    calendar = get_calendar_for_client(client_id)
    config['calendar_connected'] = calendar.is_connected()
    if calendar.is_connected():
        cal_info = calendar.get_calendar_info()
        config['calendar_email'] = cal_info.get('id') if cal_info else None
    
    return config


@router.post("", response_model=HospitalResponse)
async def create_hospital(hospital: HospitalConfig):
    """Create a new hospital configuration."""
    
    # Check if already exists
    if load_hospital_config(hospital.client_id):
        raise HTTPException(status_code=400, detail="Hospital with this ID already exists")
    
    # Prepare config
    config = hospital.dict()
    
    # Set default greeting if not provided
    if not config.get('greeting'):
        config['greeting'] = f"Hello, thank you for calling {hospital.client_name}. How may I help you today?"
    
    # Set defaults
    if not config.get('language'):
        config['language'] = {'language': 'english', 'accent': 'neutral'}
    if not config.get('voice'):
        config['voice'] = {'tone': 'calm', 'speech_rate': 1.0}
    if not config.get('sector'):
        config['sector'] = {'sector': 'healthcare'}
    if not config.get('role'):
        config['role'] = {'role': 'receptionist'}
    
    # Save config
    save_hospital_config(config)
    
    config['calendar_connected'] = False
    return config


@router.put("/{client_id}", response_model=HospitalResponse)
async def update_hospital(client_id: str, hospital: HospitalConfig):
    """Update an existing hospital configuration."""
    
    existing = load_hospital_config(client_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Hospital not found")
    
    # Update config
    config = hospital.dict()
    config['client_id'] = client_id  # Ensure ID doesn't change
    config['created_at'] = existing.get('created_at')
    
    # Set default greeting if not provided
    if not config.get('greeting'):
        config['greeting'] = f"Hello, thank you for calling {hospital.client_name}. How may I help you today?"
    
    # Save config
    save_hospital_config(config)
    
    # Check calendar status
    calendar = get_calendar_for_client(client_id)
    config['calendar_connected'] = calendar.is_connected()
    if calendar.is_connected():
        cal_info = calendar.get_calendar_info()
        config['calendar_email'] = cal_info.get('id') if cal_info else None
    
    return config


@router.delete("/{client_id}")
async def delete_hospital(client_id: str):
    """Delete a hospital configuration."""
    
    config_path = get_hospital_config_path(client_id)
    if not config_path.exists():
        raise HTTPException(status_code=404, detail="Hospital not found")
    
    # Delete config file
    config_path.unlink()
    
    # Disconnect calendar
    calendar = get_calendar_for_client(client_id)
    calendar.disconnect()
    
    return {"message": "Hospital deleted successfully"}


# =============================================================================
# Google Calendar OAuth Endpoints
# =============================================================================

@router.get("/{client_id}/calendar/auth-url", response_model=CalendarAuthResponse)
async def get_calendar_auth_url(client_id: str):
    """Get Google Calendar OAuth authorization URL."""
    
    # Verify hospital exists
    if not load_hospital_config(client_id):
        raise HTTPException(status_code=404, detail="Hospital not found")
    
    # Get OAuth URL
    calendar = get_calendar_for_client(client_id)
    redirect_uri = os.getenv("GOOGLE_OAUTH_REDIRECT_URI", "http://localhost:8000/api/hospitals/calendar/callback")
    
    auth_url = calendar.get_auth_url(redirect_uri)
    
    return {"auth_url": auth_url}


@router.get("/calendar/callback", response_class=HTMLResponse)
async def calendar_oauth_callback(
    code: str = Query(...),
    state: str = Query(...)  # client_id is passed in state
):
    """Handle Google Calendar OAuth callback."""
    
    client_id = state
    
    # Get calendar integration
    calendar = get_calendar_for_client(client_id)
    redirect_uri = os.getenv("GOOGLE_OAUTH_REDIRECT_URI", "http://localhost:8000/api/hospitals/calendar/callback")
    
    success = calendar.handle_callback(code, redirect_uri)
    
    if success:
        cal_info = calendar.get_calendar_info()
        email = cal_info.get('id', 'Unknown') if cal_info else 'Unknown'
        
        # Return HTML that sends message to parent window and closes
        return f"""
        <!DOCTYPE html>
        <html>
        <head><title>Calendar Connected</title></head>
        <body>
            <h2>✓ Google Calendar Connected!</h2>
            <p>Calendar: {email}</p>
            <p>You can close this window.</p>
            <script>
                if (window.opener) {{
                    window.opener.postMessage({{
                        type: 'calendar_connected',
                        email: '{email}'
                    }}, '*');
                    setTimeout(() => window.close(), 2000);
                }}
            </script>
        </body>
        </html>
        """
    else:
        return """
        <!DOCTYPE html>
        <html>
        <head><title>Connection Failed</title></head>
        <body>
            <h2>✕ Failed to connect Google Calendar</h2>
            <p>Please try again.</p>
            <script>
                setTimeout(() => window.close(), 3000);
            </script>
        </body>
        </html>
        """


@router.post("/{client_id}/calendar/disconnect")
async def disconnect_calendar(client_id: str):
    """Disconnect Google Calendar from a hospital."""
    
    calendar = get_calendar_for_client(client_id)
    calendar.disconnect()
    
    return {"message": "Calendar disconnected"}


@router.get("/{client_id}/calendar/status")
async def get_calendar_status(client_id: str):
    """Check if Google Calendar is connected for a hospital."""
    
    calendar = get_calendar_for_client(client_id)
    
    if calendar.is_connected():
        cal_info = calendar.get_calendar_info()
        return {
            "connected": True,
            "email": cal_info.get('id') if cal_info else None,
            "timezone": cal_info.get('timeZone') if cal_info else None
        }
    else:
        return {"connected": False}


# =============================================================================
# Appointment Endpoints (for testing)
# =============================================================================

@router.get("/{client_id}/appointments/available")
async def get_available_slots(client_id: str, date: str = Query(...)):
    """Get available appointment slots for a date."""
    
    calendar = get_calendar_for_client(client_id)
    
    if not calendar.is_connected():
        raise HTTPException(status_code=400, detail="Calendar not connected")
    
    slots = calendar.get_available_slots(date)
    return {"date": date, "slots": slots}


@router.post("/{client_id}/appointments/book")
async def book_appointment_api(
    client_id: str,
    date: str = Query(...),
    time: str = Query(...),
    patient_name: str = Query(...),
    patient_phone: str = Query(""),
    reason: str = Query("General consultation")
):
    """Book an appointment (for testing)."""
    
    calendar = get_calendar_for_client(client_id)
    
    if not calendar.is_connected():
        raise HTTPException(status_code=400, detail="Calendar not connected")
    
    result = calendar.book_appointment(
        date=date,
        time=time,
        patient_name=patient_name,
        patient_phone=patient_phone,
        reason=reason
    )
    
    if result:
        return result
    else:
        raise HTTPException(status_code=500, detail="Failed to book appointment")
