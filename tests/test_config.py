"""
Tests for Configuration System
"""

import pytest
from src.config.models import (
    AgentConfig,
    LanguageConfig,
    VoicePersonalityConfig,
    RoleConfig,
    SectorConfig,
    EscalationConfig,
    Language,
    Accent,
    BusinessSector,
    AgentRole,
    VoiceTone,
)


class TestLanguageConfig:
    """Tests for LanguageConfig model"""
    
    def test_default_values(self):
        """Test default language configuration"""
        config = LanguageConfig()
        assert config.language == Language.ENGLISH
        assert config.accent == Accent.NEUTRAL
        assert config.date_format == "MM/DD/YYYY"
    
    def test_custom_values(self):
        """Test custom language configuration"""
        config = LanguageConfig(
            language=Language.GERMAN,
            accent=Accent.SWISS_GERMAN,
            date_format="DD.MM.YYYY",
            currency_symbol="CHF"
        )
        assert config.language == Language.GERMAN
        assert config.accent == Accent.SWISS_GERMAN
        assert config.currency_symbol == "CHF"


class TestVoicePersonalityConfig:
    """Tests for VoicePersonalityConfig model"""
    
    def test_default_values(self):
        """Test default voice configuration"""
        config = VoicePersonalityConfig()
        assert config.tone == VoiceTone.PROFESSIONAL
        assert config.speech_rate == 1.0
        assert config.formality_level == 5
    
    def test_speech_rate_bounds(self):
        """Test speech rate validation"""
        config = VoicePersonalityConfig(speech_rate=0.5)
        assert config.speech_rate == 0.5
        
        config = VoicePersonalityConfig(speech_rate=2.0)
        assert config.speech_rate == 2.0
    
    def test_custom_greeting(self):
        """Test custom greeting"""
        config = VoicePersonalityConfig(
            custom_greeting="Hello! Welcome!"
        )
        assert config.custom_greeting == "Hello! Welcome!"


class TestRoleConfig:
    """Tests for RoleConfig model"""
    
    def test_default_values(self):
        """Test default role configuration"""
        config = RoleConfig()
        assert config.role == AgentRole.VIRTUAL_AGENT
        assert config.can_make_recommendations == True
        assert config.can_make_decisions == False
    
    def test_emergency_role(self):
        """Test emergency intake role"""
        config = RoleConfig(
            role=AgentRole.EMERGENCY_INTAKE,
            authority_level=10,
            can_make_decisions=True
        )
        assert config.role == AgentRole.EMERGENCY_INTAKE
        assert config.authority_level == 10


class TestSectorConfig:
    """Tests for SectorConfig model"""
    
    def test_default_values(self):
        """Test default sector configuration"""
        config = SectorConfig()
        assert config.sector == BusinessSector.GENERAL
        assert config.is_regulated == False
    
    def test_healthcare_sector(self):
        """Test healthcare sector configuration"""
        config = SectorConfig(
            sector=BusinessSector.HEALTHCARE,
            compliance_level=9,
            is_regulated=True,
            requires_disclaimer=True,
            disclaimer_text="This is not medical advice."
        )
        assert config.sector == BusinessSector.HEALTHCARE
        assert config.is_regulated == True
        assert config.requires_disclaimer == True


class TestAgentConfig:
    """Tests for AgentConfig model"""
    
    def test_minimal_config(self):
        """Test minimal valid configuration"""
        config = AgentConfig(
            client_id="test_001",
            client_name="Test Client"
        )
        assert config.client_id == "test_001"
        assert config.client_name == "Test Client"
        assert config.language.language == Language.ENGLISH
    
    def test_full_config(self):
        """Test fully specified configuration"""
        config = AgentConfig(
            client_id="full_test",
            client_name="Full Test Client",
            language=LanguageConfig(
                language=Language.FRENCH,
                accent=Accent.SWISS_FRENCH
            ),
            voice=VoicePersonalityConfig(
                tone=VoiceTone.FRIENDLY,
                speech_rate=1.1
            ),
            role=RoleConfig(
                role=AgentRole.RECEPTIONIST
            ),
            sector=SectorConfig(
                sector=BusinessSector.HOSPITALITY
            ),
            enable_voice=True,
            enable_text=False
        )
        
        assert config.language.language == Language.FRENCH
        assert config.voice.tone == VoiceTone.FRIENDLY
        assert config.role.role == AgentRole.RECEPTIONIST
        assert config.sector.sector == BusinessSector.HOSPITALITY
        assert config.enable_voice == True
        assert config.enable_text == False
    
    def test_config_to_dict(self):
        """Test configuration serialization"""
        config = AgentConfig(
            client_id="test",
            client_name="Test"
        )
        data = config.model_dump()
        
        assert isinstance(data, dict)
        assert data["client_id"] == "test"
        assert "language" in data
        assert "voice" in data


class TestEscalationConfig:
    """Tests for EscalationConfig model"""
    
    def test_default_triggers(self):
        """Test default escalation triggers"""
        config = EscalationConfig()
        assert config.enabled == True
        assert "emergency" in config.triggers.urgency_keywords
    
    def test_custom_triggers(self):
        """Test custom escalation triggers"""
        from src.config.models import EscalationTriggerConfig
        
        config = EscalationConfig(
            triggers=EscalationTriggerConfig(
                max_unclear_responses=5,
                urgency_keywords=["custom", "keywords"]
            )
        )
        assert config.triggers.max_unclear_responses == 5
        assert "custom" in config.triggers.urgency_keywords
