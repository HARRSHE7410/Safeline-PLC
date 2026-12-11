#include <string.h>
#include "shadow.h"
/* extra reasons: 20 compat id, 21 version not newer, 22 busy */
static void set(shadow_t *s, uint32_t cyc, int to, int reason) {
    if (s->nev < 16) { sh_event_t *e = &s->ev[s->nev++]; e->cycle = cyc; e->from = s->state; e->to = to; e->reason = reason; }
    s->state = to; s->count = 0;
}
void shadow_init(shadow_t *s, uint32_t sc, uint32_t mc, uint32_t ver, uint32_t compat) {
    memset(s, 0, sizeof *s); s->shadow_cycles = sc; s->monitor_cycles = mc; s->cur_version = ver; s->compat = compat;
}
int shadow_offer(shadow_t *s, uint32_t cyc, uint32_t ver, uint32_t compat) {
    int r = 0;
    if (s->state != ST_TRUSTED) r = 22;
    else if (compat != s->compat) r = 20;
    else if (ver <= s->cur_version) r = 21;
    if (r) { if (s->state == ST_TRUSTED) set(s, cyc, ST_REJECTED, r); return r; }
    set(s, cyc, ST_SHADOW, 0); return 0;
}
void shadow_step(shadow_t *s, guard_t *g, const sensor_t *se, const actuator_t *t,
                 const actuator_t *c, actuator_t *out, uint32_t cycle) {
    if (!g->have_last) { for (int i = 0; i < 3; i++) g->last[i] = t->torque_uNm[i]; g->have_last = 1; }
    *out = *t;
    if (s->state == ST_SHADOW) {
        int r = guard_check(g, se, c);
        for (int i = 0; i < 3; i++) {
            double d = (double)c->torque_uNm[i] - t->torque_uNm[i]; if (d < 0) d = -d;
            if (d > s->max_diff) s->max_diff = d;
        }
        if (r) set(s, cycle, ST_REJECTED, r);
        else if (++s->count >= s->shadow_cycles) set(s, cycle, ST_ACTIVE, 0); /* candidate controls from next cycle */
    } else if (s->state == ST_ACTIVE || s->state == ST_COMMITTED) {
        int r = guard_check(g, se, c);
        if (r) set(s, cycle, ST_ROLLED_BACK, r);
        else {
            *out = *c;
            if (s->state == ST_ACTIVE && ++s->count >= s->monitor_cycles) set(s, cycle, ST_COMMITTED, 0);
        }
    }
    for (int i = 0; i < 3; i++) g->last[i] = out->torque_uNm[i];
    g->last_seq = se->seq; g->have_seq = 1; g->n++;
}
