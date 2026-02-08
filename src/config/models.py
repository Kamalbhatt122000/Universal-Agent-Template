"""
Configuration Models for Universal AI Conversational Agent

This module defines all Pydantic models for configuring the AI agent,
including language settings, business sectors, roles, voice personality,
conversation flows, and escalation rules.
"""

from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


# =============================================================================
# ENUMS
# =============================================================================

class Language(str, Enum):
    """Supported languages"""
    ENGLISH = "english"
    FRENCH = "french"
    GERMAN = "german"
    ARABIC = "arabic"
    ITALIAN = "italian"
    SPANISH = "spanish"
    PORTUGUESE = "portuguese"


class Accent(str, Enum):
    """Supported accents/dialects"""
    # English variants
    BRITISH_ENGLISH = "british_english"
    AMERICAN_ENGLISH = "american_english"
    AUSTRALIAN_ENGLISH = "australian_english"
    
    # German variants
    STANDARD_GERMAN = "standard_german"
    SWISS_GERMAN = "swiss_german"
    AUSTRIAN_GERMAN = "austrian_german"
    
    # Arabic variants
    MODERN_STANDARD_ARABIC = "modern_standard_arabic"
    EGYPTIAN_ARABIC = "egyptian_arabic"
    GULF_ARABIC = "gulf_arabic"
    LEVANTINE_ARABIC = "levantine_arabic"
    
    # French variants
    FRENCH_FRANCE = "french_france"
    SWISS_FRENCH = "swiss_french"
    CANADIAN_FRENCH = "canadian_french"
    
    # Default/neutral
    NEUTRAL = "neutral"


class BusinessSector(str, Enum):
    """Supported business sectors"""
    HEALTHCARE = "healthcare"
    HOSPITALITY = "hospitality"
    RESTAURANT = "restaurant"
    SPORT_CLUB = "sport_club"
    FITNESS = "fitness"
    REAL_ESTATE = "real_estate"
    EDUCATION = "education"
    LEGAL = "legal"
    CUSTOMER_SUPPORT = "customer_support"
    RETAIL = "retail"
    FINANCIAL_SERVICES = "financial_services"
    GENERAL = "general"


class AgentRole(str, Enum):
    """Agent role definitions"""
    VIRTUAL_AGENT = "virtual_agent"
    CUSTOMER_SUPPORT = "customer_support"
    EXPERT_ASSISTANT = "expert_assistant"
    RECEPTIONIST = "receptionist"
    SALES_ASSISTANT = "sales_assistant"
    INFORMATION_DESK = "information_desk"
    EMERGENCY_INTAKE = "emergency_intake"


class VoiceTone(str, Enum):
    """Voice/personality tone presets"""
    PROFESSIONAL = "professional"
    FRIENDLY = "friendly"
    NEUTRAL = "neutral"
    URGENT = "urgent"
    CALM = "calm"
    REASSURING = "reassuring"
    AUTHORITATIVE = "authoritative"


class QuestionType(str, Enum):
    """Types of questions in conversation flow"""
    OPEN = "open"
    SINGLE_CHOICE = "single_choice"
    MULTIPLE_CHOICE = "multiple_choice"
    YES_NO = "yes_no"
    CONFIRMATION = "confirmation"


class EscalationDestination(str, Enum):
    """Escalation destination types"""
    PHONE_NUMBER = "phone_number"
    CALL_CENTER = "call_center"
    SUPPORT_DESK = "support_desk"
    EMERGENCY_LINE = "emergency_line"
    EMAIL = "email"


# =============================================================================
# CONFIGURATION MODELS
# =============================================================================

class LanguageConfig(BaseModel):
    """Language and accent configuration"""
    language: Language = Field(default=Language.ENGLISH, description="Primary language")
    accent: Accent = Field(default=Accent.NEUTRAL, description="Accent/dialect variant")
    fallback_language: Optional[Language] = Field(default=None, description="Fallback if primary unavailable")
    
    # Locale-specific settings
    date_format: str = Field(default="MM/DD/YYYY", description="Date format for this locale")
    time_format: str = Field(default="12h", description="Time format (12h or 24h)")
    currency_symbol: str = Field(default="$", description="Currency symbol")


class VoicePersonalityConfig(BaseModel):
    """Voice and personality settings"""
    tone: VoiceTone = Field(default=VoiceTone.PROFESSIONAL, description="Voice tone preset")
    speech_rate: float = Field(default=1.0, ge=0.5, le=2.0, description="Speech rate multiplier")
    formality_level: int = Field(default=5, ge=1, le=10, description="1=casual, 10=very formal")
    empathy_level: int = Field(default=5, ge=1, le=10, description="1=factual, 10=highly empathetic")
    
    # Custom overrides
    custom_greeting: Optional[str] = Field(default=None, description="Custom greeting message")
    custom_farewell: Optional[str] = Field(default=None, description="Custom farewell message")


class RoleConfig(BaseModel):
    """Agent role configuration"""
    role: AgentRole = Field(default=AgentRole.VIRTUAL_AGENT, description="Agent role type")
    authority_level: int = Field(default=5, ge=1, le=10, description="1=info only, 10=full authority")
    explanation_depth: int = Field(default=5, ge=1, le=10, description="1=brief, 10=detailed")
    can_make_recommendations: bool = Field(default=True, description="Can provide recommendations")
    can_make_decisions: bool = Field(default=False, description="Can make binding decisions")


