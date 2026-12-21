"""Board pin tables and the claims made on them."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, FrozenSet, Iterable, List, Optional, Sequence, Tuple

CAPABILITIES = ("gpio", "adc", "pwm", "i2c", "spi", "uart", "dac")


class PinError(ValueError):
    """Raised for an unknown pin, a missing capability or a taken pin."""


@dataclass(frozen=True)
class Pin:
    """One physical pin and what it can do."""

    name: str
    caps: FrozenSet[str]

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("pin name must not be empty")
        if not self.caps:
            raise ValueError("pin %s declares no capabilities" % self.name)
        unknown = set(self.caps) - set(CAPABILITIES)
        if unknown:
            raise ValueError(
                "unknown capabilities for %s: %s"
                % (self.name, ", ".join(sorted(unknown)))
            )

    def has(self, capability: str) -> bool:
        return capability in self.caps

    def __str__(self) -> str:
        return "%s (%s)" % (self.name, "/".join(sorted(self.caps)))


@dataclass(frozen=True)
class Claim:
    """A pin handed to one owner."""

    pin: str
    owner: str
    role: str = ""
    requires: Tuple[str, ...] = ()

    def __str__(self) -> str:
        extra = " as %s" % self.role if self.role else ""
        return "%s -> %s%s" % (self.pin, self.owner, extra)


class Board:
    """A named set of pins."""

    def __init__(self, name: str, pins: Iterable[Pin]) -> None:
        if not name:
            raise ValueError("board name must not be empty")
        self.name = name
        self._pins: Dict[str, Pin] = {}
        for pin in pins:
            if not isinstance(pin, Pin):
                raise TypeError("board entries must be Pin instances")
            if pin.name in self._pins:
                raise ValueError("duplicate pin %r" % (pin.name,))
            self._pins[pin.name] = pin
        if not self._pins:
            raise ValueError("a board needs at least one pin")

    def pin(self, name: str) -> Pin:
        try:
            return self._pins[name]
        except KeyError:
            raise PinError(
                "unknown pin %r, known: %s" % (name, ", ".join(sorted(self._pins)))
            ) from None

    @property
    def pins(self) -> List[Pin]:
        return list(self._pins.values())

    def names(self) -> List[str]:
        return list(self._pins.keys())

    def capable(self, capability: str) -> List[str]:
        return [pin.name for pin in self._pins.values() if pin.has(capability)]


class PinMap:
    """Claims on a board's pins."""

    def __init__(self, board: Board) -> None:
        if not isinstance(board, Board):
            raise TypeError("board must be a Board")
        self.board = board
        self._claims: Dict[str, Claim] = {}

    def claim(
        self,
        pin: str,
        owner: str,
        requires: Sequence[str] = (),
        role: str = "",
    ) -> Claim:
        """Claim a pin for an owner, checking the capabilities it needs.

        Claiming the same pin again for the same owner returns the existing claim
        instead of raising, so an init function that runs twice is harmless.
        """
        if not owner:
            raise PinError("an owner is required")
        known = self.board.pin(pin)
        for capability in requires:
            if not known.has(capability):
                raise PinError(
                    "%s cannot be used for %s: it has %s, not %s"
                    % (pin, owner, "/".join(sorted(known.caps)), capability)
                )
        existing = self._claims.get(pin)
        if existing is not None:
            if existing.owner == owner:
                return existing
            raise PinError("%s is already claimed by %s" % (pin, existing.owner))
        claim = Claim(pin=pin, owner=owner, role=role, requires=tuple(requires))
        self._claims[pin] = claim
        return claim

    def release(self, pin: str) -> Claim:
        try:
            return self._claims.pop(pin)
        except KeyError:
            raise PinError("%s is not claimed" % (pin,)) from None

    def owner_of(self, pin: str) -> Optional[str]:
        claim = self._claims.get(pin)
        return None if claim is None else claim.owner

    @property
    def claims(self) -> List[Claim]:
        return [self._claims[name] for name in self.board.names() if name in self._claims]

    def free(self, capability: Optional[str] = None) -> List[str]:
        """Pins with no claim, optionally only those that have a capability."""
        out = []
        for pin in self.board.pins:
            if pin.name in self._claims:
                continue
            if capability is not None and not pin.has(capability):
                continue
            out.append(pin.name)
        return out

    def summary(self) -> str:
        lines = ["%s: %d pins, %d claimed" % (self.board.name, len(self.board.pins), len(self._claims))]
        for pin in self.board.pins:
            claim = self._claims.get(pin.name)
            if claim is None:
                lines.append("  %-8s %-22s free" % (pin.name, "/".join(sorted(pin.caps))))
            else:
                lines.append(
                    "  %-8s %-22s %s%s"
                    % (
                        pin.name,
                        "/".join(sorted(pin.caps)),
                        claim.owner,
                        " (%s)" % claim.role if claim.role else "",
                    )
                )
        return "\n".join(lines)
