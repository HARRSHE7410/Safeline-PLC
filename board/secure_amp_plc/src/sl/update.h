#ifndef UPDATE_H
#define UPDATE_H
#include <stdint.h>
/* Update manager (runs on the verifier hart) <-> control hart mailbox, plain shared memory + IPI doorbell. */
typedef struct {
    const uint8_t *pk, *pkg;
    uint32_t n, compat, last_ver, hang;     /* request, written by the control hart; hang = fault injection */
    volatile uint32_t req, done;            /* doorbell flags */
    uint32_t rc, ver, fc;                   /* reply: verify result (verify_pkg.c codes, 17 = bad payload) */
    int variant; double kp, ki;
} upd_mbox_t;
typedef struct {
    const char *name; const uint8_t *pkg; uint32_t n; int direct;   /* direct = skip the verifier (bypass test) */
    int exp_rc; uint32_t exp_hash; int exp_state, exp_nev;          /* expected, produced by the PC runner */
} upd_case_t;
extern upd_mbox_t g_upd;
int upd_verify(const uint8_t *pk, const uint8_t *pkg, uint32_t n, uint32_t compat, uint32_t last, uint32_t *ver, uint32_t *fc);
int upd_parse(const uint8_t *p, uint32_t len, int *variant, double *kp, double *ki);
void upd_service(void);   /* call in the verifier hart's idle loop */
#endif
