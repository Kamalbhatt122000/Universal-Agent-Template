"""
Conversation Flow Engine for Universal AI Conversational Agent

This module manages structured conversation flows with predefined questions,
conditional branching, response validation, and context collection.
"""

import logging
from typing import Dict, Optional, Any, List, Callable
from dataclasses import dataclass, field
from enum import Enum
import re

from ..config.models import ConversationFlowConfig, FlowNodeConfig, QuestionConfig, QuestionType

logger = logging.getLogger(__name__)


class NodeStatus(Enum):
    """Status of a flow node"""
    PENDING = "pending"
    ACTIVE = "active"
    COMPLETED = "completed"
    SKIPPED = "skipped"


@dataclass
class NodeResult:
    """Result of processing a flow node"""
    node_id: str
    status: NodeStatus
    response: Optional[str] = None
    next_node: Optional[str] = None
    should_escalate: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class FlowState:
    """Current state of the conversation flow"""
    current_node: Optional[str] = None
    completed_nodes: List[str] = field(default_factory=list)
    responses: Dict[str, str] = field(default_factory=dict)
    retry_counts: Dict[str, int] = field(default_factory=dict)
    started: bool = False
    completed: bool = False
    escalated: bool = False


class ConversationFlowEngine:
    """
    Manages structured conversation flows.
    
    Handles predefined questions, conditional branching, response validation,
    and context collection for escalation handoff.
    """
    
    def __init__(self, config: Optional[ConversationFlowConfig] = None):
        """
        Initialize the flow engine.
        
        Args:
            config: Conversation flow configuration
        """
        self.config = config
        self.state = FlowState()
        self._validation_callbacks: Dict[str, Callable] = {}
    
    def reset(self):
        """Reset the flow state for a new conversation"""
        self.state = FlowState()
    
    def start(self) -> Optional[FlowNodeConfig]:
        """
        Start the conversation flow.
        
        Returns:
            The first node to process, or None if no flow defined
        """
        if not self.config:
            return None
        
        self.state.started = True
        self.state.current_node = self.config.start_node
        
        return self.get_current_node()
    
    def get_current_node(self) -> Optional[FlowNodeConfig]:
        """Get the current flow node"""
        if not self.config or not self.state.current_node:
            return None
        
        nodes = self.config.nodes
        if isinstance(nodes, dict):
            return nodes.get(self.state.current_node)
        
        return None
    
    def process_response(self, response: str) -> NodeResult:
        """
        Process a user response for the current node.
        
        Args:
            response: User's response text
            
        Returns:
            NodeResult with processing outcome
        """
        current = self.get_current_node()
        if not current:
            return NodeResult(
                node_id="unknown",
                status=NodeStatus.COMPLETED,
                next_node=None
            )
        
        node_id = current.id
        
        # Validate response if question node
        if current.node_type == "question" and current.question:
            is_valid, error = self._validate_response(current.question, response)
            
            if not is_valid:
                # Track retries
                retries = self.state.retry_counts.get(node_id, 0)
                max_retries = current.question.max_retries
                
                if retries >= max_retries:
                    logger.warning(f"Max retries reached for node {node_id}")
                    return NodeResult(
                        node_id=node_id,
                        status=NodeStatus.COMPLETED,
                        response=response,
                        should_escalate=True,
                        metadata={"reason": "max_retries", "error": error}
                    )
                
                self.state.retry_counts[node_id] = retries + 1
                return NodeResult(
                    node_id=node_id,
                    status=NodeStatus.ACTIVE,
                    response=response,
                    metadata={"needs_clarification": True, "error": error}
                )
        
        # Store response
        self.state.responses[node_id] = response
        self.state.completed_nodes.append(node_id)
        
        # Determine next node
        next_node = self._determine_next_node(current, response)
        
        # Check if escalation node
        if current.node_type == "escalate":
            self.state.escalated = True
            return NodeResult(
                node_id=node_id,
                status=NodeStatus.COMPLETED,
                response=response,
                should_escalate=True,
                metadata={"content": current.content}
            )
        
        # Update current node
        self.state.current_node = next_node
        
        # Check if flow completed
        if not next_node:
            self.state.completed = True
        
        return NodeResult(
            node_id=node_id,
            status=NodeStatus.COMPLETED,
            response=response,
            next_node=next_node
        )
    
    def _validate_response(self, question: QuestionConfig, response: str) -> tuple[bool, Optional[str]]:
        """Validate a response against question requirements"""
        # Check if required
        if question.required and not response.strip():
            return False, "A response is required."
        
        # Check regex pattern
        if question.validation_regex:
            pattern = re.compile(question.validation_regex, re.IGNORECASE)
            if not pattern.match(response):
                return False, "The response format is not valid."
        
        # Check choice options
        if question.question_type in [QuestionType.SINGLE_CHOICE, QuestionType.YES_NO]:
            if question.options:
                response_lower = response.lower().strip()
                valid_options = [opt.lower() for opt in question.options]
                
                # Check if response matches any option
                if not any(opt in response_lower or response_lower in opt for opt in valid_options):
                    return False, f"Please choose from: {', '.join(question.options)}"
        
        # Custom validation callback
        if question.id in self._validation_callbacks:
            callback = self._validation_callbacks[question.id]
            return callback(response)
        
        return True, None
    
    def _determine_next_node(self, node: FlowNodeConfig, response: str) -> Optional[str]:
        """Determine the next node based on conditions"""
        # Check conditional transitions first
        if node.conditions:
            response_lower = response.lower().strip()
            
            for condition, next_node_id in node.conditions.items():
                if condition.lower() in response_lower or response_lower in condition.lower():
                    return next_node_id
        
        # Check question follow-up conditions
        if node.question and node.question.follow_up_conditions:
            response_lower = response.lower().strip()
            
            for pattern, next_node_id in node.question.follow_up_conditions.items():
                if pattern.lower() in response_lower:
                    return next_node_id
        
        # Default next node
        return node.next_node
    
    def get_node_content(self, node: FlowNodeConfig) -> str:
        """Get the content/question text for a node"""
        if node.content:
            return node.content
        
        if node.question:
            return node.question.text
        
        return ""
    
    def get_summary(self) -> str:
        """Get a summary of collected responses"""
        if not self.state.responses:
            return "No information collected."
        
        summary_parts = []
        for node_id, response in self.state.responses.items():
            # Try to get a nice label
            node = self.config.nodes.get(node_id) if self.config else None
            if node and node.question:
                label = node.question.id or node_id
            else:
                label = node_id
            
            summary_parts.append(f"- {label}: {response}")
        
        return "Information collected:\n" + "\n".join(summary_parts)
    
    def get_responses(self) -> Dict[str, str]:
        """Get all collected responses"""
        return self.state.responses.copy()
    
    def is_complete(self) -> bool:
        """Check if flow is complete"""
        return self.state.completed
    
    def is_escalated(self) -> bool:
        """Check if escalation was triggered"""
        return self.state.escalated
    
    def get_turn_count(self) -> int:
        """Get the number of completed turns"""
        return len(self.state.completed_nodes)
    
    def should_force_escalate(self) -> bool:
        """Check if max turns exceeded"""
        if not self.config:
            return False
        return self.get_turn_count() >= self.config.max_turns
    
    def register_validation_callback(self, question_id: str, callback: Callable):
        """Register a custom validation callback for a question"""
        self._validation_callbacks[question_id] = callback
    
    def skip_to_node(self, node_id: str) -> bool:
        """Skip directly to a specific node"""
        if not self.config or node_id not in self.config.nodes:
            return False
        
        self.state.current_node = node_id
        return True
    
    def get_flow_instructions(self) -> str:
        """
        Get instructions for the LLM about the conversation flow.
        
        Returns:
            Instructions string to include in the system prompt
        """
        if not self.config:
            return ""
        
        instructions = ["Follow this conversation flow:"]
        
        # Describe the flow briefly
        if self.config.start_node:
            start_node = self.config.nodes.get(self.config.start_node)
            if start_node:
                instructions.append(f"\n1. Start with: {self.get_node_content(start_node)}")
        
        instructions.append(f"\n- Maximum turns: {self.config.max_turns}")
        
        if self.config.collect_summary:
            instructions.append("- Collect and summarize information for potential escalation")
        
        return "\n".join(instructions)
