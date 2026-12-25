# SafeLine-PLC

Runtime-assured live controller updates for a simulated roll-to-roll web line.
Target: Microchip PIC64GX1000 Curiosity Kit. Controller runs bare-metal on hart 4; Linux runs the Ed25519 verifier natively (see `linux/`); Linux and the controller have not yet run together.

## Design
Signed package (Ed25519, hash, version, compatibility) -> shadow run -> activation at a cycle boundary
-> guard watches tension/torque and falls back to a trusted controller -> rollback. Simplex-style
(Sha); not formally verified. Plant parameters are placeholders.

## Results (laptop simulation, 20 noise seeds, guard trips 10 N inside the 30-70 N envelope)
| Candidate | Seconds outside envelope | Guard trips | Trip time |
|---|---|---|---|
| trusted | 0.00 | 0/20 | none |
| good_candidate | 0.00 | 0/20 | none |
| no_diameter_ff | 0.00 | 20/20 | 5.32-5.92 s |
| excess_gain | 0.00 | 20/20 | 0.48-0.82 s |
| saturated | 0.00 | 20/20 | 0.00 s |

Ablation: a divergence rule between candidate and trusted torque changed nothing and was removed.
Guard timing matters: with the guard acting one cycle late (simulated, 20 seeds), no_diameter_ff and excess_gain still showed 0.00 s outside the envelope, but the saturated candidate spent 0.94-1.06 s outside it (tension 0.0-111.8 N), versus 0.00 s with the guard acting in the same cycle. This delay is simulated,
not measured multicore isolation.

## Results (PIC64GX board, bare-metal, cycles not time; clock not yet measured)
- Replay of two recorded cases matches the PC (hashes 493a66d0, 939b3470). The board replay used the
  EARLIER guard configuration (5 N margin), not the 10 N laptop table above.
- Control step on hart 4, n=10,200 per phase: avg / max cycles
  idle 8766 / 9102; Ed25519 on harts 1+2 9540 / 10221; memcpy hart 3 8623 / 8749; all load 9187 / 9762;
  idle again 8766 / 8876. One run per phase. memcpy faster than idle and all-load lighter than crypto
  alone are unexplained.
- Ed25519 verify of 1 KB: 5,400,829 cycles (about 550-620 control steps across two builds). Load is bare-metal, not Linux.

![board interference](experiments/plots/board_interference.png)

## Board results v2: idle-hart state matters (PIC64GX, hart 4, bare-metal, cycles not time)
Workers on harts 1-3 confirmed by reading mhartid (1, 2, 3). Replay hashes PASS in every run.
| Config | runs | idle avg | Ed25519 on harts 1+2: avg / p99 / max | Ed25519 verify | worst inline-verify step |
|---|---|---|---|---|---|
| idle harts spinning on a flag | 3 | 8719-8770 | 9476-9545 / 9888-9984 / 10095-10221 | 5.38-5.40 M | 5.38-5.41 M |
| idle harts parked (wfi) | 2 | 8217-8221 | 9121-9122 / 9472 / 9683-9686 | 4,528,584-4,528,593 | 4,531,757-4,531,859 |
- Spinning idle harts cost hart 4 about 6-7% step time and made verify about 19% slower. Mechanism not established.
- Against the parked baseline, Ed25519 on two other harts adds about +11% avg and +14% p99 to hart 4 (against spinning idle harts: about +9% avg).
- One verify run inline stalls the control step for about 551 normal steps (parked) to 617 (spinning).
- Earlier oddities (memcpy phase faster than idle, all-load faster than Ed25519 alone) vanish when idle harts are parked.
- Not explained: a separate program prints `loop ... ticks` lines on a console before ours; its source is unidentified.

## Cycle-paced loop (hart 4, bare-metal, n=1000 steps per row, one run each)
Slots every P cycles, paced by polling mcycle (not a timer interrupt). Latency = cycles from slot start to step done; late = latency > P.
| Config | P=6,000,000: latency avg / max, late | P=4,000,000: latency avg / max, late |
|---|---|---|
| no load | 8422 / 8602, 0 | 8414 / 8545, 0 |
| Ed25519 on harts 1+2 | 9357 / 9875, 0 | 9356 / 9873, 0 |
| inline verify every 250 steps | 26682 / 4,555,990, 0 | 28350 / 4,555,725, 4 |
- 6,000,000 cycles is 10 ms only if the clock is 600 MHz (unverified).
- An inline verify delays one step's output by about 4.56M cycles (about 530 normal steps; 76% of a 6M period) and was late on every verify at a 4M period.
- Verify on other harts: no late steps; worst latency about 15% higher.
- Not tested: a single core with a preemptive scheduler running verify at low priority.

