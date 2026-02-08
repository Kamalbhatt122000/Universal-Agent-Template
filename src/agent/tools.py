"""
Agent Tools for Universal AI Conversational Agent

This module defines the function tools available to the AI agent,
including escalation handling, flow control, and context retrieval.
"""

import logging
from typing import Optional
from livekit.agents import function_tool, RunContext

logger = logging.getLogger(__name__)


class AgentTools:
    """
    Tools available to the AI agent during conversations.
    
    These tools enable the agent to perform actions like escalation,
    flow control, and context management.
    """
    
    def __init__(self, context: Optional[dict] = None):
        """
        Initialize agent tools with optional context.
        
        Args:
            context: Shared context dictionary for storing conversation state
        """
        self.context = context or {}
        self._escalation_callback = None
        self._flow_callback = None
    
    def set_escalation_callback(self, callback):
        """Set callback for escalation events"""
        self._escalation_callback = callback
    
    def set_flow_callback(self, callback):
        """Set callback for flow control events"""
        self._flow_callback = callback
    
    def get_all_tools(self) -> list:
        """Get all callable tools as a list"""
        return [
            escalate_to_human,
            store_context,
            get_context,
            get_conversation_summary,
            complete_step,
            end_conversation,
        ]
    
    def reset_context(self):
        """Reset context for a new conversation"""
        self.context.clear()


# Shared context for tools
_shared_context: dict = {}
_escalation_callback = None


def set_shared_context(context: dict):
    """Set shared context for all tools"""
    global _shared_context
    _shared_context = context


def set_escalation_callback(callback):
    """Set escalation callback"""
    global _escalation_callback
    _escalation_callback = callback


@function_tool(
    description="Escalate the conversation to a human agent. Use this when the user explicitly requests a human, expresses urgent concerns, or when you cannot adequately handle their request."
)
async def escalate_to_human(
    reason: str,
    urgency: str = "medium",
    summary: str = ""
) -> str:
    """Escalate the conversation to a human agent"""
    logger.info(f"Escalation triggered - Reason: {reason}, Urgency: {urgency}")
    
    escalation_info = {
        "reason": reason,
        "urgency": urgency,
        "summary": summary,
        "context": _shared_context.copy()
    }
    
    if _escalation_callback:
        await _escalation_callback(escalation_info)
    
    _shared_context["escalated"] = True
    _shared_context["escalation_reason"] = reason
    
    return f"Escalation initiated. Reason: {reason}. A human agent will assist shortly."


@function_tool(
    description="Store important information from the conversation for later reference or escalation handoff."
)
async def store_context(
    key: str,
    value: str
) -> str:
    """Store context information"""
    _shared_context[key] = value
    logger.debug(f"Stored context: {key} = {value}")
    return f"Noted: {key}"


@function_tool(
    description="Retrieve previously stored information from the conversation."
)
async def get_context(
    key: str
) -> str:
    """Retrieve context information"""
    value = _shared_context.get(key, None)
    if value:
        return f"{key}: {value}"
    return f"No information stored for '{key}'"


@function_tool(
    description="Get a summary of all information collected during the conversation."
)
async def get_conversation_summary() -> str:
    """Get summary of collected information"""
    if not _shared_context:
        return "No information has been collected yet."
    
    # Filter out internal keys
    user_context = {k: v for k, v in _shared_context.items() 
                   if not k.startswith("_") and k not in ["escalated", "escalation_reason"]}
    
    if not user_context:
        return "No user information has been collected yet."
    
    summary_parts = [f"- {k}: {v}" for k, v in user_context.items()]
    return "Information collected:\n" + "\n".join(summary_parts)


@function_tool(
    description="Mark the current question or step as complete and move to the next step in the conversation flow."
)
async def complete_step(
    step_id: str,
    user_response: str = ""
) -> str:
    """Mark a conversation step as complete"""
    logger.debug(f"Step completed: {step_id}")
    _shared_context[f"_step_{step_id}"] = user_response
    return f"Step {step_id} completed."


@function_tool(
    description="Mark that the conversation should end after your next response."
)
async def end_conversation(
    reason: str = "completed"
) -> str:
    """Signal that the conversation should end"""
    logger.info(f"Conversation ending: {reason}")
    _shared_context["_conversation_ended"] = True
    _shared_context["_end_reason"] = reason
    return f"Conversation will end after farewell. Reason: {reason}"
