import sys, json, subprocess
sys.path.insert(0, "host/simulator")
import frames
from plant import Plant, load_params

VARIANTS = [("trusted", 0, 0.1, 5.0), ("no_diameter_ff", 1, 0.0, 0.0),
            ("excess_gain", 2, 5.0, 250.0), ("saturated", 3, 0.1, 5.0)]

def run(variant, kp, ki, cycles=8000):
    p = load_params(); lim = json.load(open("common/config/limits.json"))
    S = (p["r_full_m"] ** 2 + p["r_core_m"] ** 2) * 1e12
    args = ["build/controller_runner.exe"] + [str(x) for x in (
        lim["tension_setpoint_mN"], lim["torque_max_uNm"], kp, ki, p["period_s"], S, variant)]
    proc = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    pl = Plant(p); sub = round(p["period_s"] / p["dt_s"])
    lo, hi = lim["tension_min_mN"] / 1000, lim["tension_max_mN"] / 1000
    outside, first, tmin, tmax, div = 0, None, 1e9, -1e9, None
    for c in range(cycles):
        try:
            sf = pl.sensor_frame(c)
        except Exception:
            div = c; outside += cycles - c; first = c if first is None else first; break
        proc.stdin.write(sf); proc.stdin.flush()
        _, _, a = frames.unpack(proc.stdout.read(29))
        t = pl.T
        tmin = min(tmin, *t); tmax = max(tmax, *t)
        if not (lo <= t[0] <= hi and lo <= t[1] <= hi):
            outside += 1
            if first is None: first = c
        tq = [a[1] * 1e-6, a[2] * 1e-6, a[3] * 1e-6]
        for _ in range(sub): pl.step(tq)
    proc.stdin.close(); proc.wait()
    return outside, first, tmin, tmax, div

print(f"{'variant':16}{'cyc_out':>8}{'out_s':>8}{'first_s':>9}{'Tmin_N':>9}{'Tmax_N':>10}  note")
for name, v, kp, ki in VARIANTS:
    o, f, a, b, d = run(v, kp, ki)
    fs = "-" if f is None else f"{f*0.01:.2f}"
    note = f"frame overflow at cycle {d}" if d is not None else ""
    print(f"{name:16}{o:8d}{o*0.01:8.2f}{fs:>9}{a:9.1f}{b:10.1f}  {note}")
