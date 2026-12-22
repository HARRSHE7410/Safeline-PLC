# usage: python host/simulator/gen_pkgs_h.py <out_dir> <path to update_runner>
# Makes signed demo packages (deterministic DEMO keys, not secrets) and the PC runner's expected results for the board.
import sys, json, subprocess, re, hashlib
sys.path.insert(0, "host/simulator"); sys.path.insert(0, "host/signing_tool")
from plant import load_params
from signer import make_package, pubkey
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey as K
out, runner = sys.argv[1], sys.argv[2]
p = load_params(); lim = json.load(open("common/config/limits.json"))
S = (p["r_full_m"] ** 2 + p["r_core_m"] ** 2) * 1e12
N, D, SH, MON, CUR, COMPAT = 300, 10, 50, 100, 1, 1
fr = open("experiments/results/open_loop_ff.bin", "rb").read()[:43 * N]
key = lambda t: K.from_private_bytes(hashlib.sha256(b"safeline-demo-" + t).digest())
good, evil = key(b"good"), key(b"evil")
def fnv(b):
    h = 2166136261
    for x in b: h = ((h ^ x) * 16777619) & 0xFFFFFFFF
    return h
pl = lambda v, kp, ki: f"variant={v};kp={kp!r};ki={ki!r}".encode()
def tamper(b): b = bytearray(b); b[50] ^= 1; return bytes(b)
# name, package bytes, direct-to-RT, variant, kp, ki
SC = [("good_candidate", make_package(good, 2, pl(0, 0.15, 6.0)), 0, (0, 0.15, 6.0)),
      ("excess_gain", make_package(good, 2, pl(2, 5.0, 250.0)), 0, (2, 5.0, 250.0)),
      ("no_diameter_ff", make_package(good, 2, pl(1, 0.0, 0.0)), 0, (1, 0.0, 0.0)),
      ("saturated", make_package(good, 2, pl(3, 0.1, 5.0)), 0, (3, 0.1, 5.0)),
      ("tampered_pkg", tamper(make_package(good, 2, pl(0, 0.15, 6.0))), 0, None),
      ("wrong_signer", make_package(evil, 2, pl(0, 0.15, 6.0)), 0, None),
      ("replay_v1", make_package(good, 1, pl(0, 0.15, 6.0)), 0, None),
      ("verifier_bypassed", make_package(good, 1, pl(0, 0.15, 6.0)), 1, (0, 0.15, 6.0))]
EXPRC = {"tampered_pkg": 14, "wrong_signer": 15, "replay_v1": 16}
c = lambda n, b: f"static const uint8_t {n}[] = {{{','.join(map(str, b))}}};\n"
h = ['#ifndef PKGS_H', '#define PKGS_H', '#include "update.h"', '#define UD_N ' + str(N), f'#define UD_DELIVER {D}', f'#define UD_SHADOW {SH}', f'#define UD_MONITOR {MON}',
     c("upd_pk", good.public_key().public_bytes_raw())]
rows = []
for name, pkg, direct, par in SC:
    h.append(c("pkg_" + name, pkg))
    ver = int.from_bytes(pkg[8:12], "little"); compat = int.from_bytes(pkg[6:8], "little")
    if par and (direct or name not in EXPRC):
        a = [runner] + [str(x) for x in (lim["tension_setpoint_mN"], lim["torque_max_uNm"], p["period_s"], S,
            lim["tension_min_mN"] + 5000, lim["tension_max_mN"] - 5000, lim["torque_rate_max_uNm_per_cycle"], lim["temperature_max_cdegC"],
            par[0], par[1], par[2], D, SH, MON, ver, CUR, compat, COMPAT)]
        r = subprocess.run(a, input=fr, capture_output=True)
        ev = [tuple(map(int, m)) for m in re.findall(r"EV (\d+) (\d+) (\d+) (\d+)", r.stderr.decode())]
        rows.append((name, len(pkg), direct, 0, fnv(r.stdout), ev[-1][2], len(ev)))
        print(name, "hash %08x" % fnv(r.stdout), "events", ev)
    else:
        rows.append((name, len(pkg), direct, EXPRC[name], 0, 0, 0)); print(name, "expected verify rc", EXPRC[name])
h.append("static const upd_case_t upd_cases[] = {")
for n, ln, d, rc, hs, stt, nev in rows:
    h.append(f'  {{ "{n}", pkg_{n}, {ln}u, {d}, {rc}, 0x{hs:08x}u, {stt}, {nev} }},')
h += ["};", f"#define UPD_CASES {len(rows)}", "#endif"]
open(out + "/pkgs.h", "w").write("\n".join(h) + "\n")