class SectorConfig(BaseModel):
    """Business sector configuration"""
    sector: BusinessSector = Field(default=BusinessSector.GENERAL, description="Business sector")
    compliance_level: int = Field(default=5, ge=1, le=10, description="1=relaxed, 10=strict compliance")
    terminology_set: Optional[str] = Field(default=None, description="Custom terminology file/key")
    
    # Sector-specific flags
    is_regulated: bool = Field(default=False, description="Is this a regulated industry?")
    requires_disclaimer: bool = Field(default=False, description="Requires non-binding disclaimer?")
    disclaimer_text: Optional[str] = Field(default=None, description="Custom disclaimer text")


class QuestionConfig(BaseModel):
    """Single question configuration"""
    id: str = Field(..., description="Unique question identifier")
    text: str = Field(..., description="Question text to ask")
    question_type: QuestionType = Field(default=QuestionType.OPEN, description="Type of question")
    options: Optional[List[str]] = Field(default=None, description="Options for choice questions")
    required: bool = Field(default=True, description="Is response required?")
    validation_regex: Optional[str] = Field(default=None, description="Regex for response validation")
    follow_up_conditions: Optional[Dict[str, str]] = Field(
        default=None, 
        description="Conditional follow-up: {response_pattern: next_question_id}"
    )
    max_retries: int = Field(default=2, description="Max clarification attempts")


class FlowNodeConfig(BaseModel):
    """Conversation flow node configuration"""
    id: str = Field(..., description="Unique node identifier")
    node_type: str = Field(..., description="Node type: message, question, decision, escalate")
    content: Optional[str] = Field(default=None, description="Message or question content")
    question: Optional[QuestionConfig] = Field(default=None, description="Question configuration")
    next_node: Optional[str] = Field(default=None, description="Default next node")
    conditions: Optional[Dict[str, str]] = Field(
        default=None, 
        description="Conditional transitions: {condition: next_node_id}"
    )


class ConversationFlowConfig(BaseModel):
    """Complete conversation flow configuration"""
    start_node: str = Field(..., description="Starting node ID")
    nodes: Dict[str, FlowNodeConfig] = Field(..., description="All flow nodes")
    collect_summary: bool = Field(default=True, description="Collect response summary for escalation")
    max_turns: int = Field(default=20, description="Maximum conversation turns before escalation")


class EscalationTriggerConfig(BaseModel):
    """Escalation trigger configuration"""
    max_unclear_responses: int = Field(default=3, description="Escalate after X unclear responses")
    max_unanswered_questions: int = Field(default=2, description="Escalate after X unanswered questions")
    urgency_keywords: List[str] = Field(
        default=["emergency", "urgent", "help", "danger", "immediately"],
        description="Keywords that trigger escalation"
    )
    explicit_request_phrases: List[str] = Field(
        default=["speak to human", "talk to someone", "real person", "agent", "representative"],
        description="Phrases for explicit escalation request"
    )


class EscalationDestinationConfig(BaseModel):
    """Escalation destination configuration"""
    destination_type: EscalationDestination = Field(..., description="Destination type")
    value: str = Field(..., description="Destination value (phone, email, etc.)")
    priority: int = Field(default=1, ge=1, le=10, description="Priority level")
    availability_hours: Optional[str] = Field(default=None, description="Availability schedule")
    fallback_destination: Optional[str] = Field(default=None, description="Fallback if unavailable")


class EscalationConfig(BaseModel):
    """Complete escalation configuration"""
    enabled: bool = Field(default=True, description="Is escalation enabled?")
    triggers: EscalationTriggerConfig = Field(default_factory=EscalationTriggerConfig)
    destinations: List[EscalationDestinationConfig] = Field(default_factory=list)
    include_transcript: bool = Field(default=True, description="Include conversation transcript")
    include_summary: bool = Field(default=True, description="Include AI-generated summary")


# =============================================================================
# MAIN CONFIGURATION MODEL
# =============================================================================

class AgentConfig(BaseModel):
    """
    Complete Agent Configuration
    
    This is the root configuration model that combines all settings
    for deploying a customized AI conversational agent.
    """
    
    # Metadata
    client_id: str = Field(..., description="Unique client identifier")
    client_name: str = Field(..., description="Client display name")
    version: str = Field(default="1.0.0", description="Configuration version")
    
    # Core configurations
    language: LanguageConfig = Field(default_factory=LanguageConfig)
    voice: VoicePersonalityConfig = Field(default_factory=VoicePersonalityConfig)
    role: RoleConfig = Field(default_factory=RoleConfig)
    sector: SectorConfig = Field(default_factory=SectorConfig)
    
    # Flow and escalation
    conversation_flow: Optional[ConversationFlowConfig] = Field(default=None)
    escalation: EscalationConfig = Field(default_factory=EscalationConfig)
    
    # Mode settings
    enable_voice: bool = Field(default=True, description="Enable voice interaction")
    enable_text: bool = Field(default=True, description="Enable text interaction")
    
    # Additional settings
    custom_instructions: Optional[str] = Field(default=None, description="Custom system instructions")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="Additional metadata")
    
    class Config:
        use_enum_values = True
