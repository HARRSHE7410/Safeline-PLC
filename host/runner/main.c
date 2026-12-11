#include <stdio.h>
#include <stdlib.h>
#ifdef _WIN32
#include <io.h>
#include <fcntl.h>
#endif
#include "controller.h"
int main(int argc, char **argv) {
    if (argc < 7 || argc > 8) { fprintf(stderr, "usage: setpoint torque_max kp ki dt sum_sq\n"); return 2; }
#ifdef _WIN32
    _setmode(_fileno(stdin), _O_BINARY); _setmode(_fileno(stdout), _O_BINARY);
#endif
    ctrl_cfg_t cfg = { atof(argv[1]), atof(argv[2]), atof(argv[3]), atof(argv[4]), atof(argv[5]), atof(argv[6]), argc == 8 ? atoi(argv[7]) : 0 };
    ctrl_t c; ctrl_init(&c, &cfg);
    uint8_t in[SENSOR_FRAME_LEN], outb[ACT_FRAME_LEN];
    while (fread(in, 1, SENSOR_FRAME_LEN, stdin) == SENSOR_FRAME_LEN) {
        sensor_t s; actuator_t a = {0};
        if (sensor_parse(in, &s) == 0) ctrl_step(&c, &s, &a);
        actuator_build(&a, outb);
        fwrite(outb, 1, ACT_FRAME_LEN, stdout); fflush(stdout);
    }
    return 0;
}
