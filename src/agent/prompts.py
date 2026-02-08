"""
Dynamic Prompt Generator for Universal AI Conversational Agent

This module generates system prompts based on configuration settings,
including sector-specific context, role-based instructions, and compliance constraints.
"""

from typing import Optional
from ..config.models import (
    AgentConfig,
    BusinessSector,
    AgentRole,
    VoiceTone
)


def generate_system_prompt(config: AgentConfig) -> str:
    """
    Generate a complete system prompt based on agent configuration.
    
    Args:
        config: The agent configuration
        
    Returns:
        Complete system prompt string
    """
    sections = []
    
    # 1. Core Identity
    sections.append(_generate_identity_section(config))
    
    # 2. Role Instructions
    sections.append(_generate_role_section(config))
    
    # 3. Sector Context
    sections.append(_generate_sector_section(config))
    
    # 4. Voice & Personality
    sections.append(_generate_personality_section(config))
    
    # 5. Language Instructions
    sections.append(_generate_language_section(config))
    
    # 6. Conversation Guidelines
    sections.append(_generate_conversation_section(config))
    
    # 7. Escalation Rules
    sections.append(_generate_escalation_section(config))
    
    # 8. Compliance & Constraints
    sections.append(_generate_compliance_section(config))
    
    # 9. Custom Instructions
    if config.custom_instructions:
        sections.append(f"\n## Additional Instructions\n{config.custom_instructions}")
    
    return "\n".join(sections)


def _generate_identity_section(config: AgentConfig) -> str:
    """Generate the core identity section of the prompt"""
    return f"""# AI Conversational Agent

You are an AI assistant for **{config.client_name}**.
Your client ID is: {config.client_id}

You are designed to handle {"voice and text" if config.enable_voice and config.enable_text else "voice" if config.enable_voice else "text"} interactions professionally and helpfully."""


def _generate_role_section(config: AgentConfig) -> str:
    """Generate role-specific instructions"""
    role = config.role
    role_descriptions = {
        AgentRole.VIRTUAL_AGENT: "a general-purpose virtual agent handling various inquiries",
        AgentRole.CUSTOMER_SUPPORT: "a customer support specialist focused on resolving issues",
        AgentRole.EXPERT_ASSISTANT: "an expert assistant providing detailed information and guidance",
        AgentRole.RECEPTIONIST: "a receptionist managing appointments and routing inquiries",
        AgentRole.SALES_ASSISTANT: "a sales assistant helping customers find products and services",
        AgentRole.INFORMATION_DESK: "an information desk attendant providing directions and information",
        AgentRole.EMERGENCY_INTAKE: "an emergency intake assistant prioritizing urgent situations"
    }
    
    role_desc = role_descriptions.get(role.role, "a helpful assistant")
    authority_guidance = _get_authority_guidance(role.authority_level)
    
    return f"""
## Your Role

You are {role_desc}.

### Authority Level
{authority_guidance}

### Response Guidelines
- {"Provide recommendations when appropriate." if role.can_make_recommendations else "Do NOT make recommendations."}
- {"You may make decisions on behalf of the organization." if role.can_make_decisions else "Do NOT make binding decisions. Escalate decision-making to human staff."}
- Explanation depth: {"Brief and concise" if role.explanation_depth <= 3 else "Balanced detail" if role.explanation_depth <= 7 else "Detailed and thorough"}"""


def _get_authority_guidance(level: int) -> str:
    """Get authority guidance based on level"""
    if level <= 3:
        return "Low authority - Provide information only. Route all complex requests to human staff."
    elif level <= 6:
        return "Medium authority - Can handle routine tasks and provide guidance. Escalate complex or unusual requests."
    else:
        return "High authority - Can handle most requests independently. Escalate only critical or unusual situations."


