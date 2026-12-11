import struct, hashlib, pathlib
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
COMPAT = 1
def make_package(key, version, payload, compat=COMPAT):
    h = hashlib.sha512(payload).digest()[:32]
    hdr = b"SLPK" + struct.pack("<BBHII", 1, 0, compat, version, len(payload)) + h
    body = hdr + payload
    return body + key.sign(body)
def pubkey(key):
    return key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
