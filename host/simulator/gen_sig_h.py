import sys
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey as K
k = K.generate(); m = bytes(i % 256 for i in range(1024))
c = lambda n, b: f"static const uint8_t {n}[] = {{{','.join(map(str, b))}}};\n"
open(sys.argv[1], "w").write(c("sig_pk", k.public_key().public_bytes_raw()) + c("sig_sig", k.sign(m)) + c("sig_msg", m))
