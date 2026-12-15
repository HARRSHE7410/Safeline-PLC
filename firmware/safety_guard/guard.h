#ifndef GUARD_H
#define GUARD_H
#include "controller.h"
typedef struct { double tmin_mN, tmax_mN, rate_uNm, torque_max_uNm, temp_max_cdeg;
                 int32_t last[3]; int have_last, have_seq, tripped, reason;
                 uint32_t last_seq, n, trip_cycle; int delay, pend; } guard_t;
void guard_init(guard_t *g, double tmin, double tmax, double rate, double tq_max, double temp_max);
void guard_select(guard_t *g, const sensor_t *s, const actuator_t *trusted,
                  const actuator_t *cand, actuator_t *out);
int guard_check(const guard_t *g, const sensor_t *s, const actuator_t *c);
#endif
