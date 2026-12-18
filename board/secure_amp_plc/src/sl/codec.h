#ifndef CODEC_H
#define CODEC_H
#include <stdint.h>
#include <stddef.h>
#define SENSOR_FRAME_LEN 43
#define ACT_FRAME_LEN 29
typedef struct { uint32_t seq, ts_us; int32_t t_mN[2]; int32_t v_um_s[3];
                 uint32_t diam_um; int16_t temp_cdeg; uint8_t flags; } sensor_t;
typedef struct { uint32_t seq, ts_us; int32_t torque_uNm[3]; uint8_t valid; } actuator_t;
uint16_t crc16(const uint8_t *d, size_t n);
int sensor_parse(const uint8_t *b, sensor_t *o);   /* 0 ok, <0 error */
void actuator_build(const actuator_t *a, uint8_t *b);
#endif
