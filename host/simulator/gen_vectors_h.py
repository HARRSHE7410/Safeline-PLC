import sys, json, subprocess, re
sys.path.insert(0, "host/simulator")
from plant import load_params
p = load_params(); lim = json.load(open("common/config/limits.json"))
S = (p["r_full_m"]**2 + p["r_core_m"]**2) * 1e12
N = 300
fr = open("experiments/results/open_loop_ff.bin", "rb").read()[:43 * N]
tmin, tmax = lim["tension_min_mN"] + 5000, lim["tension_max_mN"] - 5000
CASES = [("nominal_v1", 1, 0.0, 0.0), ("saturated_v3", 3, 0.1, 5.0)]
def fnv(b):
    h = 2166136261
    for x in b: h = ((h ^ x) * 16777619) & 0xFFFFFFFF
    return h
rows = []
for name, var, kp, ki in CASES:
    a = ["build/controller_runner.exe"] + [str(x) for x in (lim["tension_setpoint_mN"], lim["torque_max_uNm"], kp, ki, p["period_s"], S, var, 1, tmin, tmax, lim["torque_rate_max_uNm_per_cycle"], lim["temperature_max_cdegC"])]
    r = subprocess.run(a, input=fr, capture_output=True)
    m = re.search(r"trip=(\d) cycle=(\d+) reason=(\d)", r.stderr.decode())
    rows.append((name, var, kp, ki, fnv(r.stdout), int(m[1]), int(m[2]), int(m[3])))
    print(name, "hash %08x" % fnv(r.stdout), "trip", m[1], "cycle", m[2], "reason", m[3], "bytes", len(r.stdout))
h = ["#ifndef VECTORS_H", "#define VECTORS_H", "#include <stdint.h>", f"#define VEC_N {N}",
     f"#define V_SP {lim['tension_setpoint_mN']!r}.0", f"#define V_TQ {float(lim['torque_max_uNm'])!r}",
     f"#define V_DT {p['period_s']!r}", f"#define V_S {S!r}", f"#define V_TMIN {float(tmin)!r}",
     f"#define V_TMAX {float(tmax)!r}", f"#define V_RATE {float(lim['torque_rate_max_uNm_per_cycle'])!r}",
     f"#define V_TEMP {float(lim['temperature_max_cdegC'])!r}",
     "typedef struct { const char *name; int variant; double kp, ki; uint32_t hash; int trip; uint32_t trip_cycle; int reason; } vec_case_t;",
     "static const vec_case_t vec_cases[] = {"]
for n, v, kp, ki, hs, t, c, rs in rows:
    h.append(f'  {{ "{n}", {v}, {kp!r}, {ki!r}, 0x{hs:08x}u, {t}, {c}u, {rs} }},')
h += ["};", f"#define VEC_CASES {len(rows)}", f"static const uint8_t vec_frames[{43 * N}] = {{"]
for i in range(0, len(fr), 16):
    h.append("  " + ",".join(str(b) for b in fr[i:i + 16]) + ",")
h += ["};", "#endif"]
open(sys.argv[1] + "/vectors.h", "w").write("\n".join(h))
