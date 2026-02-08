"""
Outbound Call Module for LiveKit SIP Trunk Integration

This module provides functionality to create outbound calls using
LiveKit's SIP trunk features. It uses the CreateSIPParticipant API
to dial out to phone numbers and connect them to LiveKit rooms.

Reference: https://docs.livekit.io/telephony/making-calls/outbound-trunk/
"""

import asyncio
import os
import logging
from typing import Optional
from dotenv import load_dotenv

from livekit import api
from livekit.protocol.sip import CreateSIPParticipantRequest

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class OutboundCallManager:
    """
    Manages outbound calls using LiveKit SIP trunk.
    
    This class provides methods to initiate outbound calls to phone numbers
    using the configured SIP trunk.
    """
    
    def __init__(
        self,
        sip_trunk_id: Optional[str] = None,
        livekit_url: Optional[str] = None,
        api_key: Optional[str] = None,
        api_secret: Optional[str] = None,
    ):
        """
        Initialize the OutboundCallManager.
        
        Args:
            sip_trunk_id: The SIP trunk ID for outbound calls (from env if not provided)
            livekit_url: LiveKit server URL (from env if not provided)
            api_key: LiveKit API key (from env if not provided)
            api_secret: LiveKit API secret (from env if not provided)
        """
        self.sip_trunk_id = sip_trunk_id or os.getenv("SIP_TRUNK_ID")
        self.livekit_url = livekit_url or os.getenv("LIVEKIT_URL")
        self.api_key = api_key or os.getenv("LIVEKIT_API_KEY")
        self.api_secret = api_secret or os.getenv("LIVEKIT_API_SECRET")
        
        if not all([self.sip_trunk_id, self.livekit_url, self.api_key, self.api_secret]):
            raise ValueError(
                "Missing required configuration. Ensure SIP_TRUNK_ID, LIVEKIT_URL, "
                "LIVEKIT_API_KEY, and LIVEKIT_API_SECRET are set."
            )
        
        # Initialize LiveKit API client
        self.lk_api = api.LiveKitAPI(
            url=self.livekit_url,
            api_key=self.api_key,
            api_secret=self.api_secret,
        )
    
    async def create_outbound_call(
        self,
        phone_number: str,
        room_name: str,
        participant_identity: Optional[str] = None,
        participant_name: Optional[str] = None,
        wait_until_answered: bool = True,
    ) -> dict:
        """
        Create an outbound call to a phone number.
        
        Args:
            phone_number: The phone number to dial (e.g., "+917451835976")
            room_name: The LiveKit room name to connect the participant to
            participant_identity: Unique identifier for the participant (auto-generated if not provided)
            participant_name: Display name for the participant (defaults to phone number)
            wait_until_answered: Wait until the call is answered before returning
            
        Returns:
            dict: Information about the created SIP participant
        """
        # Format phone number (ensure it has country code)
        if not phone_number.startswith("+"):
            # Assume Indian number if no country code
            phone_number = f"+91{phone_number}"
        
        # Generate default identity and name if not provided
        if not participant_identity:
            participant_identity = f"sip_phone_{phone_number.replace('+', '')}"
        
        if not participant_name:
            participant_name = f"Phone: {phone_number}"
        
        logger.info(f"Initiating outbound call to {phone_number}")
        logger.info(f"Room: {room_name}, Identity: {participant_identity}")
        
        try:
            # Create the SIP participant request
            request = CreateSIPParticipantRequest(
                sip_trunk_id=self.sip_trunk_id,
                sip_call_to=phone_number,
                room_name=room_name,
                participant_identity=participant_identity,
                participant_name=participant_name,
                wait_until_answered=wait_until_answered,
            )
            
            # Make the API call to create the SIP participant
            participant_info = await self.lk_api.sip.create_sip_participant(request)
            
            logger.info(f"Successfully created outbound call to {phone_number}")
            logger.info(f"Participant SID: {participant_info.participant_id}")
            
            return {
                "success": True,
                "phone_number": phone_number,
                "room_name": room_name,
                "participant_identity": participant_identity,
                "participant_id": participant_info.participant_id,
                "sip_call_id": participant_info.sip_call_id,
            }
            
        except Exception as e:
            logger.error(f"Failed to create outbound call: {e}")
            return {
                "success": False,
                "phone_number": phone_number,
                "error": str(e),
            }
    
    async def close(self):
        """Close the LiveKit API client."""
        await self.lk_api.aclose()


async def make_outbound_call(
    phone_number: str,
    room_name: str = "outbound-call-room",
    sip_trunk_id: Optional[str] = None,
) -> dict:
    """
    Convenience function to make a single outbound call.
    
    Args:
        phone_number: The phone number to dial
        room_name: The LiveKit room name (defaults to "outbound-call-room")
        sip_trunk_id: Optional SIP trunk ID (uses env variable if not provided)
        
    Returns:
        dict: Result of the outbound call attempt
    """
    manager = OutboundCallManager(sip_trunk_id=sip_trunk_id)
    try:
        result = await manager.create_outbound_call(
            phone_number=phone_number,
            room_name=room_name,
        )
        return result
    finally:
        await manager.close()


# ============================================
# Main execution - Call to 7451835976
# ============================================

async def main():
    """
    Main function to demonstrate outbound calling.
    
    This will call the number 7451835976 using the configured SIP trunk.
    """
    # Target phone number to call
    TARGET_PHONE_NUMBER = "+917451835976"
    
    # Room name for the call
    ROOM_NAME = "outbound-call-demo"
    
    print("=" * 50)
    print("LiveKit SIP Outbound Call Demo")
    print("=" * 50)
    print(f"Target Number: {TARGET_PHONE_NUMBER}")
    print(f"Room Name: {ROOM_NAME}")
    print("=" * 50)
    
    try:
        # Create the outbound call manager
        manager = OutboundCallManager()
        
        # Make the outbound call
        print("\nInitiating outbound call...")
        result = await manager.create_outbound_call(
            phone_number=TARGET_PHONE_NUMBER,
            room_name=ROOM_NAME,
            participant_name=f"Customer {TARGET_PHONE_NUMBER}",
            wait_until_answered=True,
        )
        
        if result["success"]:
            print("\n✅ Call connected successfully!")
            print(f"   Participant ID: {result['participant_id']}")
            print(f"   SIP Call ID: {result['sip_call_id']}")
        else:
            print(f"\n❌ Call failed: {result['error']}")
        
        # Close the API client
        await manager.close()
        
        return result
        
    except ValueError as e:
        print(f"\n❌ Configuration Error: {e}")
        print("\nMake sure you have the following environment variables set:")
        print("  - LIVEKIT_URL")
        print("  - LIVEKIT_API_KEY")
        print("  - LIVEKIT_API_SECRET")
        print("  - SIP_TRUNK_ID")
        return {"success": False, "error": str(e)}
    
    except Exception as e:
        print(f"\n❌ Unexpected Error: {e}")
        return {"success": False, "error": str(e)}


if __name__ == "__main__":
    # Run the main function
    result = asyncio.run(main())
    
    # Exit with appropriate code
    exit(0 if result.get("success") else 1)
