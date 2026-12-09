# sonar_test.py: print the ultrasonic distance 10 times a second.
# Good first check that the sensor wiring works. Stop it with Ctrl + C.
from utime import sleep_ms
from ultrasonic import get_distance_cm

print("Ultrasonic sensor test started!")

try:
    while True:
        distance = get_distance_cm()

        if distance is None:
            print("No valid echo")
        else:
            print("Distance:", round(distance, 2), "cm")

        sleep_ms(100)

except KeyboardInterrupt:
    print("Sensor test stopped")
