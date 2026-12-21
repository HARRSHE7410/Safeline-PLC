#include <stdint.h>
#include <string.h>
#include "pic64gx_hal/mss_hal.h"
#include "mss_mmuart/mss_uart.h"
#include "controller.h"
#include "guard.h"
#include "vectors.h"
#include "sig.h"
#include "monocypher-ed25519.h"
#include "stress.h"
#include "shadow.h"
extern uint64_t stress_hid(int k);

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
    pr("\r\n  cycles/step min "); prd(mn); pr(" avg "); prd(sum / VEC_N); pr(" max "); prd(mx); pr("  (-O2)\r\n");
}


#define HB 32u
#define HN 512u
static uint32_t hist[HN + 1u];
static void measure(const char *label, const vec_case_t *vc)
{
    ctrl_cfg_t tc = { V_SP, V_TQ, 0.1, 5.0, V_DT, V_S, 0 };
    ctrl_cfg_t cc = { V_SP, V_TQ, vc->kp, vc->ki, V_DT, V_S, vc->variant };
    static ctrl_t trust, cand; static guard_t g;
    uint64_t n = 0, sum = 0, mx = 0, mn = ~0ull;
    for (uint32_t k = 0; k <= HN; k++) hist[k] = 0;
    uint32_t reps = (10000u + (uint32_t)VEC_N - 1u) / (uint32_t)VEC_N;
    for (uint32_t r = 0; r < reps; r++) {
        ctrl_init(&trust, &tc); ctrl_init(&cand, &cc);
        guard_init(&g, V_TMIN, V_TMAX, V_RATE, V_TQ, V_TEMP);
        for (int i = 0; i < VEC_N; i++) {
            sensor_t s; actuator_t at = {0}, ac = {0}, a = {0};
            uint64_t t0 = cyc();
            if (sensor_parse(&vec_frames[i * SENSOR_FRAME_LEN], &s) == 0) {
                ctrl_step(&trust, &s, &at); ctrl_step(&cand, &s, &ac);
                guard_select(&g, &s, &at, &ac, &a); if (!g.tripped) ctrl_track(&trust, &s, &a);
            }
            uint64_t dt = cyc() - t0;
            sum += dt; n++; if (dt > mx) mx = dt; if (dt < mn) mn = dt;
            uint64_t bin = dt / HB; hist[bin >= HN ? HN : bin]++;
        }
    }
    uint64_t need = (n * 99u + 99u) / 100u, cum = 0, p99 = 0; uint32_t k;
    for (k = 0; k <= HN; k++) { cum += hist[k]; if (cum >= need) break; }
    p99 = (uint64_t)(k + 1u) * HB;
    pr("  "); pr(label); pr(": n "); prd(n); pr(" min "); prd(mn); pr(" avg "); prd(sum / n);
    pr(" p99<= "); prd(p99); pr(" max "); prd(mx); pr("\r\n");
}

