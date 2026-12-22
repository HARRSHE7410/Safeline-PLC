#include <string.h>
#include "stress.h"
#define STRESS_PARK 1   /* 1 = idle workers sleep (wfi) instead of spinning */
#if STRESS_PARK
#include "pic64gx_hal/mss_hal.h"
#endif
#include "monocypher-ed25519.h"
#include "update.h"
static volatile uint32_t g_mask;
static const uint8_t *volatile g_sig;
static const uint8_t *volatile g_pk;
static const uint8_t *volatile g_msg;
static volatile size_t g_n;
static volatile uint64_t g_work[3];
static volatile int g_sink;
static volatile uint64_t g_hid[3] = {99, 99, 99};
void stress_set_data(const uint8_t *sig, const uint8_t *pk, const uint8_t *msg, size_t n) {
    g_sig = sig; g_pk = pk; g_msg = msg; g_n = n; __sync_synchronize();
}
void stress_set_mask(uint32_t m) {
    g_mask = m; __sync_synchronize();
#if STRESS_PARK
    for (uint32_t h = 1; h <= 3; h++) raise_soft_interrupt(h);
#endif
}
uint64_t stress_work(int k) { return g_work[k]; }
uint64_t stress_hid(int k) { return g_hid[k]; }
void stress_worker(int k) {
    uint8_t *a = (uint8_t *)STRESS_DDR_BASE, *b = a + STRESS_DDR_BYTES;
    { uint64_t h; __asm__ volatile("csrr %0, mhartid" : "=r"(h)); g_hid[k] = h; __sync_synchronize(); }
#if STRESS_PARK
    set_csr(mie, MIP_MSIP);
#endif
    for (;;) {
        if (k == 0) upd_service();   /* hart 1 doubles as the update manager */
        #if STRESS_PARK
        if (!(g_mask & (1u << k))) { __asm__ volatile("wfi"); clear_soft_interrupt(); continue; }
#else
        if (!(g_mask & (1u << k))) continue;
#endif
        if (k < 2) { if (g_sig && g_n) g_sink += crypto_ed25519_check(g_sig, g_pk, g_msg, g_n); }
        else { memcpy(b, a, STRESS_DDR_BYTES); memcpy(a, b, STRESS_DDR_BYTES); }
        g_work[k]++;
    }
}

