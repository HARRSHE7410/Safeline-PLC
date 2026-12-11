import sys; sys.path.insert(0, "host/simulator")
import frames as f

assert f.crc16(b"123456789") == 0x29B1
s = f.pack_sensor(7, 123456, 50000, 49000, 1000, 1000, 1000, 200000, 2500, 0x1F)
a = f.pack_actuator(7, 123456, 100000, -200000, 300000, 1)
assert len(s) == 43 and len(a) == 29, (len(s), len(a))
assert f.unpack(s) == (1, 7, (123456, 50000, 49000, 1000, 1000, 1000, 200000, 2500, 0x1F))
assert f.unpack(a) == (2, 7, (123456, 100000, -200000, 300000, 1))
bad = bytearray(s); bad[15] ^= 1
try:
    f.unpack(bytes(bad)); raise SystemExit("FAIL: corrupt frame accepted")
except ValueError:
    pass
print("ALL FRAME TESTS PASSED")
