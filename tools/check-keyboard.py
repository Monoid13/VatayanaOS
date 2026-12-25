#!/usr/bin/python3 -I
"""Loads real keyboards with the rules in /etc/xkb. build.sh runs this inside the finished system.

A mistake in those rules leaves everyone without a keyboard, also on the sign-in screen, so the build stops.
"""
import ctypes
import sys

lib = ctypes.CDLL("libxkbcommon.so.0")
lib.xkb_context_new.restype = lib.xkb_keymap_new_from_names.restype = ctypes.c_void_p


class Names(ctypes.Structure):
    _fields_ = [(name, ctypes.c_char_p) for name in ("rules", "model", "layout", "variant", "options")]


context = ctypes.c_void_p(lib.xkb_context_new(0))
broken = [f"{layout} {options}" for layout in ("us", "gb", "de", "es", "fr", "cn", "ru", "us,de")
          for options in ("", "fkeys:basic_13-24,vatayana:copilot")
          if not lib.xkb_keymap_new_from_names(
              context, ctypes.byref(Names(None, b"pc105", layout.encode(), b"", options.encode())), 0)]
sys.exit(f"These keyboards don't work: {'; '.join(broken)}" if broken else 0)
