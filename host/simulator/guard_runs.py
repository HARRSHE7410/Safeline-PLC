import sys, json, subprocess, re
sys.path.insert(0, "host/simulator")
import frames
from plant import Plant, load_params

VARIANTS = [("trusted", 0, 0.1, 5.0), ("no_diameter_ff", 1, 0.0, 0.0),
            ("excess_gain", 2, 5.0, 250.0), ("saturated", 3, 0.1, 5.0)]
REASONS = {0: "-", 1: "sensor flags", 2: "stale seq", 3: "cand invalid", 4: "torque range",
           5: "torque rate", 6: "tension", 7: "temperature"}

def run(variant, kp, ki, guard, cycles=8000):
    p = load_params(); lim = json.load(open("common/config/limits.json"))
    S = (p["r_full_m"] ** 2 + p["r_core_m"] ** 2) * 1e12
    args = ["build/controller_runner.exe"] + [str(x) for x in (
        lim["tension_setpoint_mN"], lim["torque_max_uNm"], kp, ki, p["period_s"], S, variant, guard,
        lim["tension_min_mN"] + 5000, lim["tension_max_mN"] - 5000,
        lim["torque_rate_max_uNm_per_cycle"], lim["temperature_max_cdegC"])]
    proc = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    pl = Plant(p); sub = round(p["period_s"] / p["dt_s"])
    lo, hi = lim["tension_min_mN"] / 1000, lim["tension_max_mN"] / 1000
    outside, tmin, tmax = 0, 1e9, -1e9
    for c in range(cycles):
        try:
            sf = pl.sensor_frame(c)
        except Exception:
            outside += cycles - c; break
        proc.stdin.write(sf); proc.stdin.flush()
        _, _, a = frames.unpack(proc.stdout.read(29))
        t = pl.T; tmin = min(tmin, *t); tmax = max(tmax, *t)
        if not (lo <= t[0] <= hi and lo <= t[1] <= hi): outside += 1
        tq = [a[1] * 1e-6, a[2] * 1e-6, a[3] * 1e-6]
        for _ in range(sub): pl.step(tq)
    proc.stdin.close(); err = proc.stderr.read().decode(); proc.wait()
    m = re.search(r"trip=(\d) cycle=(\d+) reason=(\d)", err)
    trip, cyc, reason = int(m[1]), int(m[2]), int(m[3])
    return outside, (cyc if trip else None), reason, tmin, tmax

print(f"{'variant':16}{'guard':>6}{'out_s':>8}{'trip_s':>8}  {'reason':14}{'Tmin_N':>8}{'Tmax_N':>8}")
res = {}
for name, v, kp, ki in VARIANTS:
    for g in (0, 1):
        r = run(v, kp, ki, g); res[(name, g)] = r
        o, tc, rs, a, b = r
        print(f"{name:16}{'on' if g else 'off':>6}{o*0.01:8.2f}{'-' if tc is None else f'{tc*0.01:.2f}':>8}  {REASONS[rs]:14}{a:8.1f}{b:8.1f}")
rerun = all(run(v, kp, ki, 1) == res[(n, 1)] for n, v, kp, ki in VARIANTS)
print("false interventions (trusted, guard on):", 0 if res[("trusted", 1)][1] is None else 1)
print("identical_rerun_guarded =", rerun)
