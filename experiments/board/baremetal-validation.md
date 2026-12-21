# PIC64GX Bare-metal Validation Report

Target: PIC64GX1000 Curiosity Kit
Execution: bare-metal
Control hart: U54 hart 4
Worker harts: U54 harts 1, 2 and 3

All measurements are cycles, not calibrated wall-clock time.

## Functional results

| Test | Result |
|---|---|
| nominal_v1 replay | PASS |
| saturated_v3 replay | PASS |
| Shadow candidate commit | PASS, state 3 |
| Shadow fault rollback | PASS, state 5 |
| Ed25519 verification, 1 KB | PASS |

| Case | Actual hash | Expected hash | Trip | Reason |
|---|---|---|---:|---:|
| nominal_v1 | 493a66d0 | 493a66d0 | 0 | 0 |
| saturated_v3 | 939b3470 | 939b3470 | 1 | 5 |

Ed25519 verification: 4,551,717 cycles.

## Multicore interference

Hart 4, 10,200 steps per phase.

| Phase | Min | Average | p99 upper bound | Max |
|---|---:|---:|---:|---:|
| Idle | 8186 | 8290 | 8384 | 8699 |
| Ed25519 harts 1 and 2 | 8511 | 9180 | 9536 | 9717 |
| memcpy hart 3 | 8182 | 8284 | 8384 | 8384 |
| All workloads | 8522 | 9181 | 9536 | 9744 |
| Idle again | 8190 | 8290 | 8384 | 8390 |

Workers reported mhartid values 1, 2 and 3.

## Inline verification

One verification every 1,000 control steps:
- 10 verifications.
- Average reported step latency: 12,782 cycles.
- Maximum: 4,554,879 cycles.
- 10 steps exceeded 20,000 cycles.

## Cycle-paced execution

Hart 4, 1,000 steps per configuration. Late means latency exceeded the configured period.

| Configuration | Period | Average latency | Maximum latency | Late |
|---|---:|---:|---:|---:|
| No load | 6,000,000 | 8405 | 8567 | 0 |
| Ed25519 harts 1 and 2 | 6,000,000 | 9343 | 9813 | 0 |
| Inline verify every 250 | 6,000,000 | 26673 | 4555021 | 0 |
| No load | 4,000,000 | 8410 | 8525 | 0 |
| Ed25519 harts 1 and 2 | 4,000,000 | 9350 | 9907 | 0 |
| Inline verify every 250 | 4,000,000 | 28338 | 4554639 | 4 |

Inline verification caused four late steps at the shorter period. Verification should remain outside the latency-sensitive control step.

The loop uses mcycle polling, not a timer interrupt. A 6,000,000-cycle period is not asserted to equal 10 ms without independent confirmation of a 600 MHz clock.

## Engineering interpretation

The tested replay and shadow state-machine operations execute successfully on the target board. Multicore cryptographic activity increases measured control-step latency. Inline cryptographic verification creates large latency spikes.

These experiments do not establish hard real-time guarantees, operating-system isolation, formal safety or industrial certification.

## Remaining work outside this milestone

- Linux AMP deployment.
- Board-integrated signed package verification and installation.
- Persistent anti-replay state and power-loss recovery.
- Physical sensors and motor integration.
- Independent clock calibration and longer-duration stress testing.
- Formal safety and security evaluation.
