# distance.py
# LilyBot motion library: motor control + wheel encoders.
# It drives straight for a set distance and does pivot turns, and it uses
# the Hall-effect encoders to count how far each wheel has turned.

from machine import Pin, PWM, disable_irq, enable_irq
from utime import sleep_ms, ticks_ms, ticks_diff
from math import pi

# ---- Motors (TB6612 driver) ----
# Motor A is the RIGHT wheel, Motor B is the LEFT wheel.
PWMA = PWM(Pin(28))     # right motor speed
AIN2 = Pin(27, Pin.OUT)
AIN1 = Pin(26, Pin.OUT)

BIN1 = Pin(22, Pin.OUT) # left motor direction
BIN2 = Pin(21, Pin.OUT)
PWMB = PWM(Pin(20))     # left motor speed

PWMA.freq(60)
PWMB.freq(60)

# Duty for straight moves (0-65535). Other files can change this before forward().
motorSpeed = 45000

# ---- Encoders ----
leftEncoder = Pin(15, Pin.IN, Pin.PULL_UP)    # LEFT wheel = GP15
rightEncoder = Pin(14, Pin.IN, Pin.PULL_UP)   # RIGHT wheel = GP14

# Pulses per wheel revolution. I measured each wheel by hand,
# and they are slightly different.
leftPPR = 193
rightPPR = 192

wheelDiameter = 6.3     # cm
TRACK_WIDTH_CM = 18.6   # distance between the two wheels
rightCount = 0
leftCount = 0

# Calibration factors I found from floor tests.
# The math alone is never perfect (wheel slip, motor coasting after stop),
# so I scale the encoder targets to match what the robot really does.
DISTANCE_CALIBRATION = 0.97277
TURN_CALIBRATION = 0.92   # with this, 90-degree turns come out very close to 90


def countLeft(pin):
    """Interrupt handler: add one pulse for the left wheel.

    I keep it tiny on purpose, because an interrupt should finish fast.
    """
    global leftCount
    leftCount += 1

def countRight(pin):
    """Interrupt handler: add one pulse for the right wheel."""
    global rightCount
    rightCount += 1

# Call the counters on every falling edge from the encoders.
leftEncoder.irq(
    trigger=Pin.IRQ_FALLING,
    handler=countLeft
)

rightEncoder.irq(
    trigger=Pin.IRQ_FALLING,
    handler=countRight
)


def forward():
    """Drive both wheels forward at motorSpeed."""
    # Right wheel (Motor A)
    AIN1.value(0)
    AIN2.value(1)

    # Left wheel (Motor B)
    BIN1.value(1)
    BIN2.value(0)

    PWMA.duty_u16(motorSpeed)
    PWMB.duty_u16(motorSpeed)

def stopLeft():
    """Brake the left wheel (both inputs HIGH = short brake on the TB6612)."""
    BIN1.value(1)
    BIN2.value(1)
    PWMB.duty_u16(65535)


def stopRight():
    """Brake the right wheel."""
    AIN1.value(1)
    AIN2.value(1)
    PWMA.duty_u16(65535)


def stop():
    """Brake both wheels."""
    stopLeft()
    stopRight()


def move_feet(feet):
    """Drive straight for a distance in feet, using the encoders.

    I give each wheel its own pulse target and stop each wheel on its own,
    because the two motors don't spin at exactly the same speed.
    """
    global leftCount, rightCount

    # Feet -> cm -> wheel revolutions -> encoder pulses
    distance_cm = feet * 30.48
    circumference = pi * wheelDiameter
    revolutions = distance_cm / circumference

    leftTarget = round(
        revolutions * leftPPR * DISTANCE_CALIBRATION
    )

    rightTarget = round(
        revolutions * rightPPR * DISTANCE_CALIBRATION
    )

    if leftTarget <= 0 or rightTarget <= 0:
        raise ValueError("Distance must be positive")

    # Reset the counts with interrupts off, so an encoder pulse
    # can't sneak in while I'm writing them.
    stop()
    state = disable_irq()
    leftCount = 0
    rightCount = 0
    enable_irq(state)

    print("Left target:", leftTarget)
    print("Right target:", rightTarget)

    leftDone = False
    rightDone = False
    start = ticks_ms()
    leftStopTime = None
    rightStopTime = None

    try:
        forward()

        lastPrint = ticks_ms()

        while not (leftDone and rightDone):

            # Copy both counts at the same moment
            state = disable_irq()
            left = leftCount
            right = rightCount
            enable_irq(state)

            # Each wheel stops as soon as it reaches its own target
            if left >= leftTarget and not leftDone:
                stopLeft()
                leftDone = True
                leftStopTime = ticks_diff(ticks_ms(), start)
                print("LEFT STOP:", leftStopTime, "ms")

            if right >= rightTarget and not rightDone:
                stopRight()
                rightDone = True
                rightStopTime = ticks_diff(ticks_ms(), start)
                print("RIGHT STOP:", rightStopTime, "ms")

            # Print counts every 250 ms (not every loop, so printing doesn't slow it down)
            if ticks_diff(ticks_ms(), lastPrint) >= 250:
                print("Left:", left, "Right:", right)
                lastPrint = ticks_ms()

            # Safety: never drive longer than 20 s
            if ticks_diff(ticks_ms(), start) > 20000:
                print("Timeout!")
                break

            sleep_ms(5)

    finally:
        stop()   # motors always stop, even after an error or Ctrl + C

    # Wait for the wheels to finish rolling, then report the real distance
    sleep_ms(300)

    leftDistance = (leftCount / leftPPR) * circumference
    rightDistance = (rightCount / rightPPR) * circumference

    print("Left distance:", round(leftDistance, 2), "cm")
    print("Right distance:", round(rightDistance, 2), "cm")
    print("Average distance:", round((leftDistance + rightDistance) / 2, 2), "cm")

    print("Final left pulses:", leftCount)
    print("Final right pulses:", rightCount)
    print("Movement completed")


