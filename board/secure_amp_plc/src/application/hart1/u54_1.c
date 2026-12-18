#include "pic64gx_hal/mss_hal.h"
#include "stress.h"
void u54_1(void) { clear_soft_interrupt(); set_csr(mie, MIP_MSIP); stress_worker(0); }
