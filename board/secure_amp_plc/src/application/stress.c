#include <string.h>
#include "stress.h"
#include "monocypher-ed25519.h"
static volatile uint32_t g_mask;
static const uint8_t *volatile g_sig;
static const uint8_t *volatile g_pk;
static const uint8_t *volatile g_msg;
static volatile size_t g_n;
static volatile uint64_t g_work[3];
static volatile int g_sink;
void stress_set_data(const uint8_t *sig, const uint8_t *pk, const uint8_t *msg, size_t n) {
    g_sig = sig; g_pk = pk; g_msg = msg; g_n = n; __sync_synchronize();
}
void stress_set_mask(uint32_t m) { g_mask = m; __sync_synchronize(); }
uint64_t stress_work(int k) { return g_work[k]; }
void stress_worker(int k) {
    uint8_t *a = (uint8_t *)STRESS_DDR_BASE, *b = a + STRESS_DDR_BYTES;
    for (;;) {
        if (!(g_mask & (1u << k))) continue;
        if (k < 2) { if (g_sig && g_n) g_sink += crypto_ed25519_check(g_sig, g_pk, g_msg, g_n); }
        else { memcpy(b, a, STRESS_DDR_BYTES); memcpy(a, b, STRESS_DDR_BYTES); }
        g_work[k]++;
    }
}
