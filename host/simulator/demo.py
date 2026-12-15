"""SafeLine-PLC demo. Run from the repo root: python host/simulator/demo.py"""
import sys, subprocess, pathlib

# Reuse run() from experiment.py without re-running the whole experiment.
exec(open("host/simulator/experiment.py").read().split("R = {}")[0])
sys.path.insert(0, "host/signing_tool")
from signer import make_package, pubkey
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

plt.switch_backend("TkAgg")


def verify(pkg, last):
    pathlib.Path("build/pkg.bin").write_bytes(pkg)
    return subprocess.run(["build/verify_pkg.exe", "build/pk.bin", "build/pkg.bin", "1", str(last)],
                          capture_output=True).returncode


print("Simulating (bad controller without and with guard)...")
off = run(1, 0.0, 0.0, 0, 0)   # no_diameter_ff, no guard
on = run(1, 0.0, 0.0, 1, 0)    # same controller, guard in same loop

t = [i * 0.01 for i in range(len(off["T1"]))]
fig, ax = plt.subplots(figsize=(10, 5))
ax.set_xlim(0, t[-1])
ax.set_ylim(min(off["tmin"], on["tmin"]) - 5, off["tmax"] + 5)
ax.axhspan(30, 70, color="green", alpha=0.12, label="safe tension 30-70 N")
ax.set_xlabel("time (s)")
ax.set_ylabel("span 1 tension (N)")


def animate(data, color, label, title, trip=None):
    ax.set_title(title)
    line, = ax.plot([], [], color=color, label=label)
    ax.legend(loc="upper left")
    marked = False
    for end in range(80, len(t) + 80, 80):
        if not plt.fignum_exists(fig.number):
            sys.exit()
        line.set_data(t[:end], data[:end])
        if trip is not None and not marked and t[min(end, len(t)) - 1] >= trip:
            ax.axvline(trip, color="k", ls="--", label=f"guard switches at {trip:.1f} s")
            ax.legend(loc="upper left")
            marked = True
        plt.pause(0.03)
    plt.pause(1.5)


animate(off["T1"], "red", "no guard", "Scene 1: faulty update, no guard")
print(f"Scene 1: peak {off['tmax']:.1f} N, outside limits {off['out_s']:.2f} s")

animate(on["T1"], "blue", "with guard", "Scene 2: same faulty update, guard on", on["trip_s"])
print(f"Scene 2: peak {on['tmax']:.1f} N, outside limits {on['out_s']:.2f} s, reason: {on['reason']}")

key = Ed25519PrivateKey.generate()
pathlib.Path("build/pk.bin").write_bytes(pubkey(key))
good = make_package(key, 2, b"kp=0.1;ki=5.0")
bad = bytearray(good)
bad[60] ^= 1   # flip one bit

lines = []
for name, pkg, last, want in [("genuine update", good, 1, 0),
                              ("tampered update", bytes(bad), 1, 14),
                              ("replayed update", good, 2, 16)]:
    code = verify(pkg, last)
    result = "ACCEPTED" if code == 0 else "REJECTED"
    note = "" if code == want else f"  (unexpected exit code {code})"
    lines.append(f"{name}: {result}{note}")
    print("Scene 3:", lines[-1])

ax.set_title("Scene 3: update security")
ax.text(0.5, 0.06, "\n".join(lines), transform=ax.transAxes, ha="center", va="bottom",
        fontsize=12, bbox=dict(facecolor="white", edgecolor="black"))
plt.show()

