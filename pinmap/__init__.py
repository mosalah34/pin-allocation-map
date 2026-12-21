"""Declare a board's pins, claim them for peripherals, and catch conflicts.

The pin table of a board is a set of names with capabilities: this pin can be a
GPIO, that one is input-only ADC, these two are the only I2C pair. A firmware
project then assigns those pins to peripherals, and the mistakes are always the
same two: claiming a capability the pin does not have, and claiming a pin twice.

This package turns that into a checked table. Pure Python, no dependencies, and
no claim about any real board: the capabilities are whatever you declare.
"""

from .board import CAPABILITIES, Board, Claim, Pin, PinError, PinMap

__all__ = ["CAPABILITIES", "Pin", "Board", "Claim", "PinMap", "PinError"]

__version__ = "0.1.0"
