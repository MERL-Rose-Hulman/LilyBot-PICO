# main_square.py: drive a 2 ft x 2 ft square.
# Four times: go straight 2 ft, stop, turn right 90 degrees.
from utime import sleep_ms
import distance

sleep_ms(5000)   # 5 s to put the robot on the floor

distance.move_feet(2)
distance.stop()
distance.turn_right(90)

distance.move_feet(2)
distance.stop()
distance.turn_right(90)

distance.move_feet(2)
distance.stop()
distance.turn_right(90)

distance.move_feet(2)
distance.stop()
distance.turn_right(90)

print("LilyBot ready for ultrasonic testing!")
