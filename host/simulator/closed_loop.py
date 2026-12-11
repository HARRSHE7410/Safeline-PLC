import sys, json, subprocess, hashlib
sys.path.insert(0, "host/simulator")
import frames
from plant import Plant, load_params

KP, KI = 0.1, 5.0   # uNm per mN ; uNm per (mN*s). Untuned first guesses.

def run(cycles=8000, exe="build/controller_runner.exe"):
    p = load_params()
    lim = json.load(open("common/config/limits.json"))
    S = (p["r_full_m"] ** 2 + p["r_core_m"] ** 2) * 1e12
    args = [exe] + [str(x) for x in (lim["tension_setpoint_mN"], lim["torque_max_uNm"], KP, KI, p["period_s"], S)]
    proc = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    pl = Plant(p); sub = round(p["period_s"] / p["dt_s"])
    rows, log = [], bytearray()
    for c in range(cycles):
        sf = pl.sensor_frame(c); log += sf
        proc.stdin.write(sf); proc.stdin.flush()
        _, _, a = frames.unpack(proc.stdout.read(29))
        tq = [a[1] * 1e-6, a[2] * 1e-6, a[3] * 1e-6]
        rows.append((pl.T[0], pl.T[1], tq[0], tq[2], a[4]))
        for _ in range(sub): pl.step(tq)
    proc.stdin.close(); proc.wait()
    return rows, bytes(log), pl, lim

if __name__ == "__main__":
    rows, log, pl, lim = run()
    _, log2, _, _ = run()
    lo, hi = lim["tension_min_mN"] / 1000, lim["tension_max_mN"] / 1000
    for i, n in ((0, "T1"), (1, "T2")):
        t = [r[i] for r in rows]
        out = sum(1 for x in t if x < lo or x > hi)
        print(f"{n} N: min {min(t):.2f} max {max(t):.2f} end {t[-1]:.2f} cycles_outside_envelope={out}")
    print(f"max torque R1 {max(r[2] for r in rows):.2f} Nm, R3 {max(r[3] for r in rows):.2f} Nm (limit {lim['torque_max_uNm']/1e6:.1f})")
    print(f"valid cmds {sum(r[4] for r in rows)}/{len(rows)}; rewinder dia mm {2*pl.r[2]*1000:.1f}; temp C {pl.temp:.1f}")
    print(f"identical_rerun={log == log2} sha256={hashlib.sha256(log).hexdigest()[:16]}")
