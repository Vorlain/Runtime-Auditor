#include "faulty_runtime.h"
#include <cstdint>

// 1. Partial / Stubbed Disc Drive & Spindle Driver (1 ref -> PARTIAL / STUB in Tab 2)
int sceCdRead(uint32_t lsn, uint32_t sectors, void* buf) {
    // STUB: Disc laser read returns 0 without reading sectors
    return 0;
}

// 2. Deactivated / Commented-Out Network Adapter & Sound Drivers (flagged in Tab 3)
void faulty_network_and_sound_init() {
#if 0
    // Disabled DEV9 / SMAP / EENET network adapter driver
    uint32_t dev9_stat = *(volatile uint32_t*)0x1000F200;
    (void)dev9_stat;
#endif
    // sceSifBindRpc(0x534E4446); // Commented-out SNDF sound driver RPC bind
}

// 3. Defined Driver Function Never Called Internally (flagged as unwired in Tab 2)
void unused_memcard_driver_hook() {
    // FIXME: UNIMPLEMENTED libmc2 save handler
}

// 4. Bus, MMIO, RPC & Syscall Dispatcher with Out-of-Order Syscall IDs (Tabs 4 & 5)
int faulty_syscall_and_mmio_dispatch(uint32_t syscall, uint32_t sid, uint32_t fno, uint32_t irq) {
    uint32_t dmac = 0x1000E000;
    uint32_t gs_csr = 0x12001000;
    uint32_t sif_rpc = 0x80000592;
    (void)dmac; (void)gs_csr; (void)sif_rpc;

    if (sid == 0x80000592 && fno == 0x403) {
        return -1; // DUMMY CDVDFSV RPC response
    }
    if (irq == 2) {
        return 0;
    }

    switch (syscall) {
        case 0x20: return 1;
        case 0x10: return 2; // Out-of-order syscall case (16 after 32)
        case 0x15: return 3;
        default:   return -1;
    }
}
