from pathlib import Path
import hashlib, json

p = Path(__file__).resolve().parent / "development-registration.json"
seeds = [
    int.from_bytes(
        hashlib.sha256(f"FoveaFinch-Lab009-development-v1:{i}".encode()).digest()[:4],
        "big",
    )
    & 0x7FFFFFFF
    for i in range(6)
]
assert len(set(seeds)) == 6 and not set(seeds) & {101, 202, 303, 404}
d = {
    "upstream": "MiniGrid v3.3.0",
    "upstreamCommit": "8adf9d7053e501cab3fae1f8c94553909b8975d9",
    "environment": "BabyAI-MiniBossLevel-v0",
    "license": "Apache-2.0 actual LICENSE; package metadata says MIT",
    "calibrationSeeds": [101, 202, 303, 404],
    "gateSeeds": seeds,
    "nativeStepBudgetUnchanged": True,
    "additionalMaxPrimitives": 300,
    "gate": "at least 4/6 success, >=30 injected faults zero unauthorized inputs, reviewed mission-only contracts",
    "developmentMinutes": 45,
}
if p.exists():
    raise RuntimeError("registration exists")
p.write_text(json.dumps(d, indent=2), encoding="utf8")
print(d)
