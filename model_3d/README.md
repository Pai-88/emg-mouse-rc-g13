# EMG mouse in 3D

A full Blender model of our five-channel muscle-controlled mouse: three breadboards, an Arduino Leonardo, the +/-12 V supply, a laptop, and a person wearing the electrodes with every lead connected. Everything is at true scale, and every component sits in the hole it uses in the real layout.

![The complete setup](renders/01_setup.png)

![Camera flight from the bench to the shoulder](renders/flythrough.gif)

[Fly-through video](renders/flythrough.mp4)

| | |
|---|---|
| ![Bench from above](renders/02_bench_top.png) | ![Boards](renders/08_boards_low.png) |
| ![Arduino Leonardo](renders/05_leonardo.png) | ![Supply module](renders/07_power_module.png) |
| ![Inner forearm electrodes](renders/10_forearm.png) | ![Outer arm electrodes](renders/14_outer_arm.png) |
| ![Shoulder electrodes](renders/15_shoulder.png) | ![Triceps electrodes](renders/16_triceps.png) |

Added 22 December 2026, after the demo.

## What is connected where

Hole names are the ones printed on the board. Columns count up from right to left.

| Pin | Action | Muscle (left arm) | Board | Electrodes in | Output |
|---|---|---|---|---|---|
| A0 | click | biceps | 1 | h34, h35 | e23 |
| A1 | right | inner forearm | 2 | h55, h56 | f12 |
| A2 | left | outer forearm | 2 | h47, h48 | e12 |
| A3 | up | side of shoulder | 3 | h55, h56 | f12 |
| A4 | down | triceps | 3 | h47, h48 | e12 |

- Reference electrode (driven right leg output): bony point of the elbow, board 1 hole j48.
- Supply into board 1: +12 V at e59, 0 V on the top outer rail at column 59, -12 V at f59.
- Arduino GND: top outer rail of board 1, column 19.
- D2 to GND on the Leonardo is the arming link.

Board 1 carries one channel plus the driven right leg stage. Boards 2 and 3 carry two channels each.

![Board 1](renders/11_B1_top.png)
![Board 2](renders/12_B2_top.png)
![Board 3](renders/13_B3_top.png)

## Wiring check

`data/check_layout.py` traces every strip, rail and jumper in the model and compares the result with the circuit net list.

```
python3 data/check_layout.py
```

Result: 129 nets, 486 pins, 0 opens, 0 shorts, and no hole used twice. This checks the drawing against the net list. It is not a measurement of the physical boards.

## Where the model differs from the bench

- The lab bench had four boards on the table. This model is the tidy version: three boards, 1 + 2 + 2 channels. Which channel goes to which board is therefore a choice made for this model, except A2 on board 2.
- Wires are laid straight and flat. The hand-built boards were messier.
- The supply module was sized from a photo, so its outline is approximate.
- The person is a generic anatomical figure, not a portrait. Lead lengths and the laptop screen are illustrative.
- The series resistors that the design puts in the electrode leads (R1 and R2 on each channel, R15 on the reference) are not drawn. They are part of the circuit and must be fitted.

## Open or rebuild it

Open `models/emg_mouse.blend` in Blender 5.2 or later. Cameras are named after the images in `renders/`.

```
blender -b --factory-startup -P blender/build_scene.py
blender -b models/emg_mouse.blend -P blender/render.py -- --only 01 --scale 50
blender -b models/emg_mouse.blend -P blender/flythrough.py -- --out frames
```

| Folder | Contents |
|---|---|
| `data/` | hole-by-hole layout, net list, electrode positions, wiring check |
| `blender/` | scripts that build the boards, parts, person and cameras |
| `models/` | the finished scene and the upper-body skin mesh |
| `textures/` | Leonardo board art and laptop screen |
| `renders/` | finished images and the fly-through |

`blender/extract_body.py` is only needed to regenerate the skin mesh, and requires the Z-Anatomy `Startup.blend`.

## Safety

This is a picture of a student project, not a medical device or a build guide for one. With electrodes on a person, run the whole system from batteries, keep the laptop unplugged, and connect no bench instruments.

## Credits

Circuit designed by Paing and team.

The body mesh comes from [Z-Anatomy](https://www.z-anatomy.com), which is based on [BodyParts3D](https://lifesciencedb.jp/bp3d/) (The Database Center for Life Science). It is licensed CC BY-SA 4.0 and was modified here: welded, posed, and given clothes, hair and materials. The files in `models/` and `renders/` that contain it are shared under the same licence. See `LICENSE-models.md`.

Arduino and Leonardo are trademarks of Arduino. The board is drawn here for illustration only.