static volatile int g_isink;
static void inline_verify(void)
{
    ctrl_cfg_t tc = { V_SP, V_TQ, 0.1, 5.0, V_DT, V_S, 0 };
    ctrl_cfg_t cc = { V_SP, V_TQ, vec_cases[0].kp, vec_cases[0].ki, V_DT, V_S, vec_cases[0].variant };
    static ctrl_t trust, cand; static guard_t g;
    uint64_t n = 0, sum = 0, mx = 0, over = 0, nv = 0;
    uint32_t reps = (10000u + (uint32_t)VEC_N - 1u) / (uint32_t)VEC_N;
    stress_set_mask(0);
    for (uint32_t r = 0; r < reps; r++) {
        ctrl_init(&trust, &tc); ctrl_init(&cand, &cc);
        guard_init(&g, V_TMIN, V_TMAX, V_RATE, V_TQ, V_TEMP);
        for (int i = 0; i < VEC_N; i++) {
            sensor_t s; actuator_t at = {0}, ac = {0}, a = {0};
            uint64_t t0 = cyc();
            if (sensor_parse(&vec_frames[i * SENSOR_FRAME_LEN], &s) == 0) {
                ctrl_step(&trust, &s, &at); ctrl_step(&cand, &s, &ac);
                guard_select(&g, &s, &at, &ac, &a); if (!g.tripped) ctrl_track(&trust, &s, &a);
            }
            if ((n % 1000u) == 999u) { g_isink += crypto_ed25519_check(sig_sig, sig_pk, sig_msg, sizeof sig_msg); nv++; }
            uint64_t dt = cyc() - t0;
            sum += dt; n++; if (dt > mx) mx = dt; if (dt > 20000u) over++;
        }
    }
    pr("\r\nINLINE verify on control hart (one verify every 1000 steps)\r\n");
    pr("  n "); prd(n); pr(" verifies "); prd(nv); pr(" avg "); prd(sum / n);
    pr(" max "); prd(mx); pr(" steps>20000cyc "); prd(over); pr("\r\n");
}
static void experiment(void)
{
    static const struct { const char *name; uint32_t mask; } ph[] = {
        {"idle", 0}, {"ed25519 harts1,2", 3}, {"memcpy hart3", 4}, {"all load", 7}, {"idle again", 0} };
    uint64_t hid; __asm__ volatile("csrr %0, mhartid" : "=r"(hid));
    pr("\r\nINTERFERENCE run on hart "); prd(hid); pr(" (cycles per control step, bins of 32)\r\n");
    pr("  workers report mhartid: w0 "); prd(stress_hid(0)); pr(" w1 "); prd(stress_hid(1)); pr(" w2 "); prd(stress_hid(2)); pr("  (99 = not started)\r\n");
    stress_set_data(sig_sig, sig_pk, sig_msg, sizeof sig_msg);
    for (unsigned p = 0; p < sizeof ph / sizeof ph[0]; p++) {
        stress_set_mask(ph[p].mask);
        uint64_t t = cyc(); while (cyc() - t < 40000000ull) { }
        uint64_t w0 = stress_work(0), w1 = stress_work(1), w2 = stress_work(2);
        measure(ph[p].name, &vec_cases[0]);
        pr("    load iterations: h1 "); prd(stress_work(0) - w0); pr(" h2 "); prd(stress_work(1) - w1);
        pr(" h3 "); prd(stress_work(2) - w2); pr("\r\n");
    }
    stress_set_mask(0);
}
static void paced(const char *label, uint64_t P, uint32_t nsteps, uint32_t mask, uint32_t every)
{
    ctrl_cfg_t tc = { V_SP, V_TQ, 0.1, 5.0, V_DT, V_S, 0 };
    ctrl_cfg_t cc = { V_SP, V_TQ, vec_cases[0].kp, vec_cases[0].ki, V_DT, V_S, vec_cases[0].variant };
    static ctrl_t trust, cand; static guard_t g;
    stress_set_mask(mask);
    { uint64_t t = cyc(); while (cyc() - t < 40000000ull) { } }
    uint64_t next = cyc() + P, sum = 0, mx = 0, late = 0, nv = 0;
    for (uint32_t k = 0; k < nsteps; k++) {
        uint32_t i = k % (uint32_t)VEC_N;
        if (i == 0) { ctrl_init(&trust, &tc); ctrl_init(&cand, &cc); guard_init(&g, V_TMIN, V_TMAX, V_RATE, V_TQ, V_TEMP); }
        while (cyc() < next) { }
        sensor_t s; actuator_t at = {0}, ac = {0}, a = {0};
        if (sensor_parse(&vec_frames[i * SENSOR_FRAME_LEN], &s) == 0) {
            ctrl_step(&trust, &s, &at); ctrl_step(&cand, &s, &ac);
            guard_select(&g, &s, &at, &ac, &a); if (!g.tripped) ctrl_track(&trust, &s, &a);
        }
        if (every && (k % every) == every - 1u) { g_isink += crypto_ed25519_check(sig_sig, sig_pk, sig_msg, sizeof sig_msg); nv++; }
        uint64_t lat = cyc() - next;
        sum += lat; if (lat > mx) mx = lat; if (lat > P) late++;
        next += P;
    }
    stress_set_mask(0);
    pr("  "); pr(label); pr(": period "); prd(P); pr(" n "); prd(nsteps); pr(" inline verifies "); prd(nv);
    pr(" latency avg "); prd(sum / nsteps); pr(" max "); prd(mx); pr(" late steps "); prd(late); pr("\r\n");
}
static void paced_tests(void)
{
    pr("\r\nPACED loop on hart 4 (latency = cycles from slot start to step done; late = latency > period)\r\n");
    paced("no load            ", 6000000ull, 1000, 0, 0);
    paced("ed25519 harts1,2   ", 6000000ull, 1000, 3, 0);
    paced("inline verify /250 ", 6000000ull, 1000, 0, 250);
    paced("no load            ", 4000000ull, 1000, 0, 0);
    paced("ed25519 harts1,2   ", 4000000ull, 1000, 3, 0);
    paced("inline verify /250 ", 4000000ull, 1000, 0, 250);
    pr("\r\n");
}
static void clock_check(void)
{
    pr("\r\nCLOCK CHECK: start stopwatch at START, stop at END\r\n");
    uint64_t t0 = cyc();
    pr("START\r\n");
    uint64_t t = cyc(); while (cyc() - t < 30000000000ull) { }
    uint64_t d = cyc() - t0;
    pr("END cycles elapsed "); prd(d); pr("\r\n");
}

