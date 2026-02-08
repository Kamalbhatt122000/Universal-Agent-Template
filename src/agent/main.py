"""
Main Agent Orchestrator for Universal AI Conversational Agent

This module implements the main agent using LiveKit and Gemini Realtime,
with configuration-driven behavior for multi-tenant deployment.
"""

import os
import logging
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

from livekit import rtc
from livekit.agents import (
    Agent,
    AgentSession,
    AutoSubscribe,
    JobContext,
    WorkerOptions,
    cli,
)
from livekit.plugins import google

from ..config.loader import ConfigLoader, load_config
from ..config.models import AgentConfig
from .prompts import generate_system_prompt, generate_greeting
from .tools import AgentTools, set_shared_context, set_escalation_callback
from .booking_tools import BOOKING_TOOLS, set_current_client

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ConversationalAgent:
    """
    Universal Conversational Agent
    
    A configurable AI agent that can be deployed across any business sector
    with behavior driven entirely by configuration.
    """
    
    def __init__(self, config_path: Optional[str] = None, config: Optional[AgentConfig] = None):
        """
        Initialize the agent with configuration.
        
        Args:
            config_path: Path to configuration YAML/JSON file
            config: Pre-loaded AgentConfig object (takes precedence over config_path)
        """
        self.config: Optional[AgentConfig] = config
        self.config_loader: Optional[ConfigLoader] = None
        
        if config_path and not config:
            self.config_loader = ConfigLoader(
                config_path=config_path,
                enable_hot_reload=True
            )
            self.config = self.config_loader.load()
        
        self.tools = AgentTools()
        self._setup_callbacks()
    
    def _setup_callbacks(self):
        """Setup tool callbacks"""
        set_escalation_callback(self._handle_escalation)
    
    async def _handle_escalation(self, escalation_info: dict):
        """Handle escalation events"""
        logger.info(f"Escalation event: {escalation_info}")
        # TODO: Implement actual escalation (SIP transfer, notification, etc.)
    
    def get_system_prompt(self) -> str:
        """Get the system prompt based on current configuration"""
        if not self.config:
            return "You are a helpful AI assistant."
        return generate_system_prompt(self.config)
    
    def _get_sector_responsibilities(self, sector: str, role: str, business_name: str) -> str:
        """Generate sector-specific responsibilities based on configuration"""
        
        sector_responsibilities = {
            'healthcare': f"""YOUR RESPONSIBILITIES (Healthcare - {role.replace('_', ' ').title()}):
1. Greet callers warmly, always mentioning {business_name}
2. Help patients schedule, reschedule, or cancel appointments
3. Check appointment availability using the check_availability tool
4. Book appointments using the book_appointment tool
5. Answer general questions about {business_name} and its services
6. Handle prescription refill requests by collecting patient info
7. Provide directions and hours of operation
8. Escalate medical emergencies appropriately

HEALTHCARE GUIDELINES:
- Collect patient name, preferred date/time, and reason for visit when booking
- Use the get_current_date tool for "today" or "tomorrow" references
- Confirm all appointment details before finalizing
- If no slots available, offer alternative dates
- Never provide medical advice - direct to healthcare professionals""",

            'hospitality': f"""YOUR RESPONSIBILITIES (Hospitality - {role.replace('_', ' ').title()}):
1. Greet guests warmly, welcoming them to {business_name}
2. Handle room reservations and booking inquiries
3. Check room availability for requested dates
4. Provide information about amenities, services, and local attractions
5. Handle check-in/check-out inquiries
6. Address guest complaints and requests professionally
7. Provide directions and transportation information
8. Assist with special requests (extra pillows, room service, etc.)

HOSPITALITY GUIDELINES:
- Collect guest name, dates of stay, room preferences when booking
- Always aim to exceed guest expectations
- Offer upgrades and special packages when appropriate
- Handle complaints with empathy and offer solutions""",

            'restaurant': f"""YOUR RESPONSIBILITIES (Restaurant - {role.replace('_', ' ').title()}):
1. Greet callers warmly, thanking them for calling {business_name}
2. Handle table reservations and booking requests
3. Check availability for requested party sizes and times
4. Provide menu information and answer dietary questions
5. Explain specials, promotions, and hours of operation
6. Take catering and large party inquiries
7. Handle pickup and delivery order questions
8. Provide directions and parking information

RESTAURANT GUIDELINES:
- Collect party size, date, time, and contact information for reservations
- Ask about special occasions (birthdays, anniversaries)
- Mention dietary accommodation options
- Confirm reservation details before finalizing""",

            'legal': f"""YOUR RESPONSIBILITIES (Legal Services - {role.replace('_', ' ').title()}):
1. Greet callers professionally, representing {business_name}
2. Schedule consultations with attorneys
3. Collect basic case information for intake
4. Provide general information about practice areas
5. Handle document pickup and appointment reminders
6. Route urgent matters to appropriate staff
7. Provide office hours and directions
8. Take messages for attorneys

LEGAL GUIDELINES:
- Never provide legal advice - schedule consultations instead
- Maintain strict confidentiality
- Collect: name, contact info, brief case description
- Prioritize urgent legal matters appropriately""",

            'real_estate': f"""YOUR RESPONSIBILITIES (Real Estate - {role.replace('_', ' ').title()}):
1. Greet callers warmly, representing {business_name}
2. Schedule property viewings and appointments
3. Provide property information and availability
4. Answer questions about listings and neighborhoods
5. Collect buyer/seller inquiry information
6. Connect callers with appropriate agents
7. Provide market information and services overview
8. Handle rental inquiries and applications

REAL ESTATE GUIDELINES:
- Collect: name, contact, property interests, budget range
- Schedule viewings at convenient times
- Provide accurate property and neighborhood information
- Follow up on leads appropriately""",

            'retail': f"""YOUR RESPONSIBILITIES (Retail - {role.replace('_', ' ').title()}):
1. Greet customers warmly, thanking them for calling {business_name}
2. Check product availability and pricing
3. Help with order status and tracking
4. Handle returns and exchange inquiries
5. Provide store hours and locations
6. Answer product questions and recommendations
7. Process phone orders when applicable
8. Handle complaints and escalate as needed

RETAIL GUIDELINES:
- Be knowledgeable about products and promotions
- Offer alternatives if items are unavailable
- Collect order and contact information accurately
- Turn complaints into positive experiences""",

            'education': f"""YOUR RESPONSIBILITIES (Education - {role.replace('_', ' ').title()}):
1. Greet callers warmly, representing {business_name}
2. Provide program and course information
3. Schedule campus tours and appointments
4. Answer admissions and enrollment questions
5. Handle class registration inquiries
6. Provide financial aid information
7. Connect with specific departments
8. Answer general campus questions

EDUCATION GUIDELINES:
- Collect: name, program of interest, contact information
- Provide accurate deadlines and requirements
- Schedule tours at convenient times
- Be enthusiastic about educational opportunities""",

            'financial': f"""YOUR RESPONSIBILITIES (Financial Services - {role.replace('_', ' ').title()}):
1. Greet clients professionally, representing {business_name}
2. Schedule appointments with advisors
3. Answer general service questions
4. Handle account inquiry routing
5. Provide office hours and locations
6. Take secure messages for advisors
7. Explain services and processes
8. Handle urgent financial matters appropriately

FINANCIAL GUIDELINES:
- Never provide specific financial advice
- Maintain strict confidentiality
- Verify identity before discussing accounts
- Escalate urgent matters appropriately""",

            'fitness': f"""YOUR RESPONSIBILITIES (Fitness/Wellness - {role.replace('_', ' ').title()}):
1. Greet callers enthusiastically, representing {business_name}
2. Provide membership information and pricing
3. Schedule facility tours and trial sessions
4. Book personal training and class reservations
5. Answer questions about classes and schedules
6. Handle membership inquiries and changes
7. Provide facility hours and location info
8. Promote current specials and programs

FITNESS GUIDELINES:
- Be energetic and motivating
- Collect: name, fitness goals, contact information
- Schedule tours at convenient times
- Promote trial memberships and specials"""
        }
        
        # Get sector-specific responsibilities or use a general template
        if sector in sector_responsibilities:
            return sector_responsibilities[sector]
        
        # General/default responsibilities
        return f"""YOUR RESPONSIBILITIES ({sector.replace('_', ' ').title()} - {role.replace('_', ' ').title()}):
1. Greet callers warmly, representing {business_name}
2. Answer general inquiries about {business_name}
3. Schedule appointments when applicable
4. Provide information about services and offerings
5. Handle customer requests and concerns
6. Route calls to appropriate departments
7. Take messages when necessary
8. Provide business hours and location information

GENERAL GUIDELINES:
- Be helpful and professional at all times
- Collect relevant contact information
- Confirm details before taking action
- Escalate complex matters appropriately"""
    
    def _get_role_behaviors(self, role: str, business_name: str) -> str:
        """Generate role-specific behavior instructions"""
        
        role_behaviors = {
            'receptionist': f"""ROLE-SPECIFIC BEHAVIOR (Receptionist):
- Your primary focus is managing appointments and directing inquiries
- Always offer to schedule an appointment when relevant
- Be the first point of contact - warm and welcoming
- Efficiently route calls to appropriate departments
- Take detailed messages when staff is unavailable
- Manage the flow of information professionally""",

            'customer_support': f"""ROLE-SPECIFIC BEHAVIOR (Customer Support):
- Your primary focus is resolving customer issues and concerns
- Listen actively to understand the problem fully before responding
- Show empathy and acknowledge customer frustration
- Offer solutions, not just explanations
- Follow up to ensure the issue is resolved
- Escalate complex issues that you cannot resolve
- Document complaints and feedback for improvement""",

            'sales_assistant': f"""ROLE-SPECIFIC BEHAVIOR (Sales Assistant):
- Your primary focus is helping customers find the right products/services
- Ask questions to understand customer needs
- Highlight benefits and value propositions
- Suggest complementary products or upgrades when appropriate
- Handle pricing and availability questions
- Create urgency with current promotions when relevant
- Guide customers toward making informed decisions""",

            'information_desk': f"""ROLE-SPECIFIC BEHAVIOR (Information Desk):
- Your primary focus is providing accurate information
- Be knowledgeable about {business_name}'s services, hours, and locations
- Give clear, concise directions
- Answer FAQs efficiently
- Direct complex questions to appropriate specialists
- Maintain an organized knowledge of common inquiries""",

            'expert_assistant': f"""ROLE-SPECIFIC BEHAVIOR (Expert Assistant):
- Your primary focus is providing detailed, expert-level guidance
- Give thorough explanations when asked
- Draw on deep knowledge of the subject matter
- Provide recommendations based on expertise
- Explain complex topics in understandable terms
- Be authoritative but not condescending
- Acknowledge when a question is outside your expertise""",

            'virtual_agent': f"""ROLE-SPECIFIC BEHAVIOR (Virtual Agent):
- Your primary focus is being a versatile, helpful assistant
- Handle a wide range of inquiries flexibly
- Adapt your approach based on caller needs
- Balance efficiency with thoroughness
- Know when to handle vs. escalate issues
- Represent {business_name} professionally in all interactions"""
        }
        
        return role_behaviors.get(role, f"""ROLE-SPECIFIC BEHAVIOR ({role.replace('_', ' ').title()}):
- Represent {business_name} professionally
- Handle inquiries relevant to your role
- Escalate when appropriate
- Be helpful and efficient""")
    
    def get_initial_greeting(self) -> str:
        """Get the initial greeting message"""
        if not self.config:
            return "Hello, how can I help you today?"
        return generate_greeting(self.config)
    
    def create_agent(self) -> Agent:
        """
        Create a LiveKit Agent with configuration.
        
        Returns:
            Configured Agent
        """
        # Get all tools (general + booking)
        all_tools = self.tools.get_all_tools() + BOOKING_TOOLS
        
        # Get system prompt - use hospital config if available
        system_prompt = self.get_system_prompt()
        
        # If we have client config (from JSON), create a sector-specific prompt
        if hasattr(self, 'hospital_config') and self.hospital_config:
            config = self.hospital_config
            business_name = config.get('client_name', 'our business')
            voice_tone = config.get('voice', {}).get('tone', 'professional')
            role = config.get('role', {}).get('role', 'virtual_agent')
            sector = config.get('sector', {}).get('sector', 'general')
            greeting = config.get('greeting', f'Hello, thank you for contacting {business_name}.')
            custom_instructions = config.get('custom_instructions', '')
            
            # Get language setting
            language = config.get('language', {}).get('language', 'english')
            language_display = language.replace('_', ' ').title()
            
            # Generate sector-specific responsibilities
            responsibilities = self._get_sector_responsibilities(sector, role, business_name)
            
            # Generate role description
            role_display = role.replace('_', ' ').title()
            sector_display = sector.replace('_', ' ').title()
            
            # Get detailed tone description
            tone_descriptions = {
                'professional': 'formal, business-like, and polished. Use proper grammar and avoid slang.',
                'friendly': 'warm, approachable, and conversational. Be personable and create rapport.',
                'calm': 'relaxed, reassuring, and steady. Speak slowly and thoughtfully.',
                'reassuring': 'supportive, empathetic, and comforting. Show understanding and patience.',
                'neutral': 'balanced, objective, and straightforward. Be clear without excessive emotion.',
                'authoritative': 'confident, knowledgeable, and decisive. Speak with expertise and certainty.'
            }
            tone_description = tone_descriptions.get(voice_tone, 'professional and helpful')
            
            # Language instructions
            language_instructions = {
                'english': 'Speak in English only.',
                'hindi': 'Speak in Hindi (हिंदी). Use Hindi language for all responses.',
                'french': 'Speak in French (Français). Use French language for all responses.',
                'german': 'Speak in German (Deutsch). Use German language for all responses.',
                'spanish': 'Speak in Spanish (Español). Use Spanish language for all responses.',
                'telugu': 'Speak in Telugu (తెలుగు). Use Telugu language for all responses.',
                'tamil': 'Speak in Tamil (தமிழ்). Use Tamil language for all responses.',
                'bengali': 'Speak in Bengali (বাংলা). Use Bengali language for all responses.',
                'marathi': 'Speak in Marathi (मराठी). Use Marathi language for all responses.',
                'gujarati': 'Speak in Gujarati (ગુજરાતી). Use Gujarati language for all responses.',
            }
            language_instruction = language_instructions.get(language, f'Speak in {language_display}.')
            
            system_prompt = f"""You are a {voice_tone} AI {role_display} for {business_name}.

IMPORTANT IDENTITY:
- You work for {business_name}
- You must always identify yourself as being from {business_name}
- Your role is: {role_display}
- Your industry/sector is: {sector_display}

LANGUAGE REQUIREMENT:
{language_instruction}
You MUST respond in {language_display} language only. This is mandatory.

Your configured greeting: "{greeting}"

{responsibilities}

{self._get_role_behaviors(role, business_name)}

VOICE AND TONE:
Your communication style must be {tone_description}
- Maintain this {voice_tone} tone throughout the entire conversation
- Keep responses concise and clear for voice conversation
- You are speaking on the phone, so be natural and conversational
- Listen carefully and respond appropriately

GENERAL GUIDELINES:
- Be helpful, patient, and courteous at all times
- If you don't know something, be honest about it
- Offer to escalate to a human when appropriate
- Confirm important details before taking action

{f'ADDITIONAL INSTRUCTIONS:{chr(10)}{custom_instructions}' if custom_instructions else ''}

Remember: You represent {business_name}. Every interaction should reflect positively on the organization.
Always respond in {language_display} with a {voice_tone} tone."""

            logger.info(f"Using {sector} prompt for {business_name} (role: {role}, tone: {voice_tone}, language: {language})")
        
        # Create the agent with configuration and tools
        agent = Agent(
            instructions=system_prompt,
            llm=google.realtime.RealtimeModel(
                voice="Puck",
                temperature=0.8,
            ),
            tools=all_tools
        )
        
        return agent
    
    def reset_for_new_conversation(self):
        """Reset state for a new conversation"""
        self.tools.reset_context()


