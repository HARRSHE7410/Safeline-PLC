# SafeLine-PLC

Live controller updates for a winding-tension line: signed updates, shadow testing, and a safety guard that falls back to a trusted controller. Targets PIC64GX.

## Simulation results (20 noise seeds)
Seconds outside the 30-70 N envelope (peak tension in N):

| Candidate controller | No guard | Guard, same loop | Guard, 1 cycle late |
|---|---|---|---|
| trusted | 0 (54.1) | 0 (54.1) | 0 (54.1) |
| no_diameter_ff | 56.86 (111.8) | 0.00 (54.6) | 0.00 (54.5) |
| excess_gain | 62.0-62.4 (107.7) | 0.00 (70.0) | 0.00-0.01 (70.6) |
| saturated | 79.99 (225.0) | 0.00 (54.1) | 0.94-1.06 (111.8) |

- The trusted controller had 0/20 false guard trips. Every faulty controller tripped the guard on 20/20 seeds.
- Guard delay matters: one cycle of delay costs about 1 s outside the envelope on the saturated fault.
- Bumpless transfer (the trusted controller tracks the applied torque while idle) removed the switch-over jolt on the no_diameter_ff fault. For excess_gain it raised the peak slightly (67.1 to 70.0 N).

## Update security
Ed25519-signed packages. Tested: valid accepted; tampered payload, tampered header, wrong signer, replayed version, older version, wrong compatibility id and truncated package all rejected.

## PIC64GX firmware
The controller and guard were cross-compiled for RISC-V. In Renode, replay of 300 recorded frames gives outputs identical to the PC for both test cases, and Ed25519 verification passes on a valid signature and rejects a tampered message.

## Limitations
- The plant model is a placeholder.
- The real-time side trusts the Linux-side verifier.
- No power-loss recovery.
- Not yet run on the physical board; timing is unmeasured.
- Linux plus real-time isolation is not yet built.
