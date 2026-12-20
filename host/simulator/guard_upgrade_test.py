src = open("host/simulator/experiment.py").read().split("\nR = {}")[0]
a = 'lim["tension_min_mN"] + 5000, lim["tension_max_mN"] - 5000'
assert a in src
src = src.replace(a, 'lim["tension_min_mN"] + MARGIN, lim["tension_max_mN"] - MARGIN')
exec(src)
RS[8] = "divergence"
V = [("trusted", 0, 0.1, 5.0), ("good_candidate", 0, 0.15, 6.0), ("no_diameter_ff", 1, 0.0, 0.0),
     ("excess_gain", 2, 5.0, 250.0), ("saturated", 3, 0.1, 5.0)]
N = 10
for MARGIN in (5000, 10000):
    print(f"--- trip margin {MARGIN/1000:.0f} N inside the 30-70 N envelope, {N} seeds ---")
    for n, v, kp, ki in V:
        res = [run(v, kp, ki, 1, 0, seed=s) for s in range(1, N + 1)]
        out = [r["out_s"] for r in res]; trips = sum(1 for r in res if r["trip_s"] is not None)
        why = sorted({r["reason"] for r in res if r["trip_s"] is not None})
        print(f"{n:16} out_s {min(out):5.2f}-{max(out):5.2f}  trips {trips:2d}/{N}  T {min(r['tmin'] for r in res):5.1f}-{max(r['tmax'] for r in res):6.1f} N  {why}", flush=True)
