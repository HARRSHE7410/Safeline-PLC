import sys, hashlib
sys.path.insert(0, "host/simulator")
from plant import Plant, load_params

def run(scenario, cycles=8000):
    p = load_params()
    pl = Plant(p)
    b, Tn = p["friction_Nms"], p["tension_nom_N"]
    fixed = [pl.r[0] * Tn - b * pl.w[0], pl.r[1] * 0 + b * pl.w[1], pl.r[2] * Tn + b * pl.w[2]]
    sub = round(p["period_s"] / p["dt_s"])
    out, rows = bytearray(), []
    for c in range(cycles):
        out += pl.sensor_frame(c)
        rows.append((pl.T[0], pl.T[1], 2 * pl.r[0], 2 * pl.r[2], pl.temp))
        if scenario == "ff":
            tq = [pl.r[0] * Tn - b * pl.w[0], b * pl.w[1], pl.r[2] * Tn + b * pl.w[2]]
        else:
            tq = fixed
        for _ in range(sub):
            pl.step(tq)
    return bytes(out), rows

if __name__ == "__main__":
    for sc in ("ff", "fixed"):
        a, rows = run(sc)
        b2, _ = run(sc)
        open(f"experiments/results/open_loop_{sc}.bin", "wb").write(a)
        t1 = [r[0] for r in rows]; t2 = [r[1] for r in rows]
        print(f"[{sc}] frames={len(a)//43} bytes={len(a)} identical_rerun={a == b2} sha256={hashlib.sha256(a).hexdigest()[:16]}")
        print(f"  T1 N: start {t1[0]:.1f} min {min(t1):.1f} max {max(t1):.1f} end {t1[-1]:.1f}")
        print(f"  T2 N: start {t2[0]:.1f} min {min(t2):.1f} max {max(t2):.1f} end {t2[-1]:.1f}")
        print(f"  rewinder dia mm: {rows[0][3]*1000:.1f} -> {rows[-1][3]*1000:.1f}; unwinder dia mm: {rows[0][2]*1000:.1f} -> {rows[-1][2]*1000:.1f}")
        print(f"  temp C: {rows[0][4]:.1f} -> {rows[-1][4]:.1f}")
