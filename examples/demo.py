"""Claim pins on a made-up board and show the conflicts it catches.

The board is invented for the example; the capabilities are whatever is declared,
and this package makes no claim about any real hardware.

Run with:  python examples/demo.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pinmap import Board, Pin, PinError, PinMap

BOARD = Board(
    "demo board",
    [
        Pin("GPIO4", frozenset({"gpio", "i2c"})),
        Pin("GPIO5", frozenset({"gpio", "i2c"})),
        Pin("GPIO16", frozenset({"gpio", "pwm"})),
        Pin("GPIO17", frozenset({"gpio", "pwm"})),
        Pin("GPIO34", frozenset({"adc"})),
        Pin("GPIO35", frozenset({"adc"})),
    ],
)


def main():
    pins = PinMap(BOARD)

    print("Board")
    print("  %s: %d pins" % (BOARD.name, len(BOARD.pins)))
    for pin in BOARD.pins:
        print("    %-8s %s" % (pin.name, "/".join(sorted(pin.caps))))
    print()

    print("Claims")
    for pin, owner, role, needs in (
        ("GPIO4", "i2c0", "SDA", ("i2c",)),
        ("GPIO5", "i2c0", "SCL", ("i2c",)),
        ("GPIO16", "display", "backlight", ("pwm",)),
        ("GPIO17", "status", "LED", ("pwm",)),
        ("GPIO34", "power", "battery sense", ("adc",)),
    ):
        claim = pins.claim(pin, owner, requires=needs, role=role)
        print("  ok    %s" % claim)
    print()

    print("Refused claims")
    for pin, owner, needs in (
        ("GPIO35", "display", ("pwm",)),
        ("GPIO16", "status", ()),
        ("GPIO99", "spare", ()),
    ):
        try:
            pins.claim(pin, owner, requires=needs)
        except PinError as error:
            print("  %-7s %-8s %s" % (pin, owner, error))
    print()

    print("Map")
    for line in pins.summary().splitlines():
        print("  %s" % line)
    print()

    print("Free pins")
    print("  any:    %s" % ", ".join(pins.free()))
    print("  pwm:    %s" % (", ".join(pins.free("pwm")) or "none"))
    print("  adc:    %s" % (", ".join(pins.free("adc")) or "none"))
    print()

    print("Releasing the backlight and handing GPIO16 to the status LED")
    pins.release("GPIO16")
    print("  %s" % pins.claim("GPIO16", "status", requires=("pwm",), role="LED"))
    print("  free pwm pins now: %s" % (", ".join(pins.free("pwm")) or "none"))


if __name__ == "__main__":
    main()
