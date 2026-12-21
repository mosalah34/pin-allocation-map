# pin-allocation-map

Declare a board's pins and capabilities, claim them for peripherals, and catch conflicts, in pure Python.

Every firmware project has a pin table somewhere, usually as a comment at the top
of `main.c` that goes stale the moment a second peripheral is added. The two
mistakes are always the same: assigning a function to a pin that does not have it,
and assigning two peripherals to the same pin. This package makes the table
executable, so both mistakes fail where the code is written instead of on the
bench.

It says nothing about real hardware. The capabilities are whatever you declare.

## What is in the box

| Module | Purpose |
| --- | --- |
| `pinmap/board.py` | `Pin`, `Board`, `Claim`, `PinMap`, `PinError` |

## Quick start

```python
from pinmap import Board, Pin, PinMap

board = Board("demo", [
    Pin("GPIO4", frozenset({"gpio", "i2c"})),
    Pin("GPIO5", frozenset({"gpio", "i2c"})),
    Pin("GPIO34", frozenset({"adc"})),
])

pins = PinMap(board)
pins.claim("GPIO4", "i2c0", requires=("i2c",), role="SDA")
pins.claim("GPIO5", "i2c0", requires=("i2c",), role="SCL")

print(pins.free("adc"))          # ['GPIO34']
print(pins.owner_of("GPIO4"))    # i2c0
print(pins.summary())
```

## What it checks

- **The pin exists.** An unknown name is an error that lists the known ones,
  rather than a silent no-op.
- **The pin can do the job.** `requires=("pwm",)` on an ADC-only pin is refused,
  and the message names the capabilities the pin does have.
- **The pin is not taken.** A second owner is refused and the message names the
  first, so the conflict is visible in one line of log.
- **The same owner is harmless.** Claiming a pin twice for the same owner returns
  the existing claim, so an init function that runs twice does not explode.

`free(capability)` answers the practical question ("which pins are left that can
do PWM?"), and `summary()` prints the whole map, which is what belongs in a build
log.

## Example output

`python examples/demo.py`:

```
Board
  demo board: 6 pins
    GPIO4    gpio/i2c
    GPIO5    gpio/i2c
    GPIO16   gpio/pwm
    GPIO17   gpio/pwm
    GPIO34   adc
    GPIO35   adc

Claims
  ok    GPIO4 -> i2c0 as SDA
  ok    GPIO5 -> i2c0 as SCL
  ok    GPIO16 -> display as backlight
  ok    GPIO17 -> status as LED
  ok    GPIO34 -> power as battery sense

Refused claims
  GPIO35  display  GPIO35 cannot be used for display: it has adc, not pwm
  GPIO16  status   GPIO16 is already claimed by display
  GPIO99  spare    unknown pin 'GPIO99', known: GPIO16, GPIO17, GPIO34, GPIO35, GPIO4, GPIO5

Map
  demo board: 6 pins, 5 claimed
    GPIO4    gpio/i2c               i2c0 (SDA)
    GPIO5    gpio/i2c               i2c0 (SCL)
    GPIO16   gpio/pwm               display (backlight)
    GPIO17   gpio/pwm               status (LED)
    GPIO34   adc                    power (battery sense)
    GPIO35   adc                    free

Free pins
  any:    GPIO35
  pwm:    none
  adc:    GPIO35

Releasing the backlight and handing GPIO16 to the status LED
  GPIO16 -> status as LED
  free pwm pins now: none
```

The board is invented for the example. The run is deterministic: fixed input, no
clock, no randomness.

## Tests

```
python -m pytest -q
```

The suite covers listing and finding pins, capability filtering, claiming,
missing capabilities, taken pins, idempotent claims for the same owner, release
and reclaim, releasing an unclaimed pin, free-pin filtering, claim ordering, the
summary text, and the validation on `Pin`, `Board` and `PinMap`.

## Notes and limits

- One claim per pin. Real boards multiplex: a pin can be UART TX *or* PWM but not
  both at once, and a project that needs to switch at runtime has to release and
  re-claim. Alternate-function numbers are not modelled.
- No electrical rules: no strapping pins, no input-only pins beyond the
  capabilities you declare, no drive strength, no pull-ups.
- No persistence. The map lives in memory and is rebuilt at startup; if you want
  the claims in a file, `summary()` is the thing to write.
- Nothing here has been checked against a real board's datasheet, and no claims
  are made about any particular MCU's pin functions.

## Layout

```
pinmap/              package
tests/               pytest suite
examples/demo.py     the run above
```
