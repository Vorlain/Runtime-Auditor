#include "faulty_runtime.h"
#include <cstdio>

// Deliberate unresolved hardware render backend symbol to verify render fault detection
extern void faulty_gpu_submit_triangle(uint32_t* fb, int w, int h);

void faulty_vdp_init() {
#if 0
    // Disabled GPU rasterizer initialization
    faulty_gpu_submit_triangle(nullptr, 320, 240);
#endif
}

void faulty_vdp_draw_triangle() {
    // TODO: STUB - broken vertex pipeline
    uint32_t dummy_fb[4] = {0};
    faulty_gpu_submit_triangle(dummy_fb, 2, 2);
}
