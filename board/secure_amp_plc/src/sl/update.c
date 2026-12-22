#include <string.h>
#include "update.h"
#include "monocypher-ed25519.h"
#define HDR 48u
upd_mbox_t g_upd;
/* same checks and exit codes as firmware/crypto/verify_pkg.c: 10 short, 11 magic, 12 compat, 13 length, 14 hash, 15 signature, 16 version */
int upd_verify(const uint8_t *pk, const uint8_t *pkg, uint32_t n, uint32_t compat, uint32_t last, uint32_t *ver, uint32_t *fc)
{
    uint8_t h[64];
    if (n < HDR + 64u) return 10;
    if (memcmp(pkg, "SLPK", 4)) return 11;
    uint32_t c = (uint32_t)pkg[6] | (uint32_t)pkg[7] << 8;
    uint32_t v = (uint32_t)pkg[8] | (uint32_t)pkg[9] << 8 | (uint32_t)pkg[10] << 16 | (uint32_t)pkg[11] << 24;
    uint32_t len = (uint32_t)pkg[12] | (uint32_t)pkg[13] << 8 | (uint32_t)pkg[14] << 16 | (uint32_t)pkg[15] << 24;
    *ver = v; *fc = c;
    if (c != compat) return 12;
    if (len != n - HDR - 64u) return 13;
    crypto_sha512(h, pkg + HDR, len);
    if (memcmp(h, pkg + 16, 32)) return 14;
    if (crypto_ed25519_check(pkg + HDR + len, pk, pkg, HDR + len)) return 15;
    if (v <= last) return 16;
    return 0;
}
/* payload: "variant=<int>;kp=<decimal>;ki=<decimal>"; decimals are mantissa / 10^k so they match strtod exactly */
static const uint8_t *lit(const uint8_t *p, const uint8_t *e, const char *s)
{
    while (*s) { if (p >= e || *p != (uint8_t)*s) return 0; p++; s++; }
    return p;
}
static const uint8_t *num(const uint8_t *p, const uint8_t *e, double *out)
{
    double m = 0, d = 1; int neg = 0, any = 0;
    if (p < e && *p == '-') { neg = 1; p++; }
    while (p < e && *p >= '0' && *p <= '9') { m = m * 10 + (*p++ - '0'); any = 1; }
    if (p < e && *p == '.') { p++; while (p < e && *p >= '0' && *p <= '9') { m = m * 10 + (*p++ - '0'); d *= 10; any = 1; } }
    if (!any) return 0;
    m /= d; *out = neg ? -m : m; return p;
}
int upd_parse(const uint8_t *p, uint32_t len, int *variant, double *kp, double *ki)
{
    const uint8_t *e = p + len; double v;
    if (!(p = lit(p, e, "variant=")) || !(p = num(p, e, &v))) return 1;
    *variant = (int)v;
    if (!(p = lit(p, e, ";kp=")) || !(p = num(p, e, kp))) return 1;
    if (!(p = lit(p, e, ";ki=")) || !(p = num(p, e, ki))) return 1;
    return p == e ? 0 : 1;
}
void upd_service(void)
{
    if (!g_upd.req) return;
    __sync_synchronize();
    if (g_upd.hang) { for (;;) { } }          /* fault injection: the update manager hangs */
    uint32_t v = 0, fc = 0;
    int rc = upd_verify(g_upd.pk, g_upd.pkg, g_upd.n, g_upd.compat, g_upd.last_ver, &v, &fc);
    g_upd.ver = v; g_upd.fc = fc; g_upd.variant = 0; g_upd.kp = 0; g_upd.ki = 0;
    if (rc == 0 && upd_parse(g_upd.pkg + HDR, g_upd.n - HDR - 64u, &g_upd.variant, &g_upd.kp, &g_upd.ki)) rc = 17;
    g_upd.rc = (uint32_t)rc;
    __sync_synchronize();
    g_upd.req = 0; g_upd.done = 1;
    __sync_synchronize();
}
