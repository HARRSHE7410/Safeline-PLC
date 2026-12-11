#include <stdio.h>
#include <stdlib.h>
#ifdef _WIN32
#include <io.h>
#include <fcntl.h>
#endif
#include "shadow.h"
int main(int argc, char **argv) {
    if (argc != 19) { fprintf(stderr, "bad args\n"); return 2; }
#ifdef _WIN32
    _setmode(_fileno(stdin), _O_BINARY); _setmode(_fileno(stdout), _O_BINARY);
#endif
    double sp = atof(argv[1]), tq = atof(argv[2]), dt = atof(argv[3]), S = atof(argv[4]);
    ctrl_cfg_t tc = { sp, tq, 0.1, 5.0, dt, S, 0 };
    ctrl_cfg_t cc = { sp, tq, atof(argv[10]), atof(argv[11]), dt, S, atoi(argv[9]) };
    ctrl_t trust, cand; ctrl_init(&trust, &tc); ctrl_init(&cand, &cc);
    guard_t g; guard_init(&g, atof(argv[5]), atof(argv[6]), atof(argv[7]), tq, atof(argv[8]));
    int deliver = atoi(argv[12]);
    uint32_t cand_ver = (uint32_t)atoi(argv[15]), cand_compat = (uint32_t)atoi(argv[17]);
    shadow_t sh; shadow_init(&sh, (uint32_t)atoi(argv[13]), (uint32_t)atoi(argv[14]), (uint32_t)atoi(argv[16]), (uint32_t)atoi(argv[18]));
    uint8_t in[SENSOR_FRAME_LEN], outb[ACT_FRAME_LEN]; uint32_t cycle = 0; int have_seq = 0; uint32_t last_seq = 0;
    while (fread(in, 1, SENSOR_FRAME_LEN, stdin) == SENSOR_FRAME_LEN) {
        sensor_t s; actuator_t at = {0}, ac = {0}, a = {0};
        if ((int)cycle == deliver) shadow_offer(&sh, cycle, cand_ver, cand_compat);
        if (sensor_parse(in, &s) == 0 && !(have_seq && s.seq <= last_seq)) {
            have_seq = 1; last_seq = s.seq;
            ctrl_step(&trust, &s, &at); ctrl_step(&cand, &s, &ac);
            shadow_step(&sh, &g, &s, &at, &ac, &a, cycle);
        }
        actuator_build(&a, outb);
        fwrite(outb, 1, ACT_FRAME_LEN, stdout); fflush(stdout); cycle++;
    }
    for (int i = 0; i < sh.nev; i++) fprintf(stderr, "EV %u %d %d %d\n", (unsigned)sh.ev[i].cycle, sh.ev[i].from, sh.ev[i].to, sh.ev[i].reason);
    fprintf(stderr, "DIFF %.0f\n", sh.max_diff);
    return 0;
}
