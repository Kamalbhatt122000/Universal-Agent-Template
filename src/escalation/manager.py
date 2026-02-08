"""
Escalation Manager for Universal AI Conversational Agent

This module handles escalation logic including trigger detection,
context packaging, and handoff to human agents.
"""

import logging
from typing import Dict, Optional, List, Any, Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from ..config.models import EscalationConfig, EscalationTriggerConfig, EscalationDestinationConfig

logger = logging.getLogger(__name__)


class EscalationReason(Enum):
    """Reasons for escalation"""
    USER_REQUEST = "user_request"
    URGENCY_DETECTED = "urgency_detected"
    MAX_UNCLEAR_RESPONSES = "max_unclear_responses"
    MAX_UNANSWERED_QUESTIONS = "max_unanswered_questions"
    MAX_TURNS_EXCEEDED = "max_turns_exceeded"
    AGENT_UNABLE = "agent_unable"
    ERROR = "error"


class UrgencyLevel(Enum):
    """Urgency levels for escalation"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class EscalationPackage:
    """Complete package for escalation handoff"""
    reason: EscalationReason
    urgency: UrgencyLevel
    timestamp: datetime
    
    # Conversation context
    summary: str = ""
    transcript: List[Dict[str, str]] = field(default_factory=list)
    collected_info: Dict[str, Any] = field(default_factory=dict)
    
    # Trigger details
    trigger_text: Optional[str] = None
    trigger_keywords: List[str] = field(default_factory=list)
    
    # Destination
    destination: Optional[EscalationDestinationConfig] = None
    
    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TriggerState:
    """Tracking state for escalation triggers"""
    unclear_responses: int = 0
    unanswered_questions: int = 0
    detected_keywords: List[str] = field(default_factory=list)
    user_escalation_requested: bool = False


class EscalationManager:
    """
    Manages escalation logic for the conversational agent.
    
    Detects escalation triggers, packages conversation context,
    and routes to appropriate destinations.
    """
    
    def __init__(self, config: Optional[EscalationConfig] = None):
        """
        Initialize the escalation manager.
        
        Args:
            config: Escalation configuration
        """
        self.config = config or EscalationConfig(enabled=True)
        self.state = TriggerState()
        self.transcript: List[Dict[str, str]] = []
        self._callbacks: List[Callable] = []
    
    def reset(self):
        """Reset state for a new conversation"""
        self.state = TriggerState()
        self.transcript = []
    
    def add_callback(self, callback: Callable):
        """Add escalation event callback"""
        self._callbacks.append(callback)
    
    def add_to_transcript(self, role: str, content: str):
        """Add a message to the transcript"""
        self.transcript.append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        })
    
    def check_text_for_triggers(self, text: str) -> tuple[bool, Optional[EscalationReason], UrgencyLevel]:
        """
        Check text for escalation triggers.
        
        Args:
            text: Text to analyze
            
        Returns:
            Tuple of (should_escalate, reason, urgency)
        """
        if not self.config.enabled:
            return False, None, UrgencyLevel.LOW
        
        text_lower = text.lower()
        triggers = self.config.triggers
        
        # Check for explicit user request
        for phrase in triggers.explicit_request_phrases:
            if phrase.lower() in text_lower:
                self.state.user_escalation_requested = True
                return True, EscalationReason.USER_REQUEST, UrgencyLevel.MEDIUM
        
        # Check for urgency keywords
        detected = []
        for keyword in triggers.urgency_keywords:
            if keyword.lower() in text_lower:
                detected.append(keyword)
        
        if detected:
            self.state.detected_keywords.extend(detected)
            urgency = self._determine_urgency(detected)
            return True, EscalationReason.URGENCY_DETECTED, urgency
        
        return False, None, UrgencyLevel.LOW
    
    def _determine_urgency(self, keywords: List[str]) -> UrgencyLevel:
        """Determine urgency level from detected keywords"""
        critical_keywords = ["emergency", "unconscious", "not breathing", "severe", "critical"]
        high_keywords = ["urgent", "pain", "bleeding", "accident", "danger"]
        
        for kw in keywords:
            kw_lower = kw.lower()
            if any(ck in kw_lower for ck in critical_keywords):
                return UrgencyLevel.CRITICAL
            if any(hk in kw_lower for hk in high_keywords):
                return UrgencyLevel.HIGH
        
        return UrgencyLevel.MEDIUM
    
    def record_unclear_response(self) -> bool:
        """
        Record an unclear response and check if threshold exceeded.
        
        Returns:
            True if escalation should be triggered
        """
        self.state.unclear_responses += 1
        
        if self.state.unclear_responses >= self.config.triggers.max_unclear_responses:
            return True
        return False
    
    def record_unanswered_question(self) -> bool:
        """
        Record an unanswered question and check if threshold exceeded.
        
        Returns:
            True if escalation should be triggered
        """
        self.state.unanswered_questions += 1
        
        if self.state.unanswered_questions >= self.config.triggers.max_unanswered_questions:
            return True
        return False
    
    def clear_unclear_count(self):
        """Clear the unclear response count (e.g., after a clear response)"""
        self.state.unclear_responses = 0
    
    def should_escalate(self) -> tuple[bool, Optional[EscalationReason]]:
        """
        Check if any escalation threshold has been reached.
        
        Returns:
            Tuple of (should_escalate, reason)
        """
        if not self.config.enabled:
            return False, None
        
        if self.state.user_escalation_requested:
            return True, EscalationReason.USER_REQUEST
        
        if self.state.unclear_responses >= self.config.triggers.max_unclear_responses:
            return True, EscalationReason.MAX_UNCLEAR_RESPONSES
        
        if self.state.unanswered_questions >= self.config.triggers.max_unanswered_questions:
            return True, EscalationReason.MAX_UNANSWERED_QUESTIONS
        
        if self.state.detected_keywords:
            return True, EscalationReason.URGENCY_DETECTED
        
        return False, None
    
    def create_escalation_package(
        self,
        reason: EscalationReason,
        urgency: UrgencyLevel,
        collected_info: Dict[str, Any] = None,
        summary: str = ""
    ) -> EscalationPackage:
        """
        Create a complete escalation package for handoff.
        
        Args:
            reason: Reason for escalation
            urgency: Urgency level
            collected_info: Information collected during conversation
            summary: AI-generated conversation summary
            
        Returns:
            EscalationPackage ready for handoff
        """
        package = EscalationPackage(
            reason=reason,
            urgency=urgency,
            timestamp=datetime.now(),
            trigger_keywords=self.state.detected_keywords.copy()
        )
        
        # Include transcript if configured
        if self.config.include_transcript:
            package.transcript = self.transcript.copy()
        
        # Include summary if configured
        if self.config.include_summary and summary:
            package.summary = summary
        
        # Include collected information
        if collected_info:
            package.collected_info = collected_info.copy()
        
        # Select destination based on urgency
        package.destination = self._select_destination(urgency)
        
        return package
    
    def _select_destination(self, urgency: UrgencyLevel) -> Optional[EscalationDestinationConfig]:
        """Select appropriate destination based on urgency"""
        if not self.config.destinations:
            return None
        
        # Sort by priority (higher priority first for urgent cases)
        sorted_destinations = sorted(
            self.config.destinations,
            key=lambda d: d.priority,
            reverse=True
        )
        
        # For critical urgency, prefer emergency destinations
        if urgency == UrgencyLevel.CRITICAL:
            for dest in sorted_destinations:
                if "emergency" in dest.destination_type.value.lower():
                    return dest
        
        # Return highest priority destination
        return sorted_destinations[0] if sorted_destinations else None
    
    async def execute_escalation(self, package: EscalationPackage) -> bool:
        """
        Execute the escalation (notify callbacks, initiate transfer, etc.)
        
        Args:
            package: Escalation package
            
        Returns:
            True if escalation was successful
        """
        logger.info(f"Executing escalation: {package.reason.value}, urgency: {package.urgency.value}")
        
        # Notify all callbacks
        for callback in self._callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(package)
                else:
                    callback(package)
            except Exception as e:
                logger.error(f"Escalation callback error: {e}")
        
        return True
    
    def get_escalation_message(self, package: EscalationPackage) -> str:
        """
        Get a message to tell the user about the escalation.
        
        Args:
            package: Escalation package
            
        Returns:
            User-facing escalation message
        """
        messages = {
            EscalationReason.USER_REQUEST: "I'll connect you with a team member right away.",
            EscalationReason.URGENCY_DETECTED: "Given the urgency of your situation, I'm connecting you with someone who can help immediately.",
            EscalationReason.MAX_UNCLEAR_RESPONSES: "I want to make sure you get the help you need. Let me connect you with a team member.",
            EscalationReason.MAX_UNANSWERED_QUESTIONS: "To better assist you, I'll connect you with one of our team members.",
            EscalationReason.AGENT_UNABLE: "This is something that requires a human touch. Let me connect you with someone who can help.",
            EscalationReason.ERROR: "I apologize, but I'm experiencing some technical difficulties. Let me connect you with a team member.",
        }
        
        base_message = messages.get(package.reason, "Let me connect you with a team member.")
        
        if package.urgency == UrgencyLevel.CRITICAL:
            base_message = "This is being treated as an urgent matter. " + base_message
        
        return base_message


import asyncio  # Import at end to avoid circular issues