## Claim ledger
| Claim | Evidence | Limit |
|---|---|---|
| Code runs on PIC64GX and matches PC | hashes | two replay cases, old guard |
| Ed25519 on two other harts raised hart-4 step time about +11% avg, +14% p99 (parked baseline); about +9% avg vs spinning idle harts | 2 parked + 3 spinning runs | cycles not time; bare-metal load; mechanism unproven |
| Guard prevented envelope violations in these scenarios | 20-seed table | thresholds tuned on same scenarios; two good candidates only |

## Not done yet
Linux and controller running together (AMP); real-time clock calibration;
power-loss recovery; real sensors. The real-time side trusts the verifier. No claim of novelty,
safety guarantee, multicore isolation or industrial grade.

## Related work
Simplex (Sha), Black-Box Simplex, Cetratus, Uptane, MemGuard (interference).

## Latest PIC64GX board validation

The latest recorded bare-metal hardware run is documented in
[the detailed board validation report](experiments/board/baremetal-validation.md).

Confirmed in that run:
- Nominal and saturated replay hashes matched their expected values.
- Shadow candidate commit passed (state 3).
- Shadow fault rollback passed (state 5).
- A 1 KB Ed25519 test-message verification passed in 4,551,717 cycles.
- Multicore workload and cycle-paced execution experiments completed.

These results supersede the earlier board benchmark numbers elsewhere in this README.
The original laptop simulation results above are retained as separate host-side evidence.

The board shadow tests validate the shadow state machine. Package verification on the board is covered in the update-path section below; installing real controller code is not implemented.

## Update path on the board (bare-metal, PIC64GX hart 1 + hart 4)
A signed package (header, SHA-512 hash, Ed25519 signature, version, compatibility id) is posted to a shared-memory mailbox by hart 4 and verified by hart 1, which answers through the mailbox. Hart 4 keeps running control steps while it waits, then shadow-runs the candidate, activates it, and commits or rejects it. Same checks and codes as `firmware/crypto/verify_pkg.c`. Cycles, not time.
- 8 of 8 cases matched the PC runner (identical output hashes): good_candidate, excess_gain, no_diameter_ff, saturated, tampered package, wrong signer, replayed version, verifier bypassed.
- Verify on hart 1: observed 4,476,681 to 4,649,227 cycles. Hart 4 ran about 494 to 513 control steps meanwhile; worst step observed 8,968 cycles.
- A tampered package is rejected by the hash check in 19,445 cycles.
- Hang test: hart 1 was made to hang by a software flag. No reply in 400,007,039 cycles; hart 4 ran 46,254 control steps (worst 8,414), kept the trusted controller, and its timing afterwards (avg 8,288, p99 <= 8,384, max 8,396) matched its idle timing.
- Limits: recorded frames in open loop, so excess_gain and no_diameter_ff commit on the board (the PC runner commits them too); the closed-loop catch is in the laptop simulation only. Packages carry gains and a variant id, not controller code. The signing keys are deterministic demo keys. The hang is injected in software, not a hardware fault. No persistent version storage or power-loss recovery.

## Current implementation scope and limitations

- The plant is simulated; no physical motor, web line or industrial sensor is connected.
- The board-side Ed25519 test uses a known test message and signature.
- Board-side verification runs for demo packages (hart 1); packages carry gains and a variant id, not controller code.
- The control loop uses `mcycle` polling, not a timer interrupt or RTOS scheduler.
- Cycle counts are not converted into wall-clock time because the clock frequency
  has not been independently calibrated.
- Linux AMP deployment is not implemented.
- Persistent anti-replay/version storage and power-loss recovery are not implemented.
- Formal verification and industrial safety certification have not been performed.

This is an experimental embedded-systems prototype, not a production-certified PLC.
