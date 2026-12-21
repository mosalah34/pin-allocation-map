import pytest

from pinmap import Board, Claim, Pin, PinError, PinMap


def board():
    return Board(
        "demo",
        [
            Pin("GPIO4", frozenset({"gpio", "i2c"})),
            Pin("GPIO5", frozenset({"gpio", "i2c"})),
            Pin("GPIO34", frozenset({"adc"})),
            Pin("GPIO16", frozenset({"gpio", "pwm"})),
            Pin("GPIO17", frozenset({"gpio", "pwm"})),
        ],
    )


def test_board_lists_and_finds_pins():
    pins = board()
    assert pins.names() == ["GPIO4", "GPIO5", "GPIO34", "GPIO16", "GPIO17"]
    assert pins.pin("GPIO34").has("adc") is True
    assert pins.capable("pwm") == ["GPIO16", "GPIO17"]
    assert pins.capable("dac") == []


def test_unknown_pin_is_reported():
    with pytest.raises(PinError) as info:
        board().pin("GPIO99")
    assert "GPIO4" in str(info.value)


def test_claiming_a_pin_records_the_owner():
    pins = board()
    claims = PinMap(pins)
    claim = claims.claim("GPIO4", "i2c0", requires=("i2c",), role="SDA")
    assert claim == Claim(pin="GPIO4", owner="i2c0", role="SDA", requires=("i2c",))
    assert claims.owner_of("GPIO4") == "i2c0"
    assert claims.owner_of("GPIO5") is None


def test_a_missing_capability_is_refused():
    claims = PinMap(board())
    with pytest.raises(PinError) as info:
        claims.claim("GPIO34", "backlight", requires=("pwm",))
    assert "adc" in str(info.value)
    assert claims.owner_of("GPIO34") is None


def test_a_taken_pin_is_refused():
    claims = PinMap(board())
    claims.claim("GPIO16", "backlight", requires=("pwm",))
    with pytest.raises(PinError) as info:
        claims.claim("GPIO16", "status_led")
    assert "backlight" in str(info.value)


def test_claiming_twice_for_the_same_owner_is_harmless():
    claims = PinMap(board())
    first = claims.claim("GPIO16", "backlight", requires=("pwm",), role="PWM")
    second = claims.claim("GPIO16", "backlight", requires=("pwm",), role="PWM")
    assert first is second
    assert len(claims.claims) == 1


def test_release_frees_the_pin_for_someone_else():
    claims = PinMap(board())
    claims.claim("GPIO17", "first")
    released = claims.release("GPIO17")
    assert released.owner == "first"
    claims.claim("GPIO17", "second")
    assert claims.owner_of("GPIO17") == "second"


def test_releasing_an_unclaimed_pin_is_an_error():
    with pytest.raises(PinError):
        PinMap(board()).release("GPIO4")


def test_free_pins_can_be_filtered_by_capability():
    claims = PinMap(board())
    claims.claim("GPIO4", "i2c0")
    claims.claim("GPIO5", "i2c0")
    assert claims.free() == ["GPIO34", "GPIO16", "GPIO17"]
    assert claims.free("i2c") == []
    assert claims.free("adc") == ["GPIO34"]


def test_claims_follow_the_board_order():
    claims = PinMap(board())
    claims.claim("GPIO17", "b")
    claims.claim("GPIO4", "a")
    assert [claim.pin for claim in claims.claims] == ["GPIO4", "GPIO17"]


def test_summary_shows_each_pin():
    claims = PinMap(board())
    claims.claim("GPIO4", "i2c0", requires=("i2c",), role="SDA")
    text = claims.summary()
    assert text.startswith("demo: 5 pins, 1 claimed")
    assert "GPIO4" in text
    assert "i2c0 (SDA)" in text
    assert "free" in text


def test_pin_validation():
    with pytest.raises(ValueError):
        Pin("", frozenset({"gpio"}))
    with pytest.raises(ValueError):
        Pin("GPIO1", frozenset())
    with pytest.raises(ValueError):
        Pin("GPIO1", frozenset({"gpio", "teleport"}))


def test_board_validation():
    with pytest.raises(ValueError):
        Board("", [Pin("GPIO1", frozenset({"gpio"}))])
    with pytest.raises(ValueError):
        Board("empty", [])
    with pytest.raises(ValueError):
        Board(
            "dup",
            [Pin("GPIO1", frozenset({"gpio"})), Pin("GPIO1", frozenset({"adc"}))],
        )
    with pytest.raises(TypeError):
        Board("bad", ["GPIO1"])


def test_pinmap_validation():
    with pytest.raises(TypeError):
        PinMap("demo")
    claims = PinMap(board())
    with pytest.raises(PinError):
        claims.claim("GPIO4", "")


def test_str_forms_are_readable():
    assert "GPIO4" in str(Pin("GPIO4", frozenset({"gpio", "i2c"})))
    assert str(Claim(pin="GPIO4", owner="i2c0")) == "GPIO4 -> i2c0"
