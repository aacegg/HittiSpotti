#!/usr/bin/env python3
"""Biisikysymysten pisteiden viilaus -> data/korjaukset/yl4-biisipisteet.json (käsin koottu)."""
import json
from pathlib import Path
T = Path(__file__).resolve().parent
J = {"lisaa": {}, "alias": {
  "biisit-eppu-normaali": {"Vuonna 85": ["vuonna kasiviis", "vuonna kaheksanviis", "vuonna kahdeksan viisi"]},
  "bm-coldplay": {"feelslikeimfallinginlove": ["feels like im falling in love", "feels like I'm falling in love"]},
  "bm-the-rolling-stones": {"Paint It, Black": ["painted black"]},
  "bm-whitney-houston": {"I Wanna Dance With Somebody": ["I Wanna Dance with Somebody (Who Loves Me)", "I wanna dance with somebody who loves me"]},
  "bm-ac-dc": {"For Those About to Rock (We Salute You)": ["For Those About to Rock"]},
 }, "suosio": {}, "pois": {
  "bm-whitney-houston": ["I Wanna Dance with Somebody (Who Loves Me)"],
  "bm-ac-dc": ["For Those About to Rock", "It's a Long Way to the Top (If You Wanna Wanna Rock 'N' Roll)"],
 }}
(T.parent / "data/korjaukset/yl4-biisipisteet.json").write_text(json.dumps(J, ensure_ascii=False, indent=1))
