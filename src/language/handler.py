"""
Language Handler for Universal AI Conversational Agent

This module provides multi-language support with accent/dialect handling,
locale-specific formatting, and terminology management.
"""

from typing import Dict, Optional, Any
from dataclasses import dataclass, field
import logging

from ..config.models import Language, Accent, LanguageConfig

logger = logging.getLogger(__name__)


@dataclass
class LocaleSettings:
    """Locale-specific settings for a language/accent combination"""
    language: Language
    accent: Accent
    date_format: str = "MM/DD/YYYY"
    time_format: str = "12h"
    currency_symbol: str = "$"
    currency_format: str = "{symbol}{amount}"
    number_decimal: str = "."
    number_thousands: str = ","
    
    # Locale-specific phrases
    greeting_time_morning: str = "Good morning"
    greeting_time_afternoon: str = "Good afternoon"
    greeting_time_evening: str = "Good evening"
    yes_variations: list = field(default_factory=lambda: ["yes", "yeah", "yep", "correct", "right"])
    no_variations: list = field(default_factory=lambda: ["no", "nope", "nah", "negative"])


# Predefined locale settings for common language/accent combinations
LOCALE_SETTINGS: Dict[tuple, LocaleSettings] = {
    # English variants
    (Language.ENGLISH, Accent.AMERICAN_ENGLISH): LocaleSettings(
        language=Language.ENGLISH,
        accent=Accent.AMERICAN_ENGLISH,
        date_format="MM/DD/YYYY",
        time_format="12h",
        currency_symbol="$",
    ),
    (Language.ENGLISH, Accent.BRITISH_ENGLISH): LocaleSettings(
        language=Language.ENGLISH,
        accent=Accent.BRITISH_ENGLISH,
        date_format="DD/MM/YYYY",
        time_format="24h",
        currency_symbol="£",
    ),
    
    # German variants
    (Language.GERMAN, Accent.STANDARD_GERMAN): LocaleSettings(
        language=Language.GERMAN,
        accent=Accent.STANDARD_GERMAN,
        date_format="DD.MM.YYYY",
        time_format="24h",
        currency_symbol="€",
        number_decimal=",",
        number_thousands=".",
        greeting_time_morning="Guten Morgen",
        greeting_time_afternoon="Guten Tag",
        greeting_time_evening="Guten Abend",
        yes_variations=["ja", "jawohl", "genau", "richtig", "stimmt"],
        no_variations=["nein", "nicht", "falsch"],
    ),
    (Language.GERMAN, Accent.SWISS_GERMAN): LocaleSettings(
        language=Language.GERMAN,
        accent=Accent.SWISS_GERMAN,
        date_format="DD.MM.YYYY",
        time_format="24h",
        currency_symbol="CHF ",
        currency_format="{symbol}{amount}",
        number_decimal=".",
        number_thousands="'",
        greeting_time_morning="Guete Morge",
        greeting_time_afternoon="Guete Tag",
        greeting_time_evening="Guete Abig",
        yes_variations=["ja", "jo", "genau", "sicher"],
        no_variations=["nei", "nöd", "nüt"],
    ),
    
    # French variants
    (Language.FRENCH, Accent.FRENCH_FRANCE): LocaleSettings(
        language=Language.FRENCH,
        accent=Accent.FRENCH_FRANCE,
        date_format="DD/MM/YYYY",
        time_format="24h",
        currency_symbol="€",
        number_decimal=",",
        number_thousands=" ",
        greeting_time_morning="Bonjour",
        greeting_time_afternoon="Bonjour",
        greeting_time_evening="Bonsoir",
        yes_variations=["oui", "ouais", "d'accord", "exact", "c'est ça"],
        no_variations=["non", "pas du tout", "non merci"],
    ),
    (Language.FRENCH, Accent.SWISS_FRENCH): LocaleSettings(
        language=Language.FRENCH,
        accent=Accent.SWISS_FRENCH,
        date_format="DD.MM.YYYY",
        time_format="24h",
        currency_symbol="CHF ",
        number_decimal=".",
        number_thousands="'",
        greeting_time_morning="Bonjour",
        greeting_time_afternoon="Bonjour",
        greeting_time_evening="Bonsoir",
    ),
    
    # Arabic variants
    (Language.ARABIC, Accent.MODERN_STANDARD_ARABIC): LocaleSettings(
        language=Language.ARABIC,
        accent=Accent.MODERN_STANDARD_ARABIC,
        date_format="DD/MM/YYYY",
        time_format="12h",
        greeting_time_morning="صباح الخير",
        greeting_time_afternoon="مساء الخير",
        greeting_time_evening="مساء الخير",
        yes_variations=["نعم", "أجل", "صحيح", "بالتأكيد"],
        no_variations=["لا", "كلا", "ليس"],
    ),
    (Language.ARABIC, Accent.EGYPTIAN_ARABIC): LocaleSettings(
        language=Language.ARABIC,
        accent=Accent.EGYPTIAN_ARABIC,
        date_format="DD/MM/YYYY",
        time_format="12h",
        greeting_time_morning="صباح الخير",
        greeting_time_afternoon="مساء الخير",
        greeting_time_evening="مساء الخير",
        yes_variations=["أيوه", "اه", "تمام", "صح"],
        no_variations=["لأ", "مش كده"],
    ),
}


