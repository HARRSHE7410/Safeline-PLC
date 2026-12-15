#include <string.h>
#include "guard.h"
void guard_init(guard_t *g, double tmin, double tmax, double rate, double tq_max, double temp_max) {
    memset(g, 0, sizeof *g);
    g->tmin_mN = tmin; g->tmax_mN = tmax; g->rate_uNm = rate;
    g->torque_max_uNm = tq_max; g->temp_max_cdeg = temp_max;
}
/* reasons: 1 sensor flags, 2 stale seq, 3 cand invalid, 4 torque range,
            5 torque rate, 6 tension, 7 temperature */
int guard_check(const guard_t *g, const sensor_t *s, const actuator_t *c) {
    if ((s->flags & 0x1F) != 0x1F) return 1;
    if (g->have_seq && s->seq <= g->last_seq) return 2;
    if (!c->valid) return 3;
    for (int i = 0; i < 3; i++) {
        if (c->torque_uNm[i] < 0 || c->torque_uNm[i] > g->torque_max_uNm) return 4;
        double d = (double)c->torque_uNm[i] - g->last[i];
        if (d > g->rate_uNm || d < -g->rate_uNm) return 5;
    }
    for (int i = 0; i < 2; i++)
        if (s->t_mN[i] < g->tmin_mN || s->t_mN[i] > g->tmax_mN) return 6;
    if (s->temp_cdeg > g->temp_max_cdeg) return 7;
    return 0;
}
void guard_select(guard_t *g, const sensor_t *s, const actuator_t *trusted,
                  const actuator_t *cand, actuator_t *out) {
    if (!g->have_last) {
        for (int i = 0; i < 3; i++) g->last[i] = trusted->torque_uNm[i];
        g->have_last = 1;
    }
    if (!g->tripped) {
        int r = guard_check(g, s, cand);
        if (g->pend) g->tripped = 1;            /* delayed guard: act one cycle after detection */
        else if (r) { g->reason = r; g->trip_cycle = g->n; if (g->delay) g->pend = 1; else g->tripped = 1; }
    }
    *out = g->tripped ? *trusted : *cand;
    for (int i = 0; i < 3; i++) g->last[i] = out->torque_uNm[i];
    g->last_seq = s->seq; g->have_seq = 1; g->n++;
}
