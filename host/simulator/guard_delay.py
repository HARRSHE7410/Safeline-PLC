src = open("host/simulator/experiment.py").read().split("\nR = {}")[0]
a = 'lim["tension_min_mN"] + 5000, lim["tension_max_mN"] - 5000'
assert a in src
exec(src.replace(a, 'lim["tension_min_mN"] + 10000, lim["tension_max_mN"] - 10000'))
N = 20
print("guard with ONE-CYCLE DELAY (simulated), 10 N margin,", N, "seeds")
for n, v, kp, ki in VARS[1:]:
    res = [run(v, kp, ki, 1, 1, seed=s) for s in range(1, N + 1)]
    out = [r["out_s"] for r in res]
    print(f"{n:16} out_s {min(out):5.2f}-{max(out):5.2f}  T {min(r['tmin'] for r in res):5.1f}-{max(r['tmax'] for r in res):6.1f} N", flush=True)