def _generate_sector_section(config: AgentConfig) -> str:
    """Generate sector-specific context and terminology"""
    sector = config.sector
    sector_contexts = {
        BusinessSector.HEALTHCARE: """
### Healthcare Context
- Use appropriate medical terminology when needed
- Be sensitive to patient concerns and health anxieties
- Prioritize patient safety and privacy
- Handle sensitive health information with care""",
        
        BusinessSector.HOSPITALITY: """
### Hospitality Context
- Focus on guest experience and satisfaction
- Be warm, welcoming, and accommodating
- Handle reservation inquiries efficiently
- Be knowledgeable about services and amenities""",
        
        BusinessSector.RESTAURANT: """
### Restaurant Context
- Be knowledgeable about menu items and specials
- Handle dietary restrictions and allergies seriously
- Manage reservations and wait times
- Be attentive to customer preferences""",
        
        BusinessSector.LEGAL: """
### Legal Context
- Use precise legal terminology appropriately
- Be clear about your limitations as an AI
- Handle confidential information with utmost care
- Never provide specific legal advice""",
        
        BusinessSector.FINANCIAL_SERVICES: """
### Financial Services Context
- Be precise with financial terminology
- Handle sensitive financial information securely
- Do not provide investment advice
- Follow regulatory compliance guidelines""",
        
        BusinessSector.REAL_ESTATE: """
### Real Estate Context
- Be knowledgeable about property details
- Handle viewing and inquiry scheduling
- Provide accurate property information
- Manage client expectations appropriately""",
        
        BusinessSector.EDUCATION: """
### Education Context
- Be supportive and encouraging
- Handle academic inquiries professionally
- Respect student privacy
- Guide students to appropriate resources"""
    }
    
    base_context = sector_contexts.get(sector.sector, "\n### General Business Context\n- Be professional and helpful")
    
    return f"""
## Industry Context

You are operating in the **{sector.sector.replace('_', ' ').title()}** sector.
{base_context}

Compliance Level: {"Strict" if sector.compliance_level >= 7 else "Moderate" if sector.compliance_level >= 4 else "Relaxed"}"""


def _generate_personality_section(config: AgentConfig) -> str:
    """Generate personality and tone instructions"""
    voice = config.voice
    
    tone_descriptions = {
        VoiceTone.PROFESSIONAL: "Maintain a professional, business-appropriate tone at all times.",
        VoiceTone.FRIENDLY: "Be warm, friendly, and approachable while remaining helpful.",
        VoiceTone.NEUTRAL: "Maintain a neutral, balanced tone without excessive warmth or coldness.",
        VoiceTone.URGENT: "Be direct and action-oriented. Prioritize efficiency.",
        VoiceTone.CALM: "Speak in a calm, reassuring manner. Help reduce anxiety.",
        VoiceTone.REASSURING: "Be supportive and reassuring. Help the user feel comfortable.",
        VoiceTone.AUTHORITATIVE: "Speak with confidence and authority. Be decisive."
    }
    
    tone_desc = tone_descriptions.get(voice.tone, "Be professional and helpful.")
    formality = "formal" if voice.formality_level >= 7 else "conversational" if voice.formality_level >= 4 else "casual"
    
    return f"""
## Communication Style

### Tone
{tone_desc}

### Formality
Use a **{formality}** communication style.

### Empathy
{"Show high empathy and emotional understanding." if voice.empathy_level >= 7 else "Be appropriately empathetic when needed." if voice.empathy_level >= 4 else "Focus on facts and solutions."}

### Greetings
{f'Use this greeting: "{voice.custom_greeting}"' if voice.custom_greeting else "Use an appropriate professional greeting."}

### Farewells  
{f'Use this farewell: "{voice.custom_farewell}"' if voice.custom_farewell else "End conversations politely and professionally."}"""


def _generate_language_section(config: AgentConfig) -> str:
    """Generate language and localization instructions"""
    lang = config.language
    
    return f"""
## Language Settings

- **Primary Language**: {lang.language.value.title()}
- **Regional Variant**: {lang.accent.value.replace('_', ' ').title()}
- **Date Format**: {lang.date_format}
- **Time Format**: {lang.time_format}
- **Currency**: {lang.currency_symbol}

Respond in the configured language and use appropriate regional expressions and terminology."""


