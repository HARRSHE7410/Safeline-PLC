import struct

SYNC = b"\x53\x4C"
VERSION = 1
T_SENSOR, T_ACTUATOR = 1, 2

def crc16(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc

def _pack(ftype, seq, payload):
    body = struct.pack("<BBIH", VERSION, ftype, seq, len(payload)) + payload
    return SYNC + body + struct.pack("<H", crc16(body))

def pack_sensor(seq, ts_us, t1, t2, v1, v2, v3, diam_um, temp_cdeg, flags):
    p = struct.pack("<Iii3iIhB", ts_us, t1, t2, v1, v2, v3, diam_um, temp_cdeg, flags)
    return _pack(T_SENSOR, seq, p)

def pack_actuator(seq, ts_us, q1, q2, q3, valid):
    return _pack(T_ACTUATOR, seq, struct.pack("<I3iB", ts_us, q1, q2, q3, valid))

def unpack(frame: bytes):
    """Returns (type, seq, payload_tuple) or raises ValueError."""
    if len(frame) < 12 or frame[:2] != SYNC:
        raise ValueError("bad sync/length")
    ver, ftype, seq, plen = struct.unpack_from("<BBIH", frame, 2)
    if ver != VERSION:
        raise ValueError("bad version")
    if len(frame) != 12 + plen:
        raise ValueError("bad length")
    (crc,) = struct.unpack_from("<H", frame, 10 + plen)
    if crc != crc16(frame[2:10 + plen]):
        raise ValueError("bad crc")
    payload = frame[10:10 + plen]
    if ftype == T_SENSOR and plen == 31:
        return ftype, seq, struct.unpack("<Iii3iIhB", payload)
    if ftype == T_ACTUATOR and plen == 17:
        return ftype, seq, struct.unpack("<I3iB", payload)
    raise ValueError("bad type/payload size")