def turn_right(degrees=90, turn_speed=20000, timeout_ms=8000):
    """Pivot right in place: left wheel forward, right wheel backward.

    In a pivot turn each wheel travels along a circle with the track width
    as its diameter, so the arc for one wheel is pi * W * degrees / 360.
    I turn that arc into encoder pulses, then stop each wheel at its target.
    """
    global leftCount, rightCount

    if not 0 < degrees <= 180:
        raise ValueError("Turn angle must be 0 to 180 degrees")

    arc_cm = pi * TRACK_WIDTH_CM * degrees / 360
    revolutions = arc_cm / (pi * wheelDiameter)
    leftTarget = round(revolutions * leftPPR * TURN_CALIBRATION)
    rightTarget = round(revolutions * rightPPR * TURN_CALIBRATION)

    print("Turning right:", degrees, "degrees")
    print("Left target:", leftTarget, "| Right target:", rightTarget)

    stop()
    sleep_ms(250)
    state = disable_irq()
    try:
        leftCount = 0
        rightCount = 0
    finally:
        enable_irq(state)

    leftDone = False
    rightDone = False
    leftStopTime = None    # ms after start when each wheel was told to stop
    rightStopTime = None
    leftAtStop = None      # encoder count at that moment
    rightAtStop = None

    start = ticks_ms()
    try:
        # Speed to 0 first, then change direction, then speed up
        PWMA.duty_u16(0)
        PWMB.duty_u16(0)
        AIN1.value(1); AIN2.value(0)   # right: reverse
        BIN1.value(1); BIN2.value(0)   # left: forward
        PWMA.duty_u16(turn_speed)
        PWMB.duty_u16(turn_speed)

        while not (leftDone and rightDone):
            state = disable_irq()
            try:
                left = leftCount
                right = rightCount
            finally:
                enable_irq(state)

            if not leftDone and left >= leftTarget:
                stopLeft()
                leftDone = True
                leftStopTime = ticks_diff(ticks_ms(), start)
                leftAtStop = left

            if not rightDone and right >= rightTarget:
                stopRight()
                rightDone = True
                rightStopTime = ticks_diff(ticks_ms(), start)
                rightAtStop = right

            if ticks_diff(ticks_ms(), start) >= timeout_ms:
                print("Turn timeout!")
                break
            sleep_ms(5)
    finally:
        stop()

    sleep_ms(300)   # let the wheels finish rolling, then read final counts

    # Angle the encoders think we turned.
    # One pulse moves a wheel pi*D/PPR cm, and each cm of wheel travel
    # turns the robot by (1 / W) radians -> convert to degrees.
    degL = (pi * wheelDiameter / leftPPR) / TRACK_WIDTH_CM * 180 / pi
    degR = (pi * wheelDiameter / rightPPR) / TRACK_WIDTH_CM * 180 / pi
    predicted = leftCount * degL + rightCount * degR

    # "coast" = pulses after the stop command, "over target" = overshoot
    print("Final left pulses:", leftCount, "| Final right pulses:", rightCount)
    if (leftAtStop is not None and rightAtStop is not None
            and leftStopTime is not None and rightStopTime is not None):
        print("LEFT : stop", leftStopTime, "ms | at stop", leftAtStop,
              "| coast", leftCount - leftAtStop, "| over target", leftCount - leftTarget)
        print("RIGHT: stop", rightStopTime, "ms | at stop", rightAtStop,
              "| coast", rightCount - rightAtStop, "| over target", rightCount - rightTarget)
        print("L stop - R stop:", leftStopTime - rightStopTime, "ms")
    print("Predicted angle:", round(predicted, 1), "deg")
    print("Turn finished")
