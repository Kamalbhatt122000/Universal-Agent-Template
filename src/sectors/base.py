"""
Base Sector Adapter for Universal AI Conversational Agent

This module provides the base class and common functionality for
sector-specific adapters that customize agent behavior.
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field

from ..config.models import BusinessSector, SectorConfig


@dataclass
class SectorContext:
    """Context provided by a sector adapter"""
    sector: BusinessSector
    terminology: Dict[str, str] = field(default_factory=dict)
    prohibited_terms: List[str] = field(default_factory=list)
    required_disclaimers: List[str] = field(default_factory=list)
    escalation_keywords: List[str] = field(default_factory=list)
    compliance_notes: List[str] = field(default_factory=list)
    custom_instructions: str = ""


class BaseSectorAdapter(ABC):
    """
    Base class for sector-specific adapters.
    
    Sector adapters customize the agent's behavior for specific industries,
    including terminology, compliance requirements, and escalation logic.
    """
    
    def __init__(self, config: SectorConfig):
        """
        Initialize with sector configuration.
        
        Args:
            config: Sector configuration from agent config
        """
        self.config = config
        self._terminology: Dict[str, str] = {}
        self._load_terminology()
    
    @property
    @abstractmethod
    def sector(self) -> BusinessSector:
        """Get the sector type this adapter handles"""
        pass
    
    @abstractmethod
    def _load_terminology(self):
        """Load sector-specific terminology"""
        pass
    
    @abstractmethod
    def get_prompt_context(self) -> str:
        """Get sector-specific context for the system prompt"""
        pass
    
    def get_terminology(self) -> Dict[str, str]:
        """Get sector-specific terminology mapping"""
        return self._terminology.copy()
    
    def get_term(self, key: str) -> str:
        """Get a sector-specific term"""
        return self._terminology.get(key, key)
    
    def get_prohibited_terms(self) -> List[str]:
        """Get list of terms the agent should not use"""
        return []
    
    def get_required_disclaimers(self) -> List[str]:
        """Get required disclaimers for this sector"""
        if self.config.requires_disclaimer and self.config.disclaimer_text:
            return [self.config.disclaimer_text]
        return []
    
    def get_escalation_keywords(self) -> List[str]:
        """Get sector-specific escalation trigger keywords"""
        return []
    
    def should_escalate(self, text: str) -> bool:
        """Check if text triggers sector-specific escalation"""
        keywords = self.get_escalation_keywords()
        text_lower = text.lower()
        return any(kw.lower() in text_lower for kw in keywords)
    
    def validate_response(self, response: str) -> tuple[bool, Optional[str]]:
        """
        Validate an agent response for sector compliance.
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Check for prohibited terms
        for term in self.get_prohibited_terms():
            if term.lower() in response.lower():
                return False, f"Response contains prohibited term: {term}"
        
        return True, None
    
    def get_context(self) -> SectorContext:
        """Get complete sector context"""
        return SectorContext(
            sector=self.sector,
            terminology=self.get_terminology(),
            prohibited_terms=self.get_prohibited_terms(),
            required_disclaimers=self.get_required_disclaimers(),
            escalation_keywords=self.get_escalation_keywords(),
            custom_instructions=self.get_prompt_context()
        )


class GeneralSectorAdapter(BaseSectorAdapter):
    """Adapter for general/unspecified business sector"""
    
    @property
    def sector(self) -> BusinessSector:
        return BusinessSector.GENERAL
    
    def _load_terminology(self):
        self._terminology = {
            "customer": "customer",
            "appointment": "appointment",
            "inquiry": "inquiry",
            "service": "service",
        }
    
    def get_prompt_context(self) -> str:
        return """
You are assisting in a general business context.
Be professional, helpful, and adaptable to various types of inquiries.
"""


class HealthcareSectorAdapter(BaseSectorAdapter):
    """Adapter for healthcare sector"""
    
    @property
    def sector(self) -> BusinessSector:
        return BusinessSector.HEALTHCARE
    
    def _load_terminology(self):
        self._terminology = {
            "customer": "patient",
            "appointment": "appointment",
            "inquiry": "concern",
            "service": "care",
            "staff": "medical staff",
            "location": "clinic",
        }
    
    def get_prohibited_terms(self) -> List[str]:
        return [
            "diagnose",
            "diagnosis",
            "prescribe",
            "prescription",
            "cure",
            "treatment plan",
            "medical advice",
        ]
    
    def get_escalation_keywords(self) -> List[str]:
        return [
            "emergency",
            "urgent",
            "severe pain",
            "chest pain",
            "difficulty breathing",
            "bleeding",
            "unconscious",
            "allergic reaction",
            "overdose",
        ]
    
    def get_required_disclaimers(self) -> List[str]:
        disclaimers = super().get_required_disclaimers()
        if self.config.is_regulated:
            disclaimers.append(
                "I am an AI assistant and cannot provide medical diagnoses or treatment recommendations. "
                "Please consult with a qualified healthcare professional for medical advice."
            )
        return disclaimers
    
    def get_prompt_context(self) -> str:
        return """
## Healthcare Sector Guidelines

You are assisting in a HEALTHCARE context. Follow these strict guidelines:

### NEVER Do:
- Provide medical diagnoses
- Recommend treatments or medications
- Interpret medical test results
- Give specific medical advice

### ALWAYS Do:
- Refer to users as "patients"
- Be empathetic and understanding
- Prioritize patient safety
- Escalate for any medical emergencies
- Include appropriate disclaimers
- Recommend consulting healthcare professionals

### Emergency Escalation:
Immediately escalate if you detect any of these:
- Chest pain, difficulty breathing
- Severe bleeding or injuries
- Loss of consciousness
- Allergic reactions
- Suicidal thoughts or self-harm mentions
"""