static int shadow_run(int inject_fault)
{
    ctrl_cfg_t cfg = { V_SP, V_TQ, 0.1, 5.0, V_DT, V_S, 0 };
    ctrl_t trusted, candidate;
    guard_t guard;
    shadow_t sh;
    const uint32_t compat = 0x534C0001u;

    ctrl_init(&trusted, &cfg);
    ctrl_init(&candidate, &cfg);
    guard_init(&guard, V_TMIN, V_TMAX, V_RATE, V_TQ, V_TEMP);
    shadow_init(&sh, 10, 20, 1, compat);

    if (shadow_offer(&sh, 0, 2, compat) != 0)
        return sh.state;

    for (uint32_t i = 0; i < VEC_N; i++) {
        sensor_t sensor;
        actuator_t at = {0}, ac = {0}, out = {0};

        if (sensor_parse(&vec_frames[i * SENSOR_FRAME_LEN], &sensor) != 0)
            continue;

        ctrl_step(&trusted, &sensor, &at);
        ctrl_step(&candidate, &sensor, &ac);

        if (inject_fault && sh.state == ST_ACTIVE && sh.count >= 5)
            ac.torque_uNm[0] = (int32_t)V_TQ + 1;

        shadow_step(&sh, &guard, &sensor, &at, &ac, &out, i);

        if (sh.state == ST_COMMITTED || sh.state == ST_ROLLED_BACK ||
            sh.state == ST_REJECTED)
            break;
    }
    return sh.state;
}

static void shadow_tests(void)
{
    int committed = shadow_run(0);
    pr("shadow candidate commit: ");
    pr(committed == ST_COMMITTED ? "PASS" : "FAIL");
    pr(" state "); prd((uint64_t)committed); pr("\r\n");

    int rollback = shadow_run(1);
    pr("shadow fault rollback: ");
    pr(rollback == ST_ROLLED_BACK ? "PASS" : "FAIL");
    pr(" state "); prd((uint64_t)rollback); pr("\r\n");
}

void u54_4(void)
{
    clear_soft_interrupt();
    set_csr(mie, MIP_MSIP);
    (void) mss_config_clk_rst(MSS_PERIPH_MMUART0, (uint8_t) 1, PERIPHERAL_ON);
    MSS_UART_init(&g_mss_uart0_lo, MSS_UART_115200_BAUD, MSS_UART_DATA_8_BITS | MSS_UART_NO_PARITY | MSS_UART_ONE_STOP_BIT);
    { uint64_t h0; __asm__ volatile("csrr %0, mhartid" : "=r"(h0)); pr("\r\nSAFELINE replay on hart "); prd(h0); pr("\r\n"); }
    for (int i = 0; i < VEC_CASES; i++) run_case(&vec_cases[i]);
    shadow_tests();
    { uint64_t t = cyc(); int ok = crypto_ed25519_check(sig_sig, sig_pk, sig_msg, sizeof sig_msg); t = cyc() - t;
      static uint8_t bad[sizeof sig_msg]; memcpy(bad, sig_msg, sizeof bad); bad[0] ^= 1;
      int no = crypto_ed25519_check(sig_sig, sig_pk, bad, sizeof bad);
      pr("ed25519 1KB: "); pr((ok == 0 && no != 0) ? "PASS" : "FAIL"); pr(" cycles "); prd(t); pr("\r\n"); }
    experiment();
    inline_verify();
    paced_tests();
    clock_check();
    pr("DONE\r\n");
    while (1u) { }
}



