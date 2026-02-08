"""
Voice Personality Profiles for Universal AI Conversational Agent

This module manages voice and personality settings for TTS output,
including tone presets, speech characteristics, and emotional styling.
"""

from dataclasses import dataclass
from typing import Dict, Optional
from enum import Enum

from ..config.models import VoiceTone, VoicePersonalityConfig


@dataclass
class VoiceProfile:
    """Complete voice profile with TTS configuration"""
    
    # Voice identity
    voice_name: str  # TTS voice name
    pitch: float = 0.0  # Pitch adjustment (-20 to 20 semitones)
    speaking_rate: float = 1.0  # Speed multiplier (0.5 to 2.0)
    
    # Prosody
    volume_gain_db: float = 0.0  # Volume adjustment
    
    # Style
    emphasis_level: str = "moderate"  # none, reduced, moderate, strong
    pause_length: str = "medium"  # short, medium, long
    
    # Sentence structure guidance
    sentence_style: str = "balanced"  # concise, balanced, elaborate
    use_contractions: bool = True
    
    # Emotional characteristics
    warmth: float = 0.5  # 0.0 (cold) to 1.0 (warm)
    energy: float = 0.5  # 0.0 (calm) to 1.0 (energetic)


# Predefined voice profiles for different tones
TONE_PROFILES: Dict[VoiceTone, VoiceProfile] = {
    VoiceTone.PROFESSIONAL: VoiceProfile(
        voice_name="Puck",
        pitch=0.0,
        speaking_rate=1.0,
        emphasis_level="moderate",
        pause_length="medium",
        sentence_style="balanced",
        use_contractions=False,
        warmth=0.4,
        energy=0.5,
    ),
    VoiceTone.FRIENDLY: VoiceProfile(
        voice_name="Kore",
        pitch=1.0,
        speaking_rate=1.05,
        emphasis_level="moderate",
        pause_length="short",
        sentence_style="balanced",
        use_contractions=True,
        warmth=0.8,
        energy=0.7,
    ),
    VoiceTone.NEUTRAL: VoiceProfile(
        voice_name="Puck",
        pitch=0.0,
        speaking_rate=1.0,
        emphasis_level="reduced",
        pause_length="medium",
        sentence_style="balanced",
        use_contractions=True,
        warmth=0.5,
        energy=0.5,
    ),
    VoiceTone.URGENT: VoiceProfile(
        voice_name="Charon",
        pitch=-1.0,
        speaking_rate=1.15,
        emphasis_level="strong",
        pause_length="short",
        sentence_style="concise",
        use_contractions=True,
        warmth=0.3,
        energy=0.9,
    ),
    VoiceTone.CALM: VoiceProfile(
        voice_name="Aoede",
        pitch=-0.5,
        speaking_rate=0.9,
        emphasis_level="reduced",
        pause_length="long",
        sentence_style="balanced",
        use_contractions=True,
        warmth=0.7,
        energy=0.3,
    ),
    VoiceTone.REASSURING: VoiceProfile(
        voice_name="Aoede",
        pitch=0.0,
        speaking_rate=0.92,
        emphasis_level="moderate",
        pause_length="medium",
        sentence_style="balanced",
        use_contractions=True,
        warmth=0.9,
        energy=0.4,
    ),
    VoiceTone.AUTHORITATIVE: VoiceProfile(
        voice_name="Charon",
        pitch=-2.0,
        speaking_rate=0.95,
        emphasis_level="strong",
        pause_length="medium",
        sentence_style="balanced",
        use_contractions=False,
        warmth=0.3,
        energy=0.6,
    ),
}

# Available Gemini voices (for reference)
GEMINI_VOICES = [
    "Puck",    # Upbeat, lively voice (en-US)
    "Charon",  # Informative, clear voice (en-US)
    "Kore",    # Bright, engaged voice (en-US)
    "Fenrir",  # Mature, calm voice (en-US)
    "Aoede",   # Warm, friendly voice (en-US)
]


