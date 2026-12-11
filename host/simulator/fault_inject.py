import sys, json, subprocess, pathlib
sys.path.insert(0, "host/simulator"); sys.path.insert(0, "host/signing_tool")
import frames
from plant import Plant, load_params
from signer import make_package, pubkey
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

START = 3000
def run(fault, length, cycles=8000):
    p = load_params(); lim = json.load(open("common/config/limits.json"))
    S = (p["r_full_m"] ** 2 + p["r_core_m"] ** 2) * 1e12
    args = ["build/update_runner.exe"] + [str(x) for x in (
        lim["tension_setpoint_mN"], lim["torque_max_uNm"], p["period_s"], S,
        lim["tension_min_mN"] + 5000, lim["tension_max_mN"] - 5000,
        lim["torque_rate_max_uNm_per_cycle"], lim["temperature_max_cdegC"],
        0, 0.1, 5.0, 99999, 100, 500, 2, 1, 1, 1)]
    proc = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    pl = Plant(p); sub = round(p["period_s"] / p["dt_s"])
    lo, hi = lim["tension_min_mN"] / 1000, lim["tension_max_mN"] / 1000
    outside, invalid, tmin, tmax = 0, 0, 1e9, -1e9
    last_tq, prev = [0.0, 0.0, 0.0], None
    for c in range(cycles):
        try: sf = pl.sensor_frame(c)
        except Exception: outside += cycles - c; break
        inw = START <= c < START + length
        send = sf
        if inw and fault == "sensor_disconnect":
            _, sq, pay = frames.unpack(sf)
            send = frames.pack_sensor(sq, *pay[:-1], 0)
        elif inw and fault == "stale_frame" and prev: send = prev
        elif inw and fault == "crc_corrupt":
            b = bytearray(sf); b[20] ^= 0xFF; send = bytes(b)
        elif inw and fault == "comms_timeout": send = None
        a = None
        if send is not None:
            proc.stdin.write(send); proc.stdin.flush()
            _, _, a = frames.unpack(proc.stdout.read(29))
            if inw and fault == "deadline_miss": a = None
        if not (inw and fault == "stale_frame"): prev = sf
        if a is None or a[4] == 0: invalid += 1
        else: last_tq = [a[1] * 1e-6, a[2] * 1e-6, a[3] * 1e-6]
        t = pl.T; tmin = min(tmin, *t); tmax = max(tmax, *t)
        if not (lo <= t[0] <= hi and lo <= t[1] <= hi): outside += 1
        for _ in range(sub): pl.step(last_tq)
    proc.stdin.close(); proc.stderr.read(); proc.wait()
    return invalid, outside, tmin, tmax

CASES = [("baseline", "none", 0), ("sensor_disconnect", "sensor_disconnect", 50),
 ("sensor_disconnect_5s", "sensor_disconnect", 500), ("stale_frame", "stale_frame", 50),
 ("crc_corrupt", "crc_corrupt", 50), ("comms_timeout", "comms_timeout", 50),
 ("comms_timeout_5s", "comms_timeout", 500), ("deadline_miss", "deadline_miss", 50),
 ("deadline_miss_5s", "deadline_miss", 500)]
print(f"{'fault':22}{'invalid_cmds':>13}{'out_s':>8}{'Tmin_N':>8}{'Tmax_N':>8}")
res = {}
for n, f, L in CASES:
    r = run(f, L); res[n] = r
    print(f"{n:22}{r[0]:13d}{r[1]*0.01:8.2f}{r[2]:8.1f}{r[3]:8.1f}")
print("identical_rerun =", run("sensor_disconnect", 500) == res["sensor_disconnect_5s"])

d = pathlib.Path("build"); k = Ed25519PrivateKey.generate()
(d/"pk.bin").write_bytes(pubkey(k)); good = make_package(k, 2, b"variant=0;kp=0.15;ki=6.0")
print("interrupted update (truncated package):")
bad = 0
for n in (0, 10, 47, 48, 60, len(good) - 64, len(good) - 1):
    (d/"pkg.bin").write_bytes(good[:n])
    rc = subprocess.run(["build/verify_pkg.exe", "build/pk.bin", "build/pkg.bin", "1", "1"]).returncode
    bad += rc == 0; print(f"  {n:3d} of {len(good)} bytes -> exit {rc}")
print("all truncated packages rejected =", bad == 0)
