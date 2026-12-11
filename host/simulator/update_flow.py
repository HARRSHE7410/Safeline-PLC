import sys, json, subprocess, re, pathlib
sys.path.insert(0, "host/simulator"); sys.path.insert(0, "host/signing_tool")
import frames
from plant import Plant, load_params
from signer import make_package, pubkey
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

ST = ["TRUSTED", "SHADOW", "ACTIVE", "COMMITTED", "REJECTED", "ROLLED_BACK"]
RS = {0: "-", 1: "sensor flags", 2: "stale seq", 3: "cand invalid", 4: "torque range", 5: "torque rate",
      6: "tension", 7: "temperature", 20: "compat id", 21: "version not newer", 22: "busy"}
D, SH, MON, CUR_VER, COMPAT = 1000, 100, 500, 1, 1
good, evil = Ed25519PrivateKey.generate(), Ed25519PrivateKey.generate()
pathlib.Path("build/pk.bin").write_bytes(pubkey(good))

def payload(v, kp, ki): return f"variant={v};kp={kp};ki={ki}".encode()
def parse(pl):
    d = dict(x.split("=") for x in pl.decode().split(";")); return int(d["variant"]), float(d["kp"]), float(d["ki"])
def linux_verify(pkg):
    pathlib.Path("build/pkg.bin").write_bytes(pkg)
    return subprocess.run(["build/verify_pkg.exe", "build/pk.bin", "build/pkg.bin", str(COMPAT), str(CUR_VER)]).returncode

def run_rt(var, kp, ki, ver, compat, cycles=8000):
    p = load_params(); lim = json.load(open("common/config/limits.json"))
    S = (p["r_full_m"] ** 2 + p["r_core_m"] ** 2) * 1e12
    args = ["build/update_runner.exe"] + [str(x) for x in (
        lim["tension_setpoint_mN"], lim["torque_max_uNm"], p["period_s"], S,
        lim["tension_min_mN"] + 5000, lim["tension_max_mN"] - 5000,
        lim["torque_rate_max_uNm_per_cycle"], lim["temperature_max_cdegC"],
        var, kp, ki, D, SH, MON, ver, CUR_VER, compat, COMPAT)]
    proc = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    pl = Plant(p); sub = round(p["period_s"] / p["dt_s"])
    lo, hi = lim["tension_min_mN"] / 1000, lim["tension_max_mN"] / 1000
    outside, tmin, tmax = 0, 1e9, -1e9
    for c in range(cycles):
        try: sf = pl.sensor_frame(c)
        except Exception: outside += cycles - c; break
        proc.stdin.write(sf); proc.stdin.flush()
        _, _, a = frames.unpack(proc.stdout.read(29))
        t = pl.T; tmin = min(tmin, *t); tmax = max(tmax, *t)
        if not (lo <= t[0] <= hi and lo <= t[1] <= hi): outside += 1
        tq = [a[1] * 1e-6, a[2] * 1e-6, a[3] * 1e-6]
        for _ in range(sub): pl.step(tq)
    proc.stdin.close(); err = proc.stderr.read().decode(); proc.wait()
    ev = [tuple(map(int, m)) for m in re.findall(r"EV (\d+) (\d+) (\d+) (\d+)", err)]
    return ev, outside, tmin, tmax

def hdr(pkg): return int.from_bytes(pkg[8:12], "little"), int.from_bytes(pkg[6:8], "little")
def tamper(pkg): b = bytearray(pkg); b[50] ^= 1; return bytes(b)
SC = [
 ("good_candidate", lambda: make_package(good, 2, payload(0, 0.15, 6.0)), False),
 ("excess_gain",    lambda: make_package(good, 2, payload(2, 5.0, 250.0)), False),
 ("no_diameter_ff", lambda: make_package(good, 2, payload(1, 0.0, 0.0)), False),
 ("saturated",      lambda: make_package(good, 2, payload(3, 0.1, 5.0)), False),
 ("tampered_pkg",   lambda: tamper(make_package(good, 2, payload(0, 0.15, 6.0))), False),
 ("wrong_signer",   lambda: make_package(evil, 2, payload(0, 0.15, 6.0)), False),
 ("replay_v1",      lambda: make_package(good, 1, payload(0, 0.15, 6.0)), False),
 ("latent_step",    lambda: make_package(good, 2, payload(4, 0.1, 5.0)), False),
 ("latent_drift",   lambda: make_package(good, 2, payload(5, 0.0, 0.0)), False),
 ("latent_post_commit", lambda: make_package(good, 2, payload(6, 0.1, 5.0)), False),
 ("linux_bypassed", lambda: make_package(good, 1, payload(0, 0.15, 6.0)), True),
]
TRIG = {"latent_step": 1300, "latent_drift": 1300, "latent_post_commit": 2000}
results = {}
for name, mk, direct in SC:
    pkg = mk()
    if not direct:
        rc = linux_verify(pkg)
        if rc: print(f"{name:15} LINUX REJECTED (verify exit {rc}); never reached real-time side"); continue
    ver, compat = hdr(pkg); var, kp, ki = parse(pkg[48:-64])
    ev, out, tmin, tmax = run_rt(var, kp, ki, ver, compat)
    results[name] = (ev, out)
    txt = " ".join(f"{ST[t]}@{c}" + (f"({RS[r]})" if r else "") for c, f, t, r in ev)
    print(f"{name:15} {'direct-to-RT' if direct else 'verified':13} {txt} | out {out*0.01:.2f}s T {tmin:.1f}-{tmax:.1f}N")
    act = [c for c, f, t, r in ev if t == 2]; rb = [c for c, f, t, r in ev if t == 5]
    if act and rb: print(f"{'':15} rollback {(rb[0]-act[0])*0.01:.2f} s after activation")
    if rb and name in TRIG: print(f"{'':15} detection latency from fault onset: {(rb[0]-TRIG[name])*0.01:.2f} s")
n = "good_candidate"; print("identical_rerun_good =", run_rt(0, 0.15, 6.0, 2, COMPAT)[:2] == results[n])
