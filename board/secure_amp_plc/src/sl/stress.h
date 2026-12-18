#ifndef STRESS_H
#define STRESS_H
#include <stdint.h>
#include <stddef.h>
#define STRESS_DDR_BASE  0x80800000UL
#define STRESS_DDR_BYTES (2u * 1024u * 1024u)
void stress_set_data(const uint8_t *sig, const uint8_t *pk, const uint8_t *msg, size_t n);
void stress_set_mask(uint32_t m);
uint64_t stress_work(int k);
void stress_worker(int k);
#endif
