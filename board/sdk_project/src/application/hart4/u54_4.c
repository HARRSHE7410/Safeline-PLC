#include <stdint.h>
#include <string.h>
#include "pic64gx_hal/mss_hal.h"
#include "mss_mmuart/mss_uart.h"
#include "controller.h"
#include "guard.h"
#include "vectors.h"
#include "sig.h"
#include "monocypher-ed25519.h"

static void pr(const char *s) { MSS_UART_polled_tx(&g_mss_uart0_lo, (const uint8_t *)s, (uint32_t)strlen(s)); }
static void prd(uint64_t v) { char b[24]; int i = 23; b[i] = 0; if (!v) b[--i] = '0'; while (v) { b[--i] = (char)('0' + v % 10); v /= 10; } pr(&b[i]); }
static void prx(uint32_t v) { char b[9]; for (int i = 7; i >= 0; i--) { b[i] = "0123456789abcdef"[v & 15]; v >>= 4; } b[8] = 0; pr(b); }
static uint64_t cyc(void) { uint64_t c; __asm__ volatile("csrr %0, mcycle" : "=r"(c)); return c; }
static uint32_t fnv(uint32_t h, const uint8_t *p, int n) { while (n--) { h ^= *p++; h *= 16777619u; } return h; }

static void run_case(const vec_case_t *vc)
{
    ctrl_cfg_t tc = { V_SP, V_TQ, 0.1, 5.0, V_DT, V_S, 0 };
    ctrl_cfg_t cc = { V_SP, V_TQ, vc->kp, vc->ki, V_DT, V_S, vc->variant };
    static ctrl_t trust, cand; static guard_t g;
    ctrl_init(&trust, &tc); ctrl_init(&cand, &cc);
    guard_init(&g, V_TMIN, V_TMAX, V_RATE, V_TQ, V_TEMP);
    uint32_t h = 2166136261u; uint64_t sum = 0, mx = 0, mn = ~0ull;
    uint8_t outb[ACT_FRAME_LEN];
    for (int i = 0; i < VEC_N; i++) {
        sensor_t s; actuator_t at = {0}, ac = {0}, a = {0};
        uint64_t t0 = cyc();
        if (sensor_parse(&vec_frames[i * SENSOR_FRAME_LEN], &s) == 0) {
            ctrl_step(&trust, &s, &at); ctrl_step(&cand, &s, &ac);
            guard_select(&g, &s, &at, &ac, &a); if (!g.tripped) ctrl_track(&trust, &s, &a);
        }
        uint64_t dt = cyc() - t0;
        sum += dt; if (dt > mx) mx = dt; if (dt < mn) mn = dt;
        actuator_build(&a, outb);
        h = fnv(h, outb, ACT_FRAME_LEN);
    }
    pr(vc->name); pr(": hash "); prx(h); pr(" expected "); prx(vc->hash);
    pr((h == vc->hash && g.tripped == vc->trip && (!g.tripped || (g.trip_cycle == vc->trip_cycle && g.reason == vc->reason))) ? "  PASS" : "  FAIL");
    pr("\r\n  trip "); prd((uint64_t)g.tripped); pr(" cycle "); prd(g.trip_cycle); pr(" reason "); prd((uint64_t)g.reason);
    pr("\r\n  cycles/step min "); prd(mn); pr(" avg "); prd(sum / VEC_N); pr(" max "); prd(mx); pr("  (-O2, hart 1)\r\n");
}

void u54_4(void)
{
    clear_soft_interrupt();
    set_csr(mie, MIP_MSIP);
    (void) mss_config_clk_rst(MSS_PERIPH_MMUART0, (uint8_t) 1, PERIPHERAL_ON);
    MSS_UART_init(&g_mss_uart0_lo, MSS_UART_115200_BAUD, MSS_UART_DATA_8_BITS | MSS_UART_NO_PARITY | MSS_UART_ONE_STOP_BIT);
    pr("\r\nSAFELINE replay on hart 1\r\n");
    for (int i = 0; i < VEC_CASES; i++) run_case(&vec_cases[i]);
    { uint64_t t = cyc(); int ok = crypto_ed25519_check(sig_sig, sig_pk, sig_msg, sizeof sig_msg); t = cyc() - t;
      static uint8_t bad[sizeof sig_msg]; memcpy(bad, sig_msg, sizeof bad); bad[0] ^= 1;
      int no = crypto_ed25519_check(sig_sig, sig_pk, bad, sizeof bad);
      pr("ed25519 1KB: "); pr((ok == 0 && no != 0) ? "PASS" : "FAIL"); pr(" cycles "); prd(t); pr("\r\n"); }
    pr("DONE\r\n");
    while (1u) { }
}



