import sys, pathlib, subprocess
sys.path.insert(0, "host/signing_tool")
from signer import make_package, pubkey
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

out = pathlib.Path.home() / "safeline-linux"
k1 = Ed25519PrivateKey.generate()
k2 = Ed25519PrivateKey.generate()
payload = b"SafeLine-PLC controller update test payload v1"

(out/"key.pub").write_bytes(pubkey(k1))
(out/"valid.slpk").write_bytes(make_package(k1, 2, payload))
bad = bytearray(make_package(k1, 2, payload))
bad[48] ^= 1
(out/"tampered.slpk").write_bytes(bad)
(out/"wrong_signer.slpk").write_bytes(make_package(k2, 2, payload))
(out/"replay.slpk").write_bytes(make_package(k1, 1, payload))

cases = [
    ("valid", "valid.slpk", 1, 0),
    ("tampered", "tampered.slpk", 1, 14),
    ("wrong_signer", "wrong_signer.slpk", 1, 15),
    ("replay", "replay.slpk", 1, 16),
]

failed = False
for name, package, last, expected in cases:
    result = subprocess.run([
        str(out/"verify_pkg"), str(out/"key.pub"),
        str(out/package), "1", str(last)
    ])
    passed = result.returncode == expected
    print(f"{name}: {'PASS' if passed else 'FAIL'} (exit={result.returncode}, expected={expected})")
    failed |= not passed

print("RESULT:", "4/4 PASS" if not failed else "TESTS FAILED")
sys.exit(1 if failed else 0)
