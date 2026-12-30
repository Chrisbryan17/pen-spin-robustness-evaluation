"""Verify frozen experimental files and reconstruct the headline counts offline."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json

root = Path(__file__).resolve().parent
for line in (root / "SHA256SUMS").read_text().splitlines():
    digest, name = line.split("  ", 1)
    assert sha256((root / name).read_bytes()).hexdigest() == digest, name

modes = ["baseline", "ramp_4", "feedback_0.15"]
spec = {
    "official_cpu_bank": (["nominal", "thick"], range(845230, 845358)),
    "disturbance_bank": (["mass25", "friction70", "tap", "delay40", "limited"], range(902100, 902164)),
    "replication_bank": (["nominal", "thick"], range(902100, 902164)),
    "force_confirm_bank": (["limited"], range(910000, 910064)),
    "force_sweep_bank": (["limited_0.75", "limited_1.25"], range(920000, 920032)),
}
counts = Counter()
total = 0
for bank, (conditions, seeds) in spec.items():
    entries = [json.loads(line) for line in (root / (bank + ".jsonl")).read_text().splitlines()]
    index = {(r["mode"], r["cond"], r["seed"]): r for r in entries}
    expect = {(m, c, s) for m in modes for c in conditions for s in seeds}
    assert len(index) == len(entries) and set(index) == expect, bank
    total += len(entries)
    for (m, c, s), r in index.items():
        assert type(r["passed"]) is bool
        if r["passed"]:
            assert r["tick"] == 3000 and r["turns"] >= 10 and r["failure"] is None
            if bank in {"disturbance_bank", "force_confirm_bank"} and c == "limited":
                counts[m] += 1
    print(bank, len(entries))
assert total == 2496
assert dict(counts) == {"baseline": 19, "ramp_4": 114, "feedback_0.15": 102}
print(f"VERIFIED: {total} executions; 1 N·m pooled success counts: {dict(counts)}")
