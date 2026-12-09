# ultrasonic.py
# Reads distance from the HC-SR04 ultrasonic sensor.
# The sensor sends a sound pulse and holds Echo HIGH until the sound comes back,
# so the HIGH time tells me how far away the object is.

from machine import Pin, time_pulse_us
from utime import sleep_us

trigger = Pin(3, Pin.OUT)   # GP3
echo = Pin(2, Pin.IN)       # GP2. Echo is 5 V, so use a voltage divider before the Pico (3.3 V)

trigger.value(0)


def get_distance_cm():
    """Return the distance in cm, or None if the reading is not valid.

    I return None instead of a fake number, so the caller can decide
    what to do with a missing echo.
    """
    # Trigger starts LOW
    trigger.value(0)
    sleep_us(2)

    # A 10 us HIGH pulse tells the sensor to send a ping
    trigger.value(1)
    sleep_us(10)
    trigger.value(0)

    # Measure how long Echo stays HIGH (wait at most 30 ms)
    duration = time_pulse_us(echo, 1, 30000)

    # Negative value means timeout (no echo)
    if duration < 0:
        return None

    # Sound travels 0.0343 cm/us, and it goes there AND back, so divide by 2
    distance = (duration * 0.0343) / 2

    # The HC-SR04 only works well from about 2 cm to 400 cm
    if distance < 2 or distance > 400:
        return None

    return distance
