# SafeLine-PLC

Runtime-assured live controller updates for a simulated roll-to-roll web line.
Target: Microchip PIC64GX1000 Curiosity Kit. Bare-metal; Linux not yet run.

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

## Claim ledger
| Claim | Evidence | Limit |
|---|---|---|
| Code runs on PIC64GX and matches PC | hashes | two replay cases, old guard |
| Other-core crypto load raised step time ~9% avg, ~12% max | interference table | one run, bare-metal load |
| Guard prevented envelope violations in these scenarios | 20-seed table | thresholds tuned on same scenarios; two good candidates only |

## Not done yet
Linux/AMP; update path (verify, shadow, rollback) on the board; real-time clock and deadline counts;
power-loss recovery; real sensors. The real-time side trusts the verifier. No claim of novelty,
safety guarantee, multicore isolation or industrial grade.

## Related work
Simplex (Sha), Black-Box Simplex, Cetratus, Uptane, MemGuard (interference).
