import sys
src = open("host/simulator/experiment.py").read().split("R = {}")[0]
exec(src)
n, v, kp, ki = VARS[int(sys.argv[1])]
N = 20
for sn, g, d in SETUPS:
    rs = [run(v, kp, ki, g, d, seed=s) for s in range(1, N + 1)]
    o = [r["out_s"] for r in rs]
    tr = [r["trip_s"] for r in rs if r["trip_s"] is not None]
    print(f"{n:16}{sn:22} out_s {min(o):.2f}-{max(o):.2f}  Tmax_worst {max(r['tmax'] for r in rs):.1f}  trips {len(tr)}/{N}", flush=True)
