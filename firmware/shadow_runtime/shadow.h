#ifndef SHADOW_H
#define SHADOW_H
#include "guard.h"
enum { ST_TRUSTED, ST_SHADOW, ST_ACTIVE, ST_COMMITTED, ST_REJECTED, ST_ROLLED_BACK };
typedef struct { uint32_t cycle; int from, to, reason; } sh_event_t;
typedef struct {
    int state, nev; uint32_t count, shadow_cycles, monitor_cycles, cur_version, compat;
    double max_diff; sh_event_t ev[16];
} shadow_t;
void shadow_init(shadow_t *s, uint32_t shadow_cycles, uint32_t monitor_cycles, uint32_t cur_version, uint32_t compat);
int shadow_offer(shadow_t *s, uint32_t cycle, uint32_t version, uint32_t compat); /* 0 accepted */
void shadow_step(shadow_t *s, guard_t *g, const sensor_t *se, const actuator_t *t,
                 const actuator_t *c, actuator_t *out, uint32_t cycle);
#endif