class LanguageHandler:
    """
    Handles multi-language support with accent/dialect variations.
    
    Provides locale-specific formatting, terminology, and response variations.
    """
    
    def __init__(self, config: LanguageConfig):
        """
        Initialize with language configuration.
        
        Args:
            config: Language configuration from agent config
        """
        self.config = config
        self.locale = self._get_locale_settings()
        self._terminology: Dict[str, str] = {}
    
    def _get_locale_settings(self) -> LocaleSettings:
        """Get locale settings for current language/accent"""
        key = (self.config.language, self.config.accent)
        
        if key in LOCALE_SETTINGS:
            locale = LOCALE_SETTINGS[key]
        else:
            # Create default settings for this combination
            locale = LocaleSettings(
                language=self.config.language,
                accent=self.config.accent
            )
        
        # Override with config-specific settings
        locale.date_format = self.config.date_format
        locale.time_format = self.config.time_format
        locale.currency_symbol = self.config.currency_symbol
        
        return locale
    
    def load_terminology(self, terminology: Dict[str, str]):
        """Load custom terminology mapping"""
        self._terminology = terminology
    
    def get_term(self, term: str) -> str:
        """Get locale-specific term"""
        return self._terminology.get(term, term)
    
    def format_date(self, year: int, month: int, day: int) -> str:
        """Format a date according to locale settings"""
        fmt = self.locale.date_format
        
        fmt = fmt.replace("YYYY", str(year))
        fmt = fmt.replace("MM", str(month).zfill(2))
        fmt = fmt.replace("DD", str(day).zfill(2))
        
        return fmt
    
    def format_time(self, hour: int, minute: int) -> str:
        """Format a time according to locale settings"""
        if self.locale.time_format == "24h":
            return f"{hour:02d}:{minute:02d}"
        else:
            period = "AM" if hour < 12 else "PM"
            display_hour = hour % 12
            if display_hour == 0:
                display_hour = 12
            return f"{display_hour}:{minute:02d} {period}"
    
    def format_currency(self, amount: float) -> str:
        """Format currency according to locale settings"""
        # Format the number
        int_part = int(amount)
        dec_part = int((amount - int_part) * 100)
        
        # Add thousands separators
        int_str = ""
        int_part_str = str(int_part)
        for i, digit in enumerate(reversed(int_part_str)):
            if i > 0 and i % 3 == 0:
                int_str = self.locale.number_thousands + int_str
            int_str = digit + int_str
        
        formatted = f"{int_str}{self.locale.number_decimal}{dec_part:02d}"
        
        return self.locale.currency_format.format(
            symbol=self.locale.currency_symbol,
            amount=formatted
        )
    
    def get_greeting_for_time(self, hour: int) -> str:
        """Get appropriate time-based greeting"""
        if 5 <= hour < 12:
            return self.locale.greeting_time_morning
        elif 12 <= hour < 18:
            return self.locale.greeting_time_afternoon
        else:
            return self.locale.greeting_time_evening
    
    def is_affirmative(self, text: str) -> bool:
        """Check if text is an affirmative response"""
        text_lower = text.lower().strip()
        return any(yes in text_lower for yes in self.locale.yes_variations)
    
    def is_negative(self, text: str) -> bool:
        """Check if text is a negative response"""
        text_lower = text.lower().strip()
        return any(no in text_lower for no in self.locale.no_variations)
    
    def get_language_code(self) -> str:
        """Get ISO language code for TTS/STT"""
        language_codes = {
            Language.ENGLISH: "en",
            Language.FRENCH: "fr",
            Language.GERMAN: "de",
            Language.ARABIC: "ar",
            Language.ITALIAN: "it",
            Language.SPANISH: "es",
            Language.PORTUGUESE: "pt",
        }
        return language_codes.get(self.config.language, "en")
    
    def get_accent_locale(self) -> str:
        """Get full locale code including accent/region"""
        accent_locales = {
            Accent.AMERICAN_ENGLISH: "en-US",
            Accent.BRITISH_ENGLISH: "en-GB",
            Accent.AUSTRALIAN_ENGLISH: "en-AU",
            Accent.STANDARD_GERMAN: "de-DE",
            Accent.SWISS_GERMAN: "de-CH",
            Accent.AUSTRIAN_GERMAN: "de-AT",
            Accent.FRENCH_FRANCE: "fr-FR",
            Accent.SWISS_FRENCH: "fr-CH",
            Accent.CANADIAN_FRENCH: "fr-CA",
            Accent.MODERN_STANDARD_ARABIC: "ar",
            Accent.EGYPTIAN_ARABIC: "ar-EG",
            Accent.GULF_ARABIC: "ar-AE",
            Accent.NEUTRAL: self.get_language_code(),
        }
        return accent_locales.get(self.config.accent, self.get_language_code())
