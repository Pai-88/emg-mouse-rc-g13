# EMG mouse: 5 degrees of freedom from one arm

MPHY0010 Scenario 4 "Regaining Control", group RC Dec G13 (Paing Hein Htet, Soby Elankeeran, Ewa Buslowska), 14 to 18 Dec 2026.

Surface EMG from five arm muscles drives a computer mouse: up, down, left, right and click. Each muscle has its own analogue channel (INA129 in-amp, TL084 gain and filtering, precision full-wave rectifier, 3.6 Hz envelope). An Arduino Leonardo reads the five envelopes and acts as a USB mouse.

## Repository

| Folder | What is in it |
|---|---|
| `firmware/EMG_Mouse/` | Demo firmware (Arduino IDE sketch). The commit history shows each version from 2 channels to the final 5-channel version. |
| `firmware/tests/` | Test sketches: read all pins as volts, test one channel at a time. |
| `hardware/` | KiCad schematic of all five channels (Rev D) and a PDF of it. |
| `docs/` | Firmware flowchart, signals-and-systems figures and control block diagrams (both updated to the final firmware 22 Dec 2026), bench results. |
| `model_3d/` | True-scale Blender model of the full setup, renders and a fly-through (added 22 Dec 2026, after the demo). |
| `analysis/` | Signals and systems, control and Monte Carlo on the final values, with animations (added 22 Dec 2026, after the demo). |

## Channels (firmware order)

| Pin | Action | Muscle |
|---|---|---|
| A0 | Left click | Biceps |
| A1 | Cursor right | Wrist flexors |
| A2 | Cursor left | Wrist extensors |
| A3 | Cursor up | Side of shoulder (middle deltoid) |
| A4 | Cursor down | Triceps |

## Using the firmware

1. Open `firmware/EMG_Mouse/EMG_Mouse.ino` in the Arduino IDE, board "Arduino Leonardo", and upload.
2. Relax for 2 s after upload or reset: the sketch measures each channel's rest level.
3. Short D2 to GND to arm the mouse. Remove the link to stop it at once.
4. Tune with the table at the top of the sketch (one column per channel: click, right, left, up, down). The Serial Monitor (115200 baud) prints the five smoothed values and the active channel every 250 ms.

## How the firmware works

Every 10 ms each channel is read (one discarded read, then 8 averaged), its rest level is subtracted, and it is smoothed with an exponential moving average. Each channel is divided by that muscle's own recent best squeeze, so all five share a 0 to 1 scale. The strongest channel above the on threshold wins, with hysteresis (on 0.35, off 0.20). The biceps channel presses the button after 40 ms; the others move the cursor at a speed proportional to the squeeze. See `docs/firmware_flowchart.png`.

## 3D model and analysis (added 22 Dec 2026, after the demo)

![Camera flight from the bench to the shoulder](model_3d/renders/flythrough.gif)

A tidy three-board version of the setup at true scale. Details and wiring check: [`model_3d/`](model_3d/README.md).

![One squeeze travelling through the channel](analysis/animations/01_signal_path.gif)

![Five muscles moving the cursor](analysis/animations/04_five_muscles_cursor.gif)

Everything in [`analysis/`](analysis/README.md) is simulation of the final circuit and firmware.

| Result | Nominal | 99 % of 10,000 random builds |
|---|---|---|
| Gain at 100 Hz | 920 | 891 to 949 |
| Low corner | 16.8 Hz | 15.2 to 18.6 Hz |
| High corner | 486 Hz | 455 to 516 Hz |

| | |
|---|---|
| ![Monte Carlo](analysis/animations/02_monte_carlo.gif) | ![Driven right leg gain](analysis/animations/03_driven_right_leg_gain.gif) |
| ![Smoothing](analysis/animations/05_smoothing_convolution.gif) | ![User in the loop](analysis/animations/06_user_in_the_loop.gif) |

![Five-channel block diagram](analysis/simulink/five_channels.png)

## Safety

Each electrode lead has 440 kohm in series and the reference has 2 Mohm, limiting fault current. The D2 link is a kill switch, the laptop ran on battery, and all electrodes stayed on one arm. The boards were powered from a 5 V mains adapter feeding the DC-DC that makes +/-12 V; that adapter is not medical grade and its isolation was not measured, so use battery power for any session on a person.

## AI use

Category 2 (UCL). The firmware was written with help from Claude (Anthropic), which also ran the circuit simulations and drew the figures. The group chose the design, built and tested the hardware, and tuned the firmware.
