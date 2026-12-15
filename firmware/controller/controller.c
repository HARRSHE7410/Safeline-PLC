#include <math.h>
#include "controller.h"
void ctrl_init(ctrl_t *c, const ctrl_cfg_t *cfg) {
    c->cfg = *cfg; c->integ[0] = c->integ[1] = 0.0;
}
/* PI with feedforward, output clamp, and conditional-integration anti-windup */
static double pi_axis(ctrl_t *c, int i, double ff, double e) {
    double mx = c->cfg.torque_max_uNm;
    double ni = c->integ[i] + c->cfg.ki * e * c->cfg.dt_s;
    double u = ff + c->cfg.kp * e + ni;
    int pushing = (u > mx && e > 0) || (u < 0 && e < 0);
    if (!pushing) c->integ[i] = ni;
    u = ff + c->cfg.kp * e + c->integ[i];
    if (u > mx) u = mx;
    if (u < 0) u = 0;
    return u;
}
void ctrl_step(ctrl_t *c, const sensor_t *s, actuator_t *out) {
    out->seq = s->seq; out->ts_us = s->ts_us;
    out->torque_uNm[0] = out->torque_uNm[1] = out->torque_uNm[2] = 0;
    if ((s->flags & 0x1F) != 0x1F) { out->valid = 0; return; }
    double r3 = s->diam_um / 2.0;
    double r1sq = c->cfg.sum_sq_um2 - r3 * r3;
    double r1 = r1sq > 0 ? sqrt(r1sq) : 0.0;
    double sp = c->cfg.setpoint_mN;
    /* torque[uNm] = tension[mN] * radius[um] / 1000 */
    double f1 = sp * r1 / 1000.0, f3 = sp * r3 / 1000.0;
    if (c->cfg.variant == 1) { f1 = sp * 80000.0 / 1000.0; f3 = sp * 30000.0 / 1000.0; } /* fixed start radii */
    if (c->cfg.variant == 3) {
        out->torque_uNm[0] = out->torque_uNm[2] = (int32_t)c->cfg.torque_max_uNm;
        out->valid = 1; return;
    }
    if ((c->cfg.variant == 4 && s->seq >= 1300) || (c->cfg.variant == 6 && s->seq >= 2000)) {
        out->torque_uNm[0] = out->torque_uNm[2] = (int32_t)c->cfg.torque_max_uNm;
        out->valid = 1; return;
    }
    if (c->cfg.variant == 5 && s->seq >= 1300) {
        double k = 1.0 + 0.002 * (s->seq - 1300); if (k > 3.0) k = 3.0;
        f1 *= k; f3 *= k;
    }
    double u1 = pi_axis(c, 0, f1, sp - s->t_mN[0]);
    double u3 = pi_axis(c, 1, f3, sp - s->t_mN[1]);
    out->torque_uNm[0] = (int32_t)(u1 + 0.5);
    out->torque_uNm[2] = (int32_t)(u3 + 0.5);
    out->valid = 1;
}

/* Bumpless transfer: make the integrator match the torque actually applied (variant 0 only) */
void ctrl_track(ctrl_t *c, const sensor_t *s, const actuator_t *applied) {
    if ((s->flags & 0x1F) != 0x1F || !applied->valid) return;
    double r3 = s->diam_um / 2.0;
    double r1sq = c->cfg.sum_sq_um2 - r3 * r3;
    double r1 = r1sq > 0 ? sqrt(r1sq) : 0.0;
    double sp = c->cfg.setpoint_mN;
    double ff[2] = { sp * r1 / 1000.0, sp * r3 / 1000.0 };
    int idx[2] = { 0, 2 };
    for (int i = 0; i < 2; i++)
        c->integ[i] = applied->torque_uNm[idx[i]] - ff[i] - c->cfg.kp * (sp - s->t_mN[i]);
}
