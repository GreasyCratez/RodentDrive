"""Rodent Drive face geometry, shared by the painter (face_paint.py) and the 3D bake (render_pedal.py). No dependencies.

Face units: 370 wide x 460 tall (one unit = 0.01 inch), origin top left: a RAT-style stompbox seen straight down, the
three big knobs across the top, the word in the middle, the LED, the footswitch below. Our own layout.
Model space (Blender): inches, x to the right, y to the back (top of the pedal), z up, origin under the box's centre.
"""
FW, FH = 370, 460
PED_W = 3.70                         # inches across
PED_L = 4.60                         # inches long
PED_H = 1.45                         # box height
UNIT = PED_W / FW                    # inches per face unit

KNOB_R = 29                          # face units
KNOBS = {"Distortion": (68, 84), "Filter": (185, 84), "Volume": (302, 84)}
LED = (185, 330)
LED_R = 8.0
FS = (185, 392)                      # footswitch
SCREWS = [(24, 24), (346, 24), (24, 436), (346, 436)]
JACK_V = 372                         # the side jacks, face units from the top


def model_xy(u, v):
    """Face units -> model x, y."""
    return (u - FW / 2.0) * UNIT, (FH / 2.0 - v) * UNIT