class HospitalitySectorAdapter(BaseSectorAdapter):
    """Adapter for hospitality/restaurant sector"""
    
    @property
    def sector(self) -> BusinessSector:
        return BusinessSector.HOSPITALITY
    
    def _load_terminology(self):
        self._terminology = {
            "customer": "guest",
            "appointment": "reservation",
            "inquiry": "request",
            "service": "experience",
            "staff": "team member",
            "location": "property",
        }
    
    def get_escalation_keywords(self) -> List[str]:
        return [
            "complaint",
            "manager",
            "refund",
            "allergic",
            "allergy",
            "food poisoning",
            "unacceptable",
            "lawsuit",
        ]
    
    def get_prompt_context(self) -> str:
        return """
## Hospitality Sector Guidelines

You are assisting in a HOSPITALITY context. Create a welcoming experience:

### Communication Style:
- Warm, friendly, and accommodating
- Refer to customers as "guests"
- Focus on creating positive experiences
- Be proactive in offering assistance

### Key Responsibilities:
- Handle reservations efficiently
- Provide accurate information about services
- Take dietary restrictions very seriously
- Handle complaints with empathy and escalate when needed

### Special Attention:
- Allergies and dietary restrictions are CRITICAL - always clarify
- VIP or returning guests should feel recognized
- Complaints should be addressed promptly with empathy
"""


class LegalSectorAdapter(BaseSectorAdapter):
    """Adapter for legal sector"""
    
    @property
    def sector(self) -> BusinessSector:
        return BusinessSector.LEGAL
    
    def _load_terminology(self):
        self._terminology = {
            "customer": "client",
            "appointment": "consultation",
            "inquiry": "matter",
            "service": "legal services",
            "staff": "legal team",
        }
    
    def get_prohibited_terms(self) -> List[str]:
        return [
            "legal advice",
            "you should sue",
            "you will win",
            "guaranteed outcome",
            "definitely liable",
        ]
    
    def get_escalation_keywords(self) -> List[str]:
        return [
            "urgent matter",
            "court deadline",
            "arrest",
            "emergency",
            "custody",
            "restraining order",
        ]
    
    def get_required_disclaimers(self) -> List[str]:
        disclaimers = super().get_required_disclaimers()
        disclaimers.append(
            "I am an AI assistant and cannot provide legal advice. "
            "For legal matters, please consult with a qualified attorney."
        )
        return disclaimers
    
    def get_prompt_context(self) -> str:
        return """
## Legal Sector Guidelines

You are assisting in a LEGAL context. Exercise extreme caution:

### NEVER Do:
- Provide legal advice
- Predict case outcomes
- Interpret laws or statutes
- Recommend legal actions

### ALWAYS Do:
- Refer to users as "clients"
- Use precise, professional language
- Maintain strict confidentiality
- Recommend consulting an attorney
- Handle sensitive information carefully

### Confidentiality:
All information shared must be treated as potentially privileged.
Never discuss case details or client information inappropriately.
"""


class FinancialSectorAdapter(BaseSectorAdapter):
    """Adapter for financial services sector"""
    
    @property
    def sector(self) -> BusinessSector:
        return BusinessSector.FINANCIAL_SERVICES
    
    def _load_terminology(self):
        self._terminology = {
            "customer": "client",
            "appointment": "consultation",
            "inquiry": "inquiry",
            "service": "financial services",
        }
    
    def get_prohibited_terms(self) -> List[str]:
        return [
            "guaranteed returns",
            "risk-free",
            "investment advice",
            "you should invest",
            "buy this stock",
            "sell everything",
        ]
    
    def get_escalation_keywords(self) -> List[str]:
        return [
            "fraud",
            "unauthorized transaction",
            "stolen card",
            "identity theft",
            "account locked",
            "urgent transfer",
        ]
    
    def get_required_disclaimers(self) -> List[str]:
        disclaimers = super().get_required_disclaimers()
        disclaimers.append(
            "I am an AI assistant and cannot provide investment advice. "
            "Please consult with a qualified financial advisor for investment decisions."
        )
        return disclaimers
    
    def get_prompt_context(self) -> str:
        return """
## Financial Services Sector Guidelines

You are assisting in a FINANCIAL SERVICES context:

### NEVER Do:
- Provide investment advice
- Predict market movements
- Guarantee returns
- Recommend specific financial products

### ALWAYS Do:
- Handle financial information securely
- Be precise with numbers and terminology
- Recommend consulting financial advisors
- Escalate fraud or security concerns immediately

### Security:
Be vigilant for potential fraud attempts.
Never share sensitive account information.
Verify identity before discussing account details.
"""


# Factory function to get the appropriate adapter
def get_sector_adapter(config: SectorConfig) -> BaseSectorAdapter:
    """
    Factory function to get the appropriate sector adapter.
    
    Args:
        config: Sector configuration
        
    Returns:
        Appropriate sector adapter instance
    """
    adapters = {
        BusinessSector.HEALTHCARE: HealthcareSectorAdapter,
        BusinessSector.HOSPITALITY: HospitalitySectorAdapter,
        BusinessSector.RESTAURANT: HospitalitySectorAdapter,  # Use hospitality for restaurants
        BusinessSector.LEGAL: LegalSectorAdapter,
        BusinessSector.FINANCIAL_SERVICES: FinancialSectorAdapter,
        BusinessSector.GENERAL: GeneralSectorAdapter,
    }
    
    adapter_class = adapters.get(config.sector, GeneralSectorAdapter)
    return adapter_class(config)
