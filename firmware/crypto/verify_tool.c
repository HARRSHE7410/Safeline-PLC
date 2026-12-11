#include <stdio.h>
#include <stdlib.h>
#include "monocypher-ed25519.h"
static long rd(const char *p, uint8_t *b, long max) {
    FILE *f = fopen(p, "rb"); if (!f) return -1;
    long n = (long)fread(b, 1, max, f); fclose(f); return n;
}
int main(int c, char **v) {
    uint8_t pk[32], sg[64], m[4096];
    if (c != 4) return 2;
    if (rd(v[1], pk, 32) != 32 || rd(v[2], sg, 64) != 64) return 2;
    long n = rd(v[3], m, 4096); if (n < 0) return 2;
    return crypto_ed25519_check(sg, pk, m, (size_t)n) == 0 ? 0 : 1;
}
