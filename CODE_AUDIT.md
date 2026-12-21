# SafeLine-PLC Code Audit

Audit basis: source files reviewed on the repository main branch.
This is a focused static review, not a formal verification or penetration test.

## Reviewed components

- `board/secure_amp_plc/src/application/hart4/u54_4.c`
- `board/secure_amp_plc/src/application/stress.c`
- `board/secure_amp_plc/src/application/hart1/u54_1.c`
- `board/secure_amp_plc/src/application/hart2/u54_2.c`
- `board/secure_amp_plc/src/application/hart3/u54_3.c`
- `board/secure_amp_plc/src/sl/controller.c`
- `board/secure_amp_plc/src/sl/guard.c`
- `board/secure_amp_plc/src/sl/codec.c`
- `firmware/shadow_runtime/shadow.c`
- `firmware/shadow_runtime/shadow.h`

## Confirmed implementation observations

| Component | Observation |
|---|---|
| Controller | PI control, output clamping and conditional-integration anti-windup are present. |
| Guard | Checks sensor flags, sequence freshness, candidate validity, torque bounds, torque-rate limits, tension and temperature. |
| Shadow runtime | Candidate evaluation, commit and rollback state-machine behavior are exercised by the board test. |
| Worker harts | Worker code identifies hart IDs and runs Ed25519 or memory-copy workloads. |
| Codec | Sensor frame parsing checks magic, version/type, payload length field and CRC. |
| Board crypto test | Ed25519 verification is demonstrated with a known test message and signature. |

## Findings and recommended remediation

### Medium — Sensor parser interface does not receive buffer length

`sensor_parse()` accepts a pointer but no actual buffer length. It reads fixed offsets.
The current interface therefore relies on the caller supplying a complete frame.

Remediation: add an explicit length argument and reject buffers shorter than
`SENSOR_FRAME_LEN` before any dereference. Test truncated frames.

### Medium — Shadow event-log capacity behavior

The reviewed design has a finite event-log capacity. Confirm that overflow is
observable to the caller and cannot be mistaken for a complete audit history.

Remediation: expose overflow status and document whether the log rejects new
events, wraps, or uses another explicit retention policy.

### Medium — Negative update-path coverage

The available board demonstration covers candidate commit and fault rollback.
It does not establish complete coverage for rejected versions, compatibility
mismatches, malformed packages, stale sequences or replayed update attempts.

Remediation: add explicit negative and boundary tests before integrating a
board-side package installation path.

### Medium — Trusted-output assumption

The guard selects the trusted controller output after a trip. This assumes the
trusted output itself is valid and available.

Remediation: validate trusted-output validity and define a safe response if
the trusted controller is invalid or unavailable. Test this fault case.

### Low — Shadow lifecycle and recovery semantics

Document the expected state-machine behavior after rejection, rollback,
reinitialization and repeated update attempts. Add an explicit reset/recovery
API only after defining those semantics.

## Security boundary

The board-side Ed25519 demonstration is not a complete secure update mechanism.
The current evidence does not demonstrate independent board-side authentication
and installation of a signed package, persistent anti-replay state, atomic
activation, rollback across power loss or secure version storage.

## Real-time boundary

The measurements are cycle counts from bare-metal experiments. The paced loop
uses `mcycle` polling. These measurements do not establish calibrated execution
time, hard real-time guarantees, multicore isolation or worst-case execution time.

## Audit conclusion

The reviewed code supports a bare-metal multicore control prototype with
guarded candidate selection and tested shadow commit/rollback behavior.

The findings above remain remediation items. This audit does not certify
functional safety, cybersecurity, production readiness or formal correctness.
