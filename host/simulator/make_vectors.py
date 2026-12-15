import sys, json, subprocess, hashlib
sys.path.insert(0, "host/simulator")
from plant import load_params
p = load_params(); lim = json.load(open("common/config/limits.json"))
S = (p["r_full_m"]**2 + p["r_core_m"]**2) * 1e12
args = ["build/controller_runner.exe"] + [str(x) for x in (
    lim["tension_setpoint_mN"], lim["torque_max_uNm"], 0.0, 0.0, p["period_s"], S, 1, 1,
    lim["tension_min_mN"] + 5000, lim["tension_max_mN"] - 5000,
    lim["torque_rate_max_uNm_per_cycle"], lim["temperature_max_cdegC"])]
for name in ("ff", "fixed"):
    src = open(f"experiments/results/open_loop_{name}.bin", "rb").read()[:43 * 2000]
    r = subprocess.run(args, input=src, capture_output=True)
    open(f"experiments/vectors/{name}_in.bin", "wb").write(src)
    open(f"experiments/vectors/{name}_expected.bin", "wb").write(r.stdout)
    print(name, "frames", len(src)//43, "out_bytes", len(r.stdout), "sha256", hashlib.sha256(r.stdout).hexdigest()[:16], r.stderr.decode().strip())
