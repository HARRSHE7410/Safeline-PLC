#ifndef CONTROLLER_H
#define CONTROLLER_H
#include "codec.h"
typedef struct { double setpoint_mN, torque_max_uNm, kp, ki, dt_s, sum_sq_um2; int variant; } ctrl_cfg_t;
typedef struct { ctrl_cfg_t cfg; double integ[2]; } ctrl_t;
void ctrl_init(ctrl_t *c, const ctrl_cfg_t *cfg);
void ctrl_step(ctrl_t *c, const sensor_t *s, actuator_t *out);
void ctrl_track(ctrl_t *c, const sensor_t *s, const actuator_t *applied);
#endif

