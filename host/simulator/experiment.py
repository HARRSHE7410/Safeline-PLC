import sys, json, subprocess, re, random, csv
sys.path.insert(0, "host/simulator")
import frames
from plant import Plant, load_params
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

VARS = [("trusted", 0, 0.1, 5.0), ("no_diameter_ff", 1, 0.0, 0.0),
        ("excess_gain", 2, 5.0, 250.0), ("saturated", 3, 0.1, 5.0)]
SETUPS = [("no_guard", 0, 0), ("guard_same_loop", 1, 0), ("guard_delayed_1cycle", 1, 1)]
RS = {0: "-", 1: "sensor flags", 2: "stale seq", 3: "cand invalid", 4: "torque range",
      5: "torque rate", 6: "tension", 7: "temperature"}
SIG_T, SIG_D = 500, 300   # mN, um

def run(var, kp, ki, guard, delay, seed=1, cycles=8000):
    p = load_params(); lim = json.load(open("common/config/limits.json"))
    S = (p["r_full_m"] ** 2 + p["r_core_m"] ** 2) * 1e12
    args = ["build/controller_runner.exe"] + [str(x) for x in (
        lim["tension_setpoint_mN"], lim["torque_max_uNm"], kp, ki, p["period_s"], S, var, guard,
        lim["tension_min_mN"] + 5000, lim["tension_max_mN"] - 5000,
        lim["torque_rate_max_uNm_per_cycle"], lim["temperature_max_cdegC"], delay)]
    proc = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    pl = Plant(p); sub = round(p["period_s"] / p["dt_s"]); rng = random.Random(seed)
    lo, hi = lim["tension_min_mN"] / 1000, lim["tension_max_mN"] / 1000
    outside, T1, T2 = 0, [], []
    for c in range(cycles):
        try:
            _, sq, f = frames.unpack(pl.sensor_frame(c))
            sf = frames.pack_sensor(sq, f[0], f[1] + round(rng.gauss(0, SIG_T)), f[2] + round(rng.gauss(0, SIG_T)),
                                    f[3], f[4], f[5], f[6] + round(rng.gauss(0, SIG_D)), f[7], f[8])
        except Exception:
            outside += cycles - c; T1 += [T1[-1]] * (cycles - c); T2 += [T2[-1]] * (cycles - c); break
        proc.stdin.write(sf); proc.stdin.flush()
        _, _, a = frames.unpack(proc.stdout.read(29))
        T1.append(pl.T[0]); T2.append(pl.T[1])
        if not (lo <= pl.T[0] <= hi and lo <= pl.T[1] <= hi): outside += 1
        tq = [a[1] * 1e-6, a[2] * 1e-6, a[3] * 1e-6]
        for _ in range(sub): pl.step(tq)
    proc.stdin.close(); err = proc.stderr.read().decode(); proc.wait()
    m = re.search(r"trip=(\d) cycle=(\d+) reason=(\d)", err)
    trip = int(m[2]) if int(m[1]) else None
    return dict(out_s=outside * 0.01, trip_s=None if trip is None else trip * 0.01,
                reason=RS[int(m[3])], tmin=min(T1 + T2), tmax=max(T1 + T2), T1=T1)

R = {}
hdr = f"{'variant':16}{'setup':22}{'out_s':>7}{'trip_s':>8}  {'reason':13}{'Tmin':>7}{'Tmax':>7}"
print(hdr)
rows = []
for n, v, kp, ki in VARS:
    for sn, g, d in SETUPS:
        r = R[(n, sn)] = run(v, kp, ki, g, d)
        ts = "-" if r["trip_s"] is None else f"{r['trip_s']:.2f}"
        print(f"{n:16}{sn:22}{r['out_s']:7.2f}{ts:>8}  {r['reason']:13}{r['tmin']:7.1f}{r['tmax']:7.1f}")
        rows.append([n, sn, r["out_s"], ts, r["reason"], round(r["tmin"], 1), round(r["tmax"], 1)])
with open("experiments/results/results.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["variant", "setup", "out_s", "trip_s", "reason", "Tmin_N", "Tmax_N"]); w.writerows(rows)
fi = [sn for sn, _, _ in SETUPS[1:] if R[("trusted", sn)]["trip_s"] is not None]
print("false interventions (trusted):", fi if fi else "none")
a = run(1, 0.0, 0.0, 1, 1); b = R[("no_diameter_ff", "guard_delayed_1cycle")]
print("identical_rerun =", (a["out_s"], a["trip_s"], a["tmax"]) == (b["out_s"], b["trip_s"], b["tmax"]))

t = [i * 0.01 for i in range(8000)]
plt.figure(figsize=(9, 4))
for sn, _, _ in SETUPS: plt.plot(t, R[("no_diameter_ff", sn)]["T1"], label=sn)
plt.axhline(30, color="k", ls="--"); plt.axhline(70, color="k", ls="--")
plt.xlabel("time (s)"); plt.ylabel("span 1 tension (N)"); plt.title("no_diameter_ff candidate, span 1"); plt.legend()
plt.tight_layout(); plt.savefig("experiments/plots/1_tension_traces.png", dpi=120); plt.close()

bad = [n for n, *_ in VARS[1:]]
plt.figure(figsize=(8, 4)); wd = 0.27
for i, (sn, _, _) in enumerate(SETUPS):
    plt.bar([x + i * wd for x in range(3)], [R[(n, sn)]["out_s"] for n in bad], wd, label=sn)
plt.xticks([x + wd for x in range(3)], bad); plt.ylabel("seconds outside 30-70 N"); plt.legend()
plt.title("Envelope violation time"); plt.tight_layout(); plt.savefig("experiments/plots/2_violation_time.png", dpi=120); plt.close()

plt.figure(figsize=(8, 4)); wd = 0.35
for i, sn in enumerate([s[0] for s in SETUPS[1:]]):
    plt.bar([x + i * wd for x in range(3)], [R[(n, sn)]["trip_s"] or 0 for n in bad], wd, label=sn)
plt.xticks([x + wd / 2 for x in range(3)], bad); plt.ylabel("guard trip time (s)"); plt.legend()
plt.title("When the guard switched to the trusted controller"); plt.tight_layout()
plt.savefig("experiments/plots/3_trip_time.png", dpi=120); plt.close()
print("plots written to experiments/plots")
