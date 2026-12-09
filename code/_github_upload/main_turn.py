# main_turn.py: untethered floor turn test (one 90-degree turn per power-up).
# I used this as main.py so the robot could run without the USB cable
# pulling on it. Each run saves its counts to turn_log.txt on the Pico.
# To read the log later, plug in USB and type in the REPL:
#   print(open("turn_log.txt").read())
from machine import Pin
from utime import sleep_ms
import distance

led = Pin("LED", Pin.OUT)      # Pico W on-board LED

distance.stop()                # make sure motors are off at power-up
led.on()                       # LED ON = 3 s to place the robot on the tape line
sleep_ms(3000)
led.off()

try:
    distance.turn_right(90)
finally:
    distance.stop()            # motors always stop, even after an error

# Save the final counts (append mode: each power-up adds one line)
left = distance.leftCount
right = distance.rightCount
with open("turn_log.txt", "a") as f:
    f.write("L {} R {} | L coast {} R coast {}\n".format(
        left, right, left - 131, right - 130))   # 131 / 130 = turn targets with TURN_CALIBRATION 0.92

# Blink 3 times = result saved; now measure the angle
for _ in range(3):
    led.on(); sleep_ms(200)
    led.off(); sleep_ms(200)
