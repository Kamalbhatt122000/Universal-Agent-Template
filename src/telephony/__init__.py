"""
Telephony Module for LiveKit SIP Integration

This module provides telephony features including outbound calling
using LiveKit's SIP trunk capabilities.
"""

from .outbound_call import (
    OutboundCallManager,
    make_outbound_call,
)

__all__ = [
    "OutboundCallManager",
    "make_outbound_call",
]
