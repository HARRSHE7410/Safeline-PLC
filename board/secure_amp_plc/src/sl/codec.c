#include "codec.h"
static uint32_t rd32(const uint8_t *p) {
    return (uint32_t)p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24;
}
static void wr32(uint8_t *p, uint32_t v) {
    p[0] = v & 255; p[1] = (v >> 8) & 255; p[2] = (v >> 16) & 255; p[3] = (v >> 24) & 255;
}
static void wr16(uint8_t *p, uint16_t v) { p[0] = v & 255; p[1] = v >> 8; }
uint16_t crc16(const uint8_t *d, size_t n) {
    uint16_t c = 0xFFFF;
    for (size_t i = 0; i < n; i++) {
        c ^= (uint16_t)(d[i] << 8);
        for (int k = 0; k < 8; k++) c = (c & 0x8000) ? (uint16_t)((c << 1) ^ 0x1021) : (uint16_t)(c << 1);
    }
    return c;
}
int sensor_parse(const uint8_t *b, sensor_t *o) {
    if (b[0] != 0x53 || b[1] != 0x4C) return -1;
    if (b[2] != 1 || b[3] != 1) return -2;
    if ((b[8] | (b[9] << 8)) != 31) return -3;
    uint16_t crc = (uint16_t)(b[41] | (b[42] << 8));
    if (crc != crc16(b + 2, 39)) return -4;
    o->seq = rd32(b + 4); o->ts_us = rd32(b + 10);
    o->t_mN[0] = (int32_t)rd32(b + 14); o->t_mN[1] = (int32_t)rd32(b + 18);
    for (int i = 0; i < 3; i++) o->v_um_s[i] = (int32_t)rd32(b + 22 + 4 * i);
    o->diam_um = rd32(b + 34);
    o->temp_cdeg = (int16_t)(b[38] | (b[39] << 8));
    o->flags = b[40];
    return 0;
}
void actuator_build(const actuator_t *a, uint8_t *b) {
    b[0] = 0x53; b[1] = 0x4C; b[2] = 1; b[3] = 2;
    wr32(b + 4, a->seq); wr16(b + 8, 17); wr32(b + 10, a->ts_us);
    for (int i = 0; i < 3; i++) wr32(b + 14 + 4 * i, (uint32_t)a->torque_uNm[i]);
    b[26] = a->valid;
    wr16(b + 27, crc16(b + 2, 25));
}
