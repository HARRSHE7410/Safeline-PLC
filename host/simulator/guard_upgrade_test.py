from pathlib import Path
import runpy

def main():
    src = Path("host/simulator/experiment.py").read_text().split("\nR = {}")[0]
    margin_expression = 'lim["tension_min_mN"] + 5000, lim["tension_max_mN"] - 5000'
    assert margin_expression in src, "Expected experiment source pattern not found"

    src = src.replace(
        margin_expression,
        'lim["tension_min_mN"] + MARGIN, lim["tension_max_mN"] - MARGIN'
    )

    namespace = {"__name__": "__main__"}
    exec(compile(src, "host/simulator/experiment.py", "exec"), namespace)

    run = namespace["run"]
    RS = namespace["RS"]
    RS[8] = "divergence"

    scenarios = [
        ("trusted", 0, 0.1, 5.0),
        ("good_candidate", 0, 0.15, 6.0),
        ("no_diameter_ff", 1, 0.0, 0.0),
        ("excess_gain", 2, 5.0, 250.0),
        ("saturated", 3, 0.1, 5.0),
    ]

    N = 10
    for MARGIN in (5000, 10000):
        print(f"--- trip margin {MARGIN/1000:.0f} N inside the 30-70 N envelope, {N} seeds ---")
        for name, variant, kp, ki in scenarios:
            results = [
                run(variant, kp, ki, 1, 0, seed=seed)
                for seed in range(1, N + 1)
            ]
            outputs = [r["out_s"] for r in results]
            trips = sum(r["trip_s"] is not None for r in results)
            reasons = sorted({r["reason"] for r in results if r["trip_s"] is not None})
            print(
                f"{name:16} out_s {min(outputs):5.2f}-{max(outputs):5.2f} "
                f"trips {trips:2d}/{N} "
                f"T {min(r['tmin'] for r in results):5.1f}-"
                f"{max(r['tmax'] for r in results):6.1f} N {reasons}",
                flush=True
            )

if __name__ == "__main__":
    main()
