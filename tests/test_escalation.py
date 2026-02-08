"""
Tests for Escalation Manager
"""

import pytest
from datetime import datetime

from src.escalation.manager import (
    EscalationManager,
    EscalationReason,
    UrgencyLevel,
    EscalationPackage,
)
from src.config.models import (
    EscalationConfig,
    EscalationTriggerConfig,
    EscalationDestinationConfig,
    EscalationDestination,
)


class TestEscalationManager:
    """Tests for EscalationManager class"""
    
    @pytest.fixture
    def default_config(self):
        """Create default escalation config"""
        return EscalationConfig(
            enabled=True,
            triggers=EscalationTriggerConfig(
                max_unclear_responses=3,
                max_unanswered_questions=2,
                urgency_keywords=["emergency", "urgent", "help"],
                explicit_request_phrases=["speak to human", "real person"]
            ),
            destinations=[
                EscalationDestinationConfig(
                    destination_type=EscalationDestination.CALL_CENTER,
                    value="+1-555-0100",
                    priority=1
                ),
                EscalationDestinationConfig(
                    destination_type=EscalationDestination.EMERGENCY_LINE,
                    value="+1-555-0911",
                    priority=10
                )
            ]
        )
    
    @pytest.fixture
    def manager(self, default_config):
        """Create escalation manager with default config"""
        return EscalationManager(default_config)
    
    def test_init(self, manager):
        """Test manager initialization"""
        assert manager.config.enabled == True
        assert manager.state.unclear_responses == 0
    
    def test_reset(self, manager):
        """Test state reset"""
        manager.state.unclear_responses = 5
        manager.state.detected_keywords = ["test"]
        manager.reset()
        
        assert manager.state.unclear_responses == 0
        assert manager.state.detected_keywords == []
    
    def test_detect_user_request(self, manager):
        """Test detection of explicit user request"""
        should_escalate, reason, urgency = manager.check_text_for_triggers(
            "I want to speak to human please"
        )
        
        assert should_escalate == True
        assert reason == EscalationReason.USER_REQUEST
    
    def test_detect_urgency_keywords(self, manager):
        """Test detection of urgency keywords"""
        should_escalate, reason, urgency = manager.check_text_for_triggers(
            "This is an emergency situation"
        )
        
        assert should_escalate == True
        assert reason == EscalationReason.URGENCY_DETECTED
        assert "emergency" in manager.state.detected_keywords
    
    def test_no_trigger_normal_text(self, manager):
        """Test no escalation for normal text"""
        should_escalate, reason, urgency = manager.check_text_for_triggers(
            "I would like to schedule an appointment please"
        )
        
        assert should_escalate == False
        assert reason is None
    
    def test_unclear_response_threshold(self, manager):
        """Test unclear response threshold"""
        # First two should not trigger
        assert manager.record_unclear_response() == False
        assert manager.record_unclear_response() == False
        
        # Third should trigger
        assert manager.record_unclear_response() == True
    
    def test_unanswered_question_threshold(self, manager):
        """Test unanswered question threshold"""
        assert manager.record_unanswered_question() == False
        assert manager.record_unanswered_question() == True
    
    def test_clear_unclear_count(self, manager):
        """Test clearing unclear count"""
        manager.record_unclear_response()
        manager.record_unclear_response()
        manager.clear_unclear_count()
        
        assert manager.state.unclear_responses == 0
    
    def test_should_escalate(self, manager):
        """Test should_escalate check"""
        should, reason = manager.should_escalate()
        assert should == False
        
        manager.state.user_escalation_requested = True
        should, reason = manager.should_escalate()
        assert should == True
        assert reason == EscalationReason.USER_REQUEST
    
    def test_create_escalation_package(self, manager):
        """Test creating escalation package"""
        manager.add_to_transcript("user", "Hello")
        manager.add_to_transcript("assistant", "Hi there")
        
        package = manager.create_escalation_package(
            reason=EscalationReason.USER_REQUEST,
            urgency=UrgencyLevel.MEDIUM,
            collected_info={"name": "John"},
            summary="User requested human assistance"
        )
        
        assert package.reason == EscalationReason.USER_REQUEST
        assert package.urgency == UrgencyLevel.MEDIUM
        assert len(package.transcript) == 2
        assert package.collected_info["name"] == "John"
    
    def test_destination_selection_critical(self, manager):
        """Test destination selection for critical urgency"""
        package = manager.create_escalation_package(
            reason=EscalationReason.URGENCY_DETECTED,
            urgency=UrgencyLevel.CRITICAL
        )
        
        # Should select emergency line for critical
        assert package.destination is not None
        assert package.destination.destination_type == EscalationDestination.EMERGENCY_LINE
    
    def test_escalation_message(self, manager):
        """Test escalation message generation"""
        package = EscalationPackage(
            reason=EscalationReason.USER_REQUEST,
            urgency=UrgencyLevel.MEDIUM,
            timestamp=datetime.now()
        )
        
        message = manager.get_escalation_message(package)
        assert "connect" in message.lower()
    
    def test_disabled_escalation(self):
        """Test behavior when escalation is disabled"""
        config = EscalationConfig(enabled=False)
        manager = EscalationManager(config)
        
        should, reason, urgency = manager.check_text_for_triggers("emergency help")
        assert should == False


class TestUrgencyLevel:
    """Tests for urgency level determination"""
    
    def test_critical_keywords(self):
        """Test critical urgency detection"""
        config = EscalationConfig(
            triggers=EscalationTriggerConfig(
                urgency_keywords=["emergency", "critical", "unconscious"]
            )
        )
        manager = EscalationManager(config)
        
        should, reason, urgency = manager.check_text_for_triggers(
            "The patient is unconscious"
        )
        
        assert urgency == UrgencyLevel.CRITICAL
    
    def test_high_keywords(self):
        """Test high urgency detection"""
        config = EscalationConfig(
            triggers=EscalationTriggerConfig(
                urgency_keywords=["urgent", "pain", "bleeding"]
            )
        )
        manager = EscalationManager(config)
        
        should, reason, urgency = manager.check_text_for_triggers(
            "I have severe pain"
        )
        
        assert urgency == UrgencyLevel.HIGH
