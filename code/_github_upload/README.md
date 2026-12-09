# LilyBot (Pico W): encoders, sonar, and P control

MicroPython code for the Raspberry Pi Pico W version of LilyBot, written by Seungjun (Jun) Park in Dr. Carlotta Berry's lab at Rose-Hulman. It builds on the original LilyBot-PICO code in this repository's `code/` folder.

## What it does
- **Encoder-based moves:** drive a set distance (`move_feet`) and make 90-degree pivot turns (`turn_right`) by counting wheel encoder pulses.
- **Obstacle avoidance:** drive forward, ping the HC-SR04 every 70 ms, and when something is closer than 20 cm, stop, back up, turn right, and keep going.
- **Straight-line P control:** compare the left and right encoder counts and adjust each motor's PWM so the robot drives straighter.

## Hardware and pins
| Part | Pico W pins |
|---|---|
| TB6612 Motor A (right wheel) | PWMA GP28, AIN1 GP26, AIN2 GP27 |
| TB6612 Motor B (left wheel) | PWMB GP20, BIN1 GP22, BIN2 GP21 |
| Hall-effect encoders | left GP15, right GP14 (pull-up, falling edge) |
| HC-SR04 ultrasonic | trigger GP3, echo GP2 |

Echo is a 5 V signal, so use a voltage divider or level shifter before GP2 (the Pico is 3.3 V).
Measured values: 193 / 192 pulses per revolution (left / right), wheel diameter 6.3 cm, track width 18.6 cm.

## Files
| File | What it is |
|---|---|
| `distance.py` | Motion library: motors, encoders, `move_feet()`, `turn_right()` |
| `ultrasonic.py` | `get_distance_cm()` for the HC-SR04 |
| `obstacle_avoid.py` | Obstacle-avoidance loop with P control |
| `main.py` | Runs on power-up (starts obstacle avoidance) |
| `main_sensor.py` | Same demo, run on demand |
| `main_square.py` | Drives a 2 ft square |
| `main_turn.py` | One 90-degree turn per power-up, logs encoder counts |
| `encoder.py` | Measure pulses per revolution by hand |
| `speed_check.py` | Compare left vs right wheel speed at the same PWM |
| `sonar_test.py` | Print sensor distance readings |
| `motortest.py` | Spin each motor alone |

## How to run
1. Copy all the `.py` files to the Pico W (for example with the MicroPico extension in VS Code).
2. Lift the wheels off the table for the first test.
3. In the REPL: `import obstacle_avoid; obstacle_avoid.run()`. Or rename the demo you want to `main.py` so it runs on power-up.

## How each part works
- **countLeft() / countRight():** Every encoder pulse adds 1. They are tiny on purpose, because they run as interrupts.
- **move_feet(feet):** Feet -> cm -> wheel turns -> pulses. Each wheel gets its own target and stops on its own, because the two motors don't spin at exactly the same speed. A calibration factor from floor tests (0.97277) corrects the gap between math and reality.
- **turn_right(degrees):** Pivot turn (left wheel forward, right wheel backward). Each wheel's arc is pi x track width x degrees / 360, turned into pulses. With TURN_CALIBRATION 0.92, 90-degree turns come out very close to 90 degrees.
- **get_distance_cm():** Measures how long Echo stays HIGH, converts it to cm (divide by 2 for the round trip), and returns None for missing or out-of-range readings.
- **run():** Uses time checks instead of long sleeps, so pinging and wheel control share one loop. Safety limits stop the robot after 60 s or after 15 bad sensor readings in a row.
- **straight_correction():** A P controller: error = right count - left count, and the correction (KP x error, limited to 8000) speeds up the slower wheel and slows the faster one.

## Status
- Tested: 2 ft straight moves, 90-degree turns with calibration, and obstacle avoidance with the robot held up by hand.
- Next: floor tests of obstacle avoidance, tuning the P controller, then PI/PID speed control.
