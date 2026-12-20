import subprocess, csv
p = "firmware/safety_guard/guard.c"
s = open(p).read()
if "DIV_CYCLES" not in s:
    s = s.replace("g->div_cycles = 10;", "g->div_cycles = DIV_CYCLES;", 1)
    s = '#ifndef DIV_CYCLES\n#define DIV_CYCLES 10\n#endif\n' + s
    open(p, "w").write(s)
def build(d):
    subprocess.run(["gcc", "-std=gnu11", "-O2", f"-DDIV_CYCLES={d}", "-Ifirmware/controller", "-Ifirmware/safety_guard",
        "firmware/controller/codec.c", "firmware/controller/controller.c", "firmware/safety_guard/guard.c",
        "host/runner/main.c", "-o", "build/controller_runner.exe", "-lm"], check=True)
src = open("host/simulator/experiment.py").read().split("\nR = {}")[0]
a = 'lim["tension_min_mN"] + 5000, lim["tension_max_mN"] - 5000'
assert a in src
exec(src.replace(a, 'lim["tension_min_mN"] + 10000, lim["tension_max_mN"] - 10000'))
RS[8] = "divergence"
V = [("trusted", 0, 0.1, 5.0), ("good_candidate", 0, 0.15, 6.0), ("no_diameter_ff", 1, 0.0, 0.0),
     ("excess_gain", 2, 5.0, 250.0), ("saturated", 3, 0.1, 5.0)]
N, rows = 20, []
for d in (10, 0):
    build(d)
    print(f"--- divergence rule {'ON' if d else 'OFF'}, trip margin 10 N, {N} seeds ---", flush=True)
    for n, v, kp, ki in V:
        res = [run(v, kp, ki, 1, 0, seed=sd) for sd in range(1, N + 1)]
        for sd, r in enumerate(res, 1):
            rows.append([d, n, sd, r["out_s"], r["trip_s"], r["reason"], round(r["tmin"], 1), round(r["tmax"], 1)])
        out = [r["out_s"] for r in res]; ts = [r["trip_s"] for r in res if r["trip_s"] is not None]
        why = sorted({r["reason"] for r in res if r["trip_s"] is not None})
        tr = f"{min(ts):.2f}-{max(ts):.2f}s" if ts else "-"
        print(f"{n:16} out_s {min(out):5.2f}-{max(out):5.2f}  trips {len(ts):2d}/{N}  trip_at {tr:>12}  T {min(r['tmin'] for r in res):5.1f}-{max(r['tmax'] for r in res):6.1f} N  {why}", flush=True)
build(10)
with open("experiments/results/guard_ablation.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["div_cycles", "variant", "seed", "out_s", "trip_s", "reason", "Tmin_N", "Tmax_N"]); w.writerows(rows)
print("saved experiments/results/guard_ablation.csv")
