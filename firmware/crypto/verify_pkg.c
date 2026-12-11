#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "monocypher-ed25519.h"
#define HDR 48
static long rd(const char *p, uint8_t *b, long max) {
    FILE *f = fopen(p, "rb"); if (!f) return -1;
    long n = (long)fread(b, 1, max, f); fclose(f); return n;
}
/* exit: 0 ok, 10 short, 11 magic, 12 compat, 13 length, 14 hash, 15 signature, 16 version(replay) */
int main(int c, char **v) {
    static uint8_t pk[32], pkg[65536], h[64];
    if (c != 5) return 2;
    if (rd(v[1], pk, 32) != 32) return 2;
    long n = rd(v[2], pkg, sizeof pkg); if (n < 0) return 2;
    unsigned compat = (unsigned)atoi(v[3]); unsigned last = (unsigned)strtoul(v[4], 0, 10);
    if (n < HDR + 64) return 10;
    if (memcmp(pkg, "SLPK", 4)) return 11;
    unsigned fc = pkg[6] | pkg[7] << 8;
    unsigned ver = pkg[8] | pkg[9] << 8 | pkg[10] << 16 | (unsigned)pkg[11] << 24;
    unsigned len = pkg[12] | pkg[13] << 8 | pkg[14] << 16 | (unsigned)pkg[15] << 24;
    if (fc != compat) return 12;
    if ((long)len != n - HDR - 64) return 13;
    crypto_sha512(h, pkg + HDR, len);
    if (memcmp(h, pkg + 16, 32)) return 14;
    if (crypto_ed25519_check(pkg + HDR + len, pk, pkg, HDR + len)) return 15;
    if (ver <= last) return 16;
    return 0;
}
