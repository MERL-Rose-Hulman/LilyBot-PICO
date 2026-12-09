# main.py: runs automatically every time the Pico powers up.
# Right now it starts the obstacle-avoidance demo.
import obstacle_avoid

obstacle_avoid.run(start_delay_ms=3000)   # 3 s to set the robot down
