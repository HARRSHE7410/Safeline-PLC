import sys, subprocess, pathlib
sys.path.insert(0, "host/signing_tool")
from signer import make_package, pubkey
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
d = pathlib.Path("build")
k, bad = Ed25519PrivateKey.generate(), Ed25519PrivateKey.generate()
(d/"pk.bin").write_bytes(pubkey(k))
payload = b"kp=0.1;ki=5.0"
def verify(pkg, compat=1, last=1):
    (d/"pkg.bin").write_bytes(pkg)
    return subprocess.run(["build/verify_pkg.exe", "build/pk.bin", "build/pkg.bin", str(compat), str(last)]).returncode
good = make_package(k, 2, payload)
t = bytearray(good); t[60] ^= 1
hdr_t = bytearray(good); hdr_t[9] = 9
cases = [
 ("valid v2 (last=1)",        verify(good), 0),
 ("tampered payload",         verify(bytes(t)), 14),
 ("tampered header version",  verify(bytes(hdr_t)), 15),
 ("wrong signer",             verify(make_package(bad, 2, payload)), 15),
 ("replay same version",      verify(good, last=2), 16),
 ("older version v1",         verify(make_package(k, 1, payload), last=2), 16),
 ("wrong compat id",          verify(make_package(k, 2, payload, compat=7)), 12),
 ("truncated",                verify(good[:40]), 10),
]
ok = True
for name, got, want in cases:
    print(f"{name:26} exit={got:3} expected={want:3} {'OK' if got == want else 'FAIL'}")
    ok &= got == want
print("PACKAGE TESTS PASSED" if ok else "PACKAGE TESTS FAILED")
