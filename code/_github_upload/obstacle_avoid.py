# obstacle_avoid.py
# LilyBot drives forward and pings the HC-SR04 sensor every PING_MS.
# When something is closer than STOP_CM, it stops, backs up a little,
# turns right 90 degrees, and drives again.
# While driving, a simple P controller keeps the left and right wheels matched.
#
# Uses distance.py (motors, encoders, turn_right) and ultrasonic.py (get_distance_cm).
# Run it from the REPL:  >>> import obstacle_avoid; obstacle_avoid.run()

from utime import sleep_ms, ticks_ms, ticks_diff
from machine import disable_irq, enable_irq
import distance
import ultrasonic
from ultrasonic import get_distance_cm

# ---- Settings (easy to change while testing) ----
STOP_CM = 20          # obstacle closer than this -> avoid it
CONFIRM = 2           # need this many close readings in a row (filters noise)
PING_MS = 70          # HC-SR04 needs >60 ms between pings so old echoes die out
MAX_NO_ECHO = 15      # safety: this many bad readings in a row (~1 s) -> stop
CRUISE_DUTY = 43000   # a bit slower than 45000, so the robot stops sooner
RUN_TIME_MS = 60000   # safety: the whole program stops after 60 s

# ---- Straight-line P control ----
# Without feedback the robot slowly curves, because one motor is a little weaker.
# So I compare the two encoder counts and fix the duty a little every CTRL_MS.
USE_STRAIGHT_P = True # set False to compare with plain open-loop driving
KP = 400              # duty change per pulse of difference
MAX_CORR = 8000       # never change a wheel's duty by more than this
CTRL_MS = 50          # how often the correction runs


def start_forward():
    """Zero both encoder counts, then drive forward.

    I reset the counts here so the P controller starts from 'no error'
    every time the robot starts driving again.
    """
    state = disable_irq()
    distance.leftCount = 0
    distance.rightCount = 0
    enable_irq(state)
    distance.forward()


def straight_correction():
    """One step of P control: speed up the wheel that is behind.

    error = right count - left count.
    error > 0 means the right wheel is ahead, so the robot is curving left.
    Then I give the left wheel more duty and the right wheel less.
    Returns (error, left_duty, right_duty) so I can print them.
    """
    state = disable_irq()
    left = distance.leftCount
    right = distance.rightCount
    enable_irq(state)
    error = right - left
    corr = max(-MAX_CORR, min(MAX_CORR, KP * error))     # P term, with a limit
    left_duty = max(0, min(65535, CRUISE_DUTY + corr))   # speed up left
    right_duty = max(0, min(65535, CRUISE_DUTY - corr))  # slow down right
    distance.PWMB.duty_u16(left_duty)    # PWMB = left motor
    distance.PWMA.duty_u16(right_duty)   # PWMA = right motor
    return error, left_duty, right_duty


def back_up(ms=300, duty=25000):
    """Drive both wheels backward for a short time, then brake.

    This gives the robot room to turn without hitting the obstacle.
    """
    distance.AIN1.value(1); distance.AIN2.value(0)   # right: reverse
    distance.BIN1.value(0); distance.BIN2.value(1)   # left: reverse
    distance.PWMA.duty_u16(duty)
    distance.PWMB.duty_u16(duty)
    sleep_ms(ms)
    distance.stop()


def run(start_delay_ms=3000):
    """Main loop: drive, ping, avoid, and keep the wheels matched.

    I don't use long sleeps here. Instead I check the time with ticks_ms(),
    so pinging and P control can both run in the same loop.
    """
    distance.motorSpeed = CRUISE_DUTY   # forward() reads this value
    distance.stop()
    print("Obstacle avoid: starting in", start_delay_ms, "ms")
    sleep_ms(start_delay_ms)

    start = ticks_ms()
    last_ping = ticks_ms()
    last_ctrl = ticks_ms()
    close_count = 0
    no_echo = 0
    avoids = 0

    try:
        start_forward()
        while ticks_diff(ticks_ms(), start) < RUN_TIME_MS:
            now = ticks_ms()

            # 1. Ping only every PING_MS
            if ticks_diff(now, last_ping) >= PING_MS:
                last_ping = now
                d = get_distance_cm()      # waits at most ~30 ms

                if d is None:
                    no_echo += 1
                    close_count = 0        # a missing echo counts as "clear"
                    # getattr: works even if ultrasonic.py has no last_status
                    print("no valid reading:", getattr(ultrasonic, "last_status", "?"),
                          "| in a row", no_echo)
                    if no_echo >= MAX_NO_ECHO:
                        print("!!! Sensor gives no readings (power? wiring?). Stopping.")
                        break
                else:
                    no_echo = 0
                    if d < STOP_CM:
                        close_count += 1
                    else:
                        close_count = 0
                    print("d =", round(d, 1), "| close", close_count)

                    # 2. Obstacle confirmed -> avoid it, then drive again
                    if close_count >= CONFIRM:
                        avoids += 1
                        print(">>> Obstacle", avoids, "at", round(d, 1), "cm: stop, back up, turn right")
                        distance.stop()
                        sleep_ms(200)
                        back_up()
                        distance.turn_right(90)
                        close_count = 0
                        start_forward()
                        last_ping = ticks_ms()

            # 3. Keep the wheels matched (every CTRL_MS, between pings)
            if USE_STRAIGHT_P and ticks_diff(now, last_ctrl) >= CTRL_MS:
                last_ctrl = now
                err, ld, rd = straight_correction()
                print("err", err, "| L duty", ld, "| R duty", rd)

            sleep_ms(5)   # short pause so the loop doesn't spin at full speed
    finally:
        distance.stop()    # motors always stop, even on Ctrl + C or an error
        print("Stopped. Obstacles avoided:", avoids)
