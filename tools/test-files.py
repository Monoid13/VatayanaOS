"""Check scripts and assets without starting any desktop services."""
import json
import subprocess
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from PIL import Image

root = Path(__file__).resolve().parents[1]
counts = Counter()
for path in [*(root / "overlay").rglob("*"), *(root / "tools").glob("*"), *root.glob("*.sh")]:
    if not path.is_file():
        continue
    suffix = path.suffix.lower()
    if suffix in (".xml", ".svg", ".xbel", ".policy", ".xcd", ".rc"):
        ET.parse(path)
    elif suffix == ".json":
        json.loads(path.read_bytes())
    elif suffix in (".png", ".jpg", ".jpeg"):
        with Image.open(path) as image:
            image.load()
    else:
        with path.open("rb") as stream:
            first = stream.readline(100)
        if suffix == ".py" or first.startswith(b"#!/usr/bin/python3"):
            compile(path.read_bytes(), str(path), "exec")
            suffix = "Python"
        elif suffix == ".sh" or first.startswith(b"#!/bin/sh"):
            subprocess.run(["sh", "-n", path], check=True)
            suffix = "shell"
        else:
            continue
    counts[suffix] += 1

print("Checked", dict(counts))
