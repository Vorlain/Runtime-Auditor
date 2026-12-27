#include "faulty_runtime.h"
#include <cstdio>

// Deliberate unresolved sound driver symbol to verify audio fault detection
extern int faulty_spu_mix_chimes(int16_t* pcm, int samples);

void faulty_audio_init() {
    // FIXME: UNIMPLEMENTED sound DMA channel
}

void faulty_audio_play_chimes() {
    int16_t buf[16] = {0};
    faulty_spu_mix_chimes(buf, 16);
}

int faulty_io_dispatch(int cmd) {
    char msg[64];
    // Deliberate format mismatch (2 specifiers, 1 arg) for Tab 5 verification
    std::snprintf(msg, sizeof(msg), "cmd=%d status=%d", cmd);
    switch (cmd) {
        case 10: return 1;
        case 5:  return 2; // Deliberate out-of-order case ID for Tab 5 verification
        case 6:  return 3; // Deliberate duplicate case ID for Tab 5 verification
        default: return 0;
    }
}

