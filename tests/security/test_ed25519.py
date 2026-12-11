import subprocess, pathlib
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
d = pathlib.Path("build"); d.mkdir(exist_ok=True)
k, k2 = Ed25519PrivateKey.generate(), Ed25519PrivateKey.generate()
raw = lambda key: key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
msg = b"SafeLine candidate v2 | hash=abc123 | version=2"
(d/"pk.bin").write_bytes(raw(k)); (d/"pk2.bin").write_bytes(raw(k2))
(d/"sig.bin").write_bytes(k.sign(msg))
(d/"msg.bin").write_bytes(msg); (d/"msg_bad.bin").write_bytes(msg[:-1] + b"3")
def chk(pk, m): return subprocess.run(["build/verify_tool.exe", f"build/{pk}", "build/sig.bin", f"build/{m}"]).returncode
r = (chk("pk.bin", "msg.bin"), chk("pk.bin", "msg_bad.bin"), chk("pk2.bin", "msg.bin"))
print("valid, tampered, wrong_key exit codes:", r)
assert r[0] == 0 and r[1] == 1 and r[2] == 1
print("ED25519 PYTHON->C TEST PASSED")
