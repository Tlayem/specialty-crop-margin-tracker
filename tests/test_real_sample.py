#!/usr/bin/env python3
"""Checks the parser against two real MARS responses saved on 20 Dec 2026:
Miami shipping-point vegetables (2396, MH_FV121) and Miami terminal vegetables (2311,
MH_FV020), both for 18 Dec 2026. Public-domain USDA AMS data. Run: python tests/test_real_sample.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from common import extract_results, normalize  # noqa: E402

D = Path(__file__).parent / "data"
sp = normalize(extract_results(json.loads((D / "MH_FV121_2026-12-18.json").read_text())), "shipping")
tm = normalize(extract_results(json.loads((D / "MH_FV020_2026-12-18.json").read_text())), "terminal")
key = lambda r: (r["commodity"], r["variety"], r["package"], r["origin"], r["env"], r["organic"], r["item_size"])
spk = {key(r): r["mid"] for r in sp}
matches = {key(r): (spk[key(r)], r["mid"]) for r in tm if key(r) in spk}

checks = [
    ("36 shipping rows read, 35 kept (one has no price)", len(sp) == 35),
    ("shipping origin read from district/comments, never blank", all(r["origin"] for r in sp)),
    ("terminal 'Arizona-California' becomes AZ-CA", any(r["origin"] == "AZ-CA" for r in tm)),
    ("terminal rows with appearance/quality notes or per-unit prices dropped",
     not any(r["commodity"] == "Turmeric" and r["mid"] == 5.0 for r in tm)),
    ("Peru asparagus jumbo 11 lb matches: f.o.b. 80.75 vs terminal 94.00",
     matches.get(("Asparagus", "", "11 lb cartons bunched", "Peru", "", False, "jumbo")) == (80.75, 94.0)),
    ("organic Peru ginger matches: 28.00 vs 30.00",
     matches.get(("Ginger Root", "", "30 lb cartons", "Peru", "", True, "")) == (28.0, 30.0)),
]
for name, ok in checks:
    print(("PASS " if ok else "FAIL ") + name)
print(f"{len(matches)} matched product-size pairs on 18 Dec 2026")
sys.exit(0 if all(ok for _, ok in checks) else 1)