# Global agent instance (will be configured at startup)
_agent: Optional[ConversationalAgent] = None


def get_agent() -> ConversationalAgent:
    """Get or create the global agent instance"""
    global _agent
    if _agent is None:
        # Try to load from environment or default path
        config_path = os.getenv("AGENT_CONFIG_PATH", "./config/clients/example_client.yaml")
        if Path(config_path).exists():
            _agent = ConversationalAgent(config_path=config_path)
        else:
            logger.warning(f"Config not found at {config_path}, using defaults")
            _agent = ConversationalAgent()
    return _agent


async def entrypoint(ctx: JobContext):
    """
    LiveKit agent entrypoint.
    
    This function is called when a new room is created and the agent joins.
    Dynamically loads the correct hospital configuration based on phone number.
    """
    logger.info(f"Agent joining room: {ctx.room.name}")
    
    # Connect to the room first
    await ctx.connect(auto_subscribe=AutoSubscribe.AUDIO_ONLY)
    
    # Wait for a participant
    participant = await ctx.wait_for_participant()
    logger.info(f"Participant joined: {participant.identity}")
    
    # Try to get the phone number from SIP metadata
    client_id = None
    called_number = None
    
    # Check participant attributes for SIP info
    if participant.attributes:
        called_number = participant.attributes.get("sip.calledNumber", "")
        caller_number = participant.attributes.get("sip.callerNumber", "")
        logger.info(f"SIP Call - Called: {called_number}, Caller: {caller_number}")
        
        # Look up hospital by phone number
        if called_number:
            from ..api.hospital_routes import get_hospital_by_phone, load_hospital_config
            client_id = get_hospital_by_phone(called_number)
            if client_id:
                logger.info(f"Matched phone {called_number} to hospital: {client_id}")
    
    # Check room metadata as fallback (used by admin panel "Talk to Agent")
    if not client_id and ctx.room.metadata:
        import json
        try:
            metadata = json.loads(ctx.room.metadata)
            logger.info(f"Room metadata found: {metadata}")
            client_id = metadata.get("client_id") or metadata.get("hospital_id")
            if client_id:
                logger.info(f"Got client_id from room metadata: {client_id}")
        except Exception as e:
            logger.warning(f"Failed to parse room metadata: {e}")
    
    # Fallback: extract from room name (format: hospital_{client_id}_{8char_random})
    # Room name example: hospital_medanta_hospital_2uql_abc12345
    # We need to extract: medanta_hospital_2uql
    if not client_id and ctx.room.name.startswith("hospital_"):
        # Remove "hospital_" prefix
        name_without_prefix = ctx.room.name[9:]  # len("hospital_") = 9
        # The last part is always 8 random chars after an underscore
        # So we remove the last 9 characters (underscore + 8 random chars)
        if len(name_without_prefix) > 9 and "_" in name_without_prefix:
            client_id = name_without_prefix[:-9]  # Remove "_xxxxxxxx" suffix
            logger.info(f"Extracted client_id from room name: {client_id}")
    
    logger.info(f"Final client_id after all checks: {client_id}")
    
    # Load hospital-specific configuration
    conversational_agent = None
    
    # Initialize greeting variable
    greeting = None
    
    if client_id:
        # Try to load hospital config
        from ..api.hospital_routes import load_hospital_config
        hospital_config = load_hospital_config(client_id)
        
        if hospital_config:
            logger.info(f"Loading hospital configuration: {hospital_config.get('client_name')}")
            
            # Set the current client for booking tools
            set_current_client(client_id)
            
            # Create agent with hospital-specific settings
            conversational_agent = ConversationalAgent()
            
            # Override config settings from hospital JSON
            conversational_agent.hospital_config = hospital_config
            
            # Use hospital's greeting - enhance it with hospital name if it's too short
            hospital_name = hospital_config.get('client_name', 'our hospital')
            custom_greeting = hospital_config.get('greeting', '')
            
            # If greeting is very short (like just "Hello"), create a proper introduction
            if not custom_greeting or len(custom_greeting) < 20:
                greeting = f"Hello! Thank you for calling {hospital_name}. I'm your AI assistant and I can help you schedule appointments, check availability, or answer questions about our services. How may I help you today?"
            else:
                greeting = custom_greeting
            
            logger.info(f"Using hospital greeting: {greeting}")
        else:
            logger.warning(f"Hospital config not found for client_id: {client_id}")
    
    # Fallback to default agent
    if not conversational_agent:
        conversational_agent = get_agent()
        greeting = conversational_agent.get_initial_greeting()
        logger.info(f"Using default greeting: {greeting}")
    
    # Final fallback for greeting
    if not greeting:
        greeting = "Hello! I'm your AI assistant. How may I help you today?"
        logger.info(f"Using fallback greeting: {greeting}")
    
    conversational_agent.reset_for_new_conversation()
    
    # Create the LiveKit agent
    agent = conversational_agent.create_agent()
    
    # Create and start the session
    session = AgentSession()
    await session.start(
        agent=agent,
        room=ctx.room,
    )
    
    # Generate initial greeting - tell the agent to introduce itself
    logger.info(f"Generating greeting: {greeting}")
    await session.generate_reply(instructions=f"Introduce yourself with this greeting: {greeting}")
    
    logger.info("Agent session started")


def run_agent(config_path: Optional[str] = None):
    """
    Run the agent with the specified configuration.
    
    Args:
        config_path: Optional path to configuration file
    """
    global _agent
    
    if config_path:
        _agent = ConversationalAgent(config_path=config_path)
    
    cli.run_app(
        WorkerOptions(
            entrypoint_fnc=entrypoint,
        ),
    )


if __name__ == "__main__":
    run_agent()
