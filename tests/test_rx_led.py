import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "receiver"))
from receiver_service import RxLed  # noqa: E402


class FakePin:
    def __init__(self):
        self.value = False
        self.history = []

    def __setattr__(self, name, value):
        if name == "value" and hasattr(self, "history"):
            self.history.append(value)
        object.__setattr__(self, name, value)


def test_flash_turns_led_on_then_off():
    pin = FakePin()
    led = RxLed(pin, on_seconds=0.05)
    led.flash()
    assert pin.value is True
    time.sleep(0.2)
    assert pin.value is False


def test_flash_again_keeps_led_on():
    pin = FakePin()
    led = RxLed(pin, on_seconds=0.15)
    led.flash()
    time.sleep(0.1)
    led.flash()            # second packet restarts the timer
    time.sleep(0.1)
    assert pin.value is True
    time.sleep(0.15)
    assert pin.value is False


def test_no_pin_is_a_no_op():
    RxLed().flash()
    assert RxLed.open(0).pin is None
