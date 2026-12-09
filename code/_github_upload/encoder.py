# encoder.py
# Test for ONE wheel encoder: how many pulses per wheel revolution (PPR)?
# Run it, then turn the wheel by hand exactly one full turn within 10 s.
# This is how I measured 193 (left) and 192 (right).

from machine import Pin
from utime import sleep_ms

# Encoder on GP15 (left wheel). Change to 14 to test the right wheel.
encoder = Pin(15, Pin.IN, Pin.PULL_UP)

count = 0

def countPulse(pin):
    """Interrupt handler: add one on every falling edge."""
    global count
    count += 1

encoder.irq(trigger=Pin.IRQ_FALLING, handler=countPulse)

print("Encoder test started")

sleep_ms(1000)

count = 0   # start counting from zero

print("Rotate the wheel exactly ONE revolution!")

sleep_ms(10000)   # 10 s to turn the wheel

encoder.irq(handler=None)   # stop counting

print("Total pulses:", count)
print("Pulses per revolution:", count)
