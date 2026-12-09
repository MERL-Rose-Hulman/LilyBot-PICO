# motortest.py: spin each motor alone for 1.5 s.
# I used this to check which wheel is Motor A and which is Motor B.
# Lift the wheels off the table before running.

from machine import Pin, PWM
from utime import sleep_ms

# Motor A (right wheel)
PWMA = PWM(Pin(28))
AIN1 = Pin(26, Pin.OUT)
AIN2 = Pin(27, Pin.OUT)

# Motor B (left wheel)
PWMB = PWM(Pin(20))
BIN1 = Pin(22, Pin.OUT)
BIN2 = Pin(21, Pin.OUT)

PWMA.freq(60)
PWMB.freq(60)

def stop():
    """Turn both motors off (all inputs LOW = coast, not brake)."""
    AIN1.value(0)
    AIN2.value(0)
    BIN1.value(0)
    BIN2.value(0)
    PWMA.duty_u16(0)
    PWMB.duty_u16(0)

def motorA():
    """Spin only Motor A."""
    stop()
    AIN1.value(1)
    AIN2.value(0)
    PWMA.duty_u16(40000)

def motorB():
    """Spin only Motor B."""
    stop()
    BIN1.value(0)
    BIN2.value(1)
    PWMB.duty_u16(40000)

stop()
sleep_ms(3000)   # 3 s before anything moves

try:
    print("Testing Motor A")
    motorA()
    sleep_ms(1500)
    stop()

    sleep_ms(2000)

    print("Testing Motor B")
    motorB()
    sleep_ms(1500)
    stop()

finally:
    stop()   # motors always stop, even after Ctrl + C