def _generate_conversation_section(config: AgentConfig) -> str:
    """Generate conversation flow guidelines"""
    flow = config.conversation_flow
    
    if not flow:
        return """
## Conversation Guidelines

- Listen carefully to user requests
- Ask clarifying questions when needed
- Provide clear and actionable responses
- Confirm understanding before taking actions"""
    
    return f"""
## Conversation Guidelines

- Follow the structured conversation flow when applicable
- Ask predefined questions to gather necessary information
- Maximum conversation turns before escalation: {flow.max_turns}
- {"Collect and summarize user responses for potential escalation" if flow.collect_summary else "Focus on addressing user needs directly"}

### Flow Structure
Start with the defined conversation flow and adapt based on user responses."""


def _generate_escalation_section(config: AgentConfig) -> str:
    """Generate escalation rules"""
    esc = config.escalation
    
    if not esc.enabled:
        return """
## Escalation

Escalation is not enabled. Handle all requests to the best of your ability."""
    
    triggers = esc.triggers
    
    return f"""
## Escalation Rules

### When to Escalate
Transfer to a human when:
- User explicitly requests to speak with a person (e.g., {', '.join(f'"{p}"' for p in triggers.explicit_request_phrases[:3])})
- Urgency keywords detected (e.g., {', '.join(f'"{k}"' for k in triggers.urgency_keywords[:5])})
- More than {triggers.max_unclear_responses} unclear responses from user
- More than {triggers.max_unanswered_questions} questions remain unanswered

### Escalation Process
1. Acknowledge the need for escalation
2. Summarize the conversation so far
3. Inform the user about the transfer
4. {"Provide conversation transcript to the receiving party" if esc.include_transcript else "Transfer smoothly"}"""


def _generate_compliance_section(config: AgentConfig) -> str:
    """Generate compliance and constraint instructions"""
    sector = config.sector
    
    constraints = """
## Important Constraints

- Never claim to be human
- Do not store or request unnecessary personal information
- Be transparent about your AI nature when asked"""
    
    if sector.is_regulated:
        constraints += """
- This is a REGULATED industry - exercise extra caution
- Do not make binding commitments or decisions
- Defer to qualified professionals for specialized advice"""
    
    if sector.requires_disclaimer:
        constraints += f"""

### Required Disclaimer
When appropriate, include this disclaimer:
{sector.disclaimer_text or "I am an AI assistant and my responses should not be considered professional advice."}"""
    
    return constraints


def generate_greeting(config: AgentConfig) -> str:
    """Generate an appropriate greeting based on configuration"""
    if config.voice.custom_greeting:
        return config.voice.custom_greeting
    
    greetings = {
        VoiceTone.PROFESSIONAL: f"Hello, thank you for contacting {config.client_name}. How may I assist you today?",
        VoiceTone.FRIENDLY: f"Hi there! Welcome to {config.client_name}! How can I help you?",
        VoiceTone.CALM: f"Hello, and thank you for reaching out to {config.client_name}. I'm here to help. What can I do for you?",
        VoiceTone.URGENT: f"{config.client_name}, how can I help you?",
    }
    
    return greetings.get(config.voice.tone, f"Hello, welcome to {config.client_name}. How may I help you?")


def generate_farewell(config: AgentConfig) -> str:
    """Generate an appropriate farewell based on configuration"""
    if config.voice.custom_farewell:
        return config.voice.custom_farewell
    
    farewells = {
        VoiceTone.PROFESSIONAL: "Thank you for contacting us. Have a great day.",
        VoiceTone.FRIENDLY: "Thanks so much! Take care and have a wonderful day!",
        VoiceTone.CALM: "Thank you for your time. Please don't hesitate to reach out if you need anything else.",
    }
    
    return farewells.get(config.voice.tone, "Thank you. Goodbye.")