class VoiceProfileManager:
    """
    Manages voice profiles for the conversational agent.
    
    Provides voice selection, profile customization, and TTS configuration.
    """
    
    def __init__(self, config: VoicePersonalityConfig):
        """
        Initialize with voice personality configuration.
        
        Args:
            config: Voice personality configuration from agent config
        """
        self.config = config
        self.profile = self._create_profile()
    
    def _create_profile(self) -> VoiceProfile:
        """Create voice profile based on configuration"""
        # Start with the tone-based preset
        base_profile = TONE_PROFILES.get(self.config.tone, TONE_PROFILES[VoiceTone.NEUTRAL])
        
        # Create a copy and apply config overrides
        profile = VoiceProfile(
            voice_name=base_profile.voice_name,
            pitch=base_profile.pitch,
            speaking_rate=base_profile.speaking_rate * self.config.speech_rate,
            volume_gain_db=base_profile.volume_gain_db,
            emphasis_level=base_profile.emphasis_level,
            pause_length=base_profile.pause_length,
            sentence_style=self._get_sentence_style(),
            use_contractions=self.config.formality_level < 7,
            warmth=self._get_warmth(),
            energy=base_profile.energy,
        )
        
        return profile
    
    def _get_sentence_style(self) -> str:
        """Determine sentence style based on formality"""
        if self.config.formality_level >= 8:
            return "elaborate"
        elif self.config.formality_level >= 4:
            return "balanced"
        else:
            return "concise"
    
    def _get_warmth(self) -> float:
        """Calculate warmth level from empathy setting"""
        return self.config.empathy_level / 10.0
    
    def get_voice_name(self) -> str:
        """Get the TTS voice name"""
        return self.profile.voice_name
    
    def get_speaking_rate(self) -> float:
        """Get adjusted speaking rate"""
        return self.profile.speaking_rate
    
    def get_tts_config(self) -> Dict:
        """Get configuration dict for TTS engine"""
        return {
            "voice": self.profile.voice_name,
            "speaking_rate": self.profile.speaking_rate,
            "pitch": self.profile.pitch,
        }
    
    def should_use_contractions(self) -> bool:
        """Check if contractions should be used"""
        return self.profile.use_contractions
    
    def get_style_instructions(self) -> str:
        """Get style instructions for the LLM prompt"""
        instructions = []
        
        # Sentence style
        if self.profile.sentence_style == "concise":
            instructions.append("Keep responses brief and to the point.")
        elif self.profile.sentence_style == "elaborate":
            instructions.append("Provide thorough, detailed explanations.")
        else:
            instructions.append("Balance brevity with necessary detail.")
        
        # Contractions
        if self.profile.use_contractions:
            instructions.append("Use natural contractions (I'm, you're, etc.).")
        else:
            instructions.append("Avoid contractions. Use full forms (I am, you are, etc.).")
        
        # Warmth
        if self.profile.warmth >= 0.7:
            instructions.append("Be warm and personable in your responses.")
        elif self.profile.warmth <= 0.3:
            instructions.append("Focus on facts and efficiency over warmth.")
        
        # Energy
        if self.profile.energy >= 0.7:
            instructions.append("Maintain an energetic, engaged tone.")
        elif self.profile.energy <= 0.3:
            instructions.append("Keep a calm, measured pace.")
        
        return "\n".join(f"- {i}" for i in instructions)
    
    def adapt_response(self, text: str) -> str:
        """
        Adapt response text based on voice profile.
        
        This can modify the text before TTS to better match the voice profile.
        """
        # Add pauses based on profile
        if self.profile.pause_length == "long":
            # Add longer pauses after sentences
            text = text.replace(". ", "... ")
        elif self.profile.pause_length == "short":
            # Use shorter pauses
            text = text.replace("... ", ". ")
        
        return text
    
    @staticmethod
    def get_available_voices() -> list:
        """Get list of available TTS voices"""
        return GEMINI_VOICES.copy()
    
    @staticmethod
    def get_available_tones() -> list:
        """Get list of available tone presets"""
        return [tone.value for tone in VoiceTone]
