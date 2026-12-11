import json, math, sys
sys.path.insert(0, "host/simulator")
import frames

def load_params(path="common/config/plant_params.json"):
    with open(path) as f:
        return json.load(f)

class Plant:
    """Torque sign: R1 = braking torque, R2 = drive torque, R3 = drive torque."""
    def __init__(self, p):
        self.p = p
        self.dt = p["dt_s"]
        self.r = [p["r_full_m"], p["r_mid_m"], p["r_core_m"]]
        self.T = [p["tension_nom_N"], p["tension_nom_N"]]
        EA, v = p["EA_N"], p["line_speed_mps"]
        v1 = v
        v2 = v1 * (1 + self.T[0] / EA)
        v3 = v2 * (1 + self.T[1] / EA)
        self.w = [v1 / self.r[0], v2 / self.r[1], v3 / self.r[2]]
        self.temp = p["ambient_C"]
        self.iv = 0.0
        self.w_ref = v / self.r[1]
        self.k_roll = 0.5 * p["density_kgm3"] * math.pi * p["width_m"]

    def J(self, i):
        if i == 1:
            return self.p["J_mid"]
        rc = self.p["r_core_m"]
        return self.p["J_core"] + self.k_roll * (self.r[i] ** 4 - rc ** 4)

    def speeds(self):
        return [self.w[i] * self.r[i] for i in range(3)]

    def step(self, tq):
        p, dt, b = self.p, self.dt, self.p["friction_Nms"]
        r, w, T = self.r, self.w, self.T
        a1 = (r[0] * T[0] - tq[0] - b * w[0]) / self.J(0)
        e = self.w_ref - w[1]
        self.iv += e * dt
        tq2 = 0.5 * e + 5.0 * self.iv
        a2 = (tq2 - r[1] * T[0] + r[1] * T[1] - b * w[1]) / self.J(1)
        a3 = (tq[2] - r[2] * T[1] - b * w[2]) / self.J(2)
        w[0] += a1 * dt; w[1] += a2 * dt; w[2] += a3 * dt
        v = self.speeds()
        k = p["EA_N"] / p["span_len_m"]
        for s in range(2):
            T[s] += (k * (v[s + 1] - v[s]) - v[s] / p["span_len_m"] * T[s]) * dt
            T[s] = max(T[s], 0.0)
        h = p["thickness_m"]
        r[0] = max(r[0] - h * w[0] / (2 * math.pi) * dt, p["r_core_m"])
        r[2] = min(r[2] + h * w[2] / (2 * math.pi) * dt, p["r_full_m"])
        heat = p["heat_W_per_Nm2"] * sum(q * q for q in (tq[0], tq2, tq[2]))
        cool = (self.temp - p["ambient_C"]) / p["thermal_res_KperW"]
        self.temp += (heat - cool) / p["thermal_cap_JperK"] * dt

    def sensor_frame(self, seq):
        v = self.speeds()
        ts = (seq * round(self.p["period_s"] * 1e6)) & 0xFFFFFFFF
        return frames.pack_sensor(
            seq, ts, round(self.T[0] * 1000), round(self.T[1] * 1000),
            round(v[0] * 1e6), round(v[1] * 1e6), round(v[2] * 1e6),
            round(2 * self.r[2] * 1e6), round(self.temp * 100), 0x1F)
