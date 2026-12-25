#!/usr/bin/python3
"""Swipes on a pretend touchpad, to try the desktop in a virtual machine. Run it inside, as the administrator:

  pretend-touchpad.py 3 up 3 down 4 left      fingers and direction, one swipe after the other
"""
import fcntl
import os
import struct
import sys
import time

SYN, KEY, ABS = 0, 1, 3
LEFT, TOUCH = 0x110, 0x14a
FINGERS = {1: 0x145, 2: 0x14d, 3: 0x14e, 4: 0x14f}      # BTN_TOOL_FINGER, DOUBLETAP, TRIPLETAP, QUADTAP
X, Y, SLOT, MT_X, MT_Y, TRACKING = 0, 1, 0x2f, 0x35, 0x36, 0x39
WAYS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}

todo = [(int(n), WAYS[way]) for n, way in zip(sys.argv[1::2], sys.argv[2::2], strict=True)]
pad = os.open("/dev/uinput", os.O_WRONLY)
for request, numbers in ((0x40045564, (KEY, ABS)), (0x40045565, (LEFT, TOUCH, *FINGERS.values())), (0x4004556e, (0, 2))):   # what it is: a touchpad
    for number in numbers:
        fcntl.ioctl(pad, request, number)
for axis, most, per_mm in ((X, 1000, 10), (Y, 700, 10), (SLOT, 4, 0), (MT_X, 1000, 10), (MT_Y, 700, 10), (TRACKING, 65535, 0)):
    fcntl.ioctl(pad, 0x401c5504, struct.pack("HxxiiiiiI", axis, 0, 0, most, 0, 0, per_mm))
fcntl.ioctl(pad, 0x405c5503, struct.pack("HHHH80sI", 3, 1, 1, 1, b"Pretend touchpad", 0))
fcntl.ioctl(pad, 0x5501)
time.sleep(3)                                           # until the desktop has noticed it


def send(*events):
    for kind, code, value in (*events, (SYN, 0, 0)):
        os.write(pad, struct.pack("qqHHi", 0, 0, kind, code, value))
    time.sleep(0.015)


mark = 0
for count, (dx, dy) in todo:
    for step in range(31):
        events = []
        for finger in range(count):
            x, y = 300 + 130 * finger + 8 * dx * step, 350 + 8 * dy * step
            mark += step == 0
            events += [(ABS, SLOT, finger), *([(ABS, TRACKING, mark)] if step == 0 else []), (ABS, MT_X, x), (ABS, MT_Y, y)]
        if step == 0:
            events += [(KEY, TOUCH, 1), (KEY, FINGERS[count], 1)]
        send(*events, (ABS, X, 300 + 8 * dx * step), (ABS, Y, 350 + 8 * dy * step))
    send(*(e for finger in range(count) for e in ((ABS, SLOT, finger), (ABS, TRACKING, -1))), (KEY, TOUCH, 0), (KEY, FINGERS[count], 0))
    time.sleep(2)
fcntl.ioctl(pad, 0x5502)
