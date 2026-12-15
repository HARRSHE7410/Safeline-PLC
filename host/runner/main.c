#include <stdio.h>
#include <stdlib.h>
#ifdef _WIN32
#include <io.h>
#include <fcntl.h>
#endif
#include "controller.h"
#include "guard.h"
int main(int argc, char **argv) {
    if (argc < 13 || argc > 14) {
        fprintf(stderr, "usage: setpoint tq_max kp ki dt sum_sq variant guard tmin tmax rate tempmax\n");
        return 2;
    }
#ifdef _WIN32
    _setmode(_fileno(stdin), _O_BINARY); _setmode(_fileno(stdout), _O_BINARY);
#endif
    ctrl_cfg_t cc = { atof(argv[1]), atof(argv[2]), atof(argv[3]), atof(argv[4]),
                      atof(argv[5]), atof(argv[6]), atoi(argv[7]) };
    ctrl_cfg_t tc = cc; tc.kp = 0.1; tc.ki = 5.0; tc.variant = 0;  /* trusted: fixed gains */
    ctrl_t cand, trust; ctrl_init(&cand, &cc); ctrl_init(&trust, &tc);
    int guard_on = atoi(argv[8]);
    guard_t g; guard_init(&g, atof(argv[9]), atof(argv[10]), atof(argv[11]), cc.torque_max_uNm, atof(argv[12])); g.delay = argc == 14 ? atoi(argv[13]) : 0;
    uint8_t in[SENSOR_FRAME_LEN], outb[ACT_FRAME_LEN];
    while (fread(in, 1, SENSOR_FRAME_LEN, stdin) == SENSOR_FRAME_LEN) {
        sensor_t s; actuator_t at = {0}, ac = {0}, a = {0};
        if (sensor_parse(in, &s) == 0) {
            ctrl_step(&trust, &s, &at); ctrl_step(&cand, &s, &ac);
            if (guard_on) { guard_select(&g, &s, &at, &ac, &a); if (!g.tripped && !g.pend) ctrl_track(&trust, &s, &a); } else a = ac;
        }
        actuator_build(&a, outb);
        fwrite(outb, 1, ACT_FRAME_LEN, stdout); fflush(stdout);
    }
    fprintf(stderr, "trip=%d cycle=%u reason=%d\n", g.tripped, g.trip_cycle, g.reason);
    return 0;
}



