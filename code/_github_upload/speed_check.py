# speed_check.py
# Diagnostic: compare LEFT vs RIGHT wheel speed at the SAME PWM duty.
# This showed me the two motors are not equal, which is why I added
# separate wheel targets and P control. LIFT BOTH WHEELS before running.
#
# In the REPL:
#   import speed_check
#   speed_check.run_all()                  # turn @ 20000 and forward @ 45000, 3 trials each
#   speed_check.speed_check("turn", 20000)
#
# Hand PPR check (motors off):
#   speed_check.reset_counts()
#   ... turn BOTH wheels exactly 10 revolutions by hand ...
#   speed_check.read_counts()              # expect about 10 x PPR for each wheel

from machine import disable_irq, enable_irq
from utime import sleep_ms
import distance


def reset_counts():
    """Set both encoder counts in distance.py to zero (interrupts off)."""
    state = disable_irq()
    distance.leftCount = 0
    distance.rightCount = 0
    enable_irq(state)


def read_counts():
    """Return (left, right) counts, copied at the same moment."""
    state = disable_irq()
    left = distance.leftCount
    right = distance.rightCount
    enable_irq(state)
    return left, right


def _set_directions(mode):
    """Set motor directions to match a real move: "turn" or "forward"."""
    if mode == "turn":
        # Same directions as distance.turn_right()
        distance.AIN1.value(1)   # Right wheel (Motor A): reverse
        distance.AIN2.value(0)
        distance.BIN1.value(1)   # Left wheel (Motor B): forward
        distance.BIN2.value(0)
    elif mode == "forward":
        # Same directions as distance.forward()
        distance.AIN1.value(0)   # Right wheel (Motor A): forward
        distance.AIN2.value(1)
        distance.BIN1.value(1)   # Left wheel (Motor B): forward
        distance.BIN2.value(0)
    else:
        raise ValueError('mode must be "turn" or "forward"')


def speed_check(mode="turn", duty=20000, settle_ms=500, measure_ms=1000):
    """Run both wheels at one duty and print pulses/s for each wheel.

    I wait settle_ms first so the wheels reach a steady speed,
    then count pulses for measure_ms.
    """
    if not isinstance(duty, int) or not 0 < duty <= 65535:
        raise ValueError("duty must be 1..65535")

    distance.stop()
    sleep_ms(300)

    try:
        # PWM off while directions change (same pattern as turn_right)
        distance.PWMA.duty_u16(0)
        distance.PWMB.duty_u16(0)
        _set_directions(mode)

        # Same duty to both wheels, exactly like the real code does
        distance.PWMA.duty_u16(duty)
        distance.PWMB.duty_u16(duty)

        sleep_ms(settle_ms)       # let both wheels reach steady speed
        reset_counts()            # start counting only after spin-up
        sleep_ms(measure_ms)      # fixed measurement window
        left, right = read_counts()
    finally:
        distance.stop()           # always stop, even after Ctrl + C

    left_rate = left * 1000 / measure_ms
    right_rate = right * 1000 / measure_ms

    print("Mode:", mode, "| duty:", duty)
    print("  Left  pulses/s:", round(left_rate, 1),
          "| rev/s:", round(left_rate / distance.leftPPR, 3))
    print("  Right pulses/s:", round(right_rate, 1),
          "| rev/s:", round(right_rate / distance.rightPPR, 3))
    if right > 0:
        print("  Left/Right ratio:", round(left / right, 3))
    else:
        print("  Right wheel gave 0 pulses (stalled or encoder not counting)")

    return left_rate, right_rate


def run_all(trials=3):
    """Run the turn test and the forward test, a few trials each."""
    for mode, duty in (("turn", 20000), ("forward", 45000)):
        for i in range(trials):
            print("--- Trial", i + 1)
            speed_check(mode, duty)
            sleep_ms(500)
    print("Speed check finished")
