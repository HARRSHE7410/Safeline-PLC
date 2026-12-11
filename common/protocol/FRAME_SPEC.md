# SafeLine-PLC Frame Spec v1

Byte order: little-endian. All values are integers (no floats).
Control period target: 10 ms (to be measured, not guaranteed).

## Frame layout
| Offset | Size | Field |
|---|---|---|
| 0 | 2 | sync: 0x53 0x4C |
| 2 | 1 | version (= 1) |
| 3 | 1 | type (1 = Sensor, 2 = Actuator) |
| 4 | 4 | sequence number (u32) |
| 8 | 2 | payload length (u16) |
| 10 | N | payload |
| 10+N | 2 | CRC-16/CCITT-FALSE over bytes 2..9+N |

CRC-16/CCITT-FALSE: poly 0x1021, init 0xFFFF, no reflection, xorout 0x0000.
Test vector: CRC of ASCII "123456789" = 0x29B1.

## SensorFrame payload (31 bytes, total frame 43 bytes)
| Field | Type | Unit |
|---|---|---|
| timestamp | u32 | us |
| tension_span1 | i32 | mN |
| tension_span2 | i32 | mN |
| speed_r1, r2, r3 | i32 x3 | um/s |
| roll_diameter | u32 | um |
| temperature | i16 | 0.01 degC |
| valid_flags | u8 | bit0 T1, bit1 T2, bit2 speeds, bit3 diameter, bit4 temp |

## ActuatorFrame payload (17 bytes, total frame 29 bytes)
| Field | Type | Unit |
|---|---|---|
| cycle_timestamp | u32 | us |
| torque_r1, r2, r3 | i32 x3 | uN*m |
| command_valid | u8 | 0 or 1 |

## Staleness rules
A sensor frame is stale if its sequence number repeats, goes backwards,
or no valid frame arrives within timeout_cycles control periods
(initial value 3 = 30 ms, to be tuned). Bad CRC, bad version or wrong
length means the frame is dropped and counted as a comms fault.
