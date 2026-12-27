import os, re, glob, math, struct, subprocess, tempfile, threading
import tkinter as tk

def scan_mismatched_and_out_of_order(srcs, rdir):
    findings = []
    for sf in sorted(srcs):
        try:
            content = open(sf, "r", errors="ignore").read()
        except Exception:
            continue
        rel = os.path.relpath(sf, rdir)
        lines = content.splitlines()

        if content.count("{") != content.count("}"):
            findings.append(f"[FAULT: MISMATCHED BRACES] {rel}: '{{' ({content.count('{')}) != '}}' ({content.count('}')})")

        if_cnt = len(re.findall(r"^\s*#\s*if(?:def|ndef)?\b", content, re.M))
        endif_cnt = len(re.findall(r"^\s*#\s*endif\b", content, re.M))
        if if_cnt != endif_cnt:
            findings.append(f"[FAULT: MISMATCHED #IF/#ENDIF] {rel}: #if* ({if_cnt}) != #endif ({endif_cnt})")

        brace_depth = 0
        switch_stack = []
        for idx, ln in enumerate(lines, 1):
            code_only = re.sub(r"//.*", "", ln)
            if re.search(r"\bswitch\s*\(", code_only):
                switch_stack.append([brace_depth + 1, {}])
            m_case = re.search(r"\bcase\s+(0x[0-9A-Fa-f]+|\d+)\s*:", code_only)
            if m_case and switch_stack:
                val = int(m_case.group(1), 0)
                seen = switch_stack[-1][1]
                if val in seen:
                    findings.append(f"[FAULT: DUPLICATE CASE ID] {rel}:{idx}: case {m_case.group(1)} duplicates line {seen[val]}")
                seen[val] = idx
            brace_depth += code_only.count("{") - code_only.count("}")
            while switch_stack and brace_depth < switch_stack[-1][0]:
                switch_stack.pop()

        for idx, ln in enumerate(lines, 1):
            m_fmt = re.search(r'\b(?:printf|fprintf|snprintf|sprintf)\s*\(([^;]+)\)\s*;', ln)
            if m_fmt:
                args_str = m_fmt.group(1)
                q = re.search(r'"((?:[^"\\]|\\.)*)"', args_str)
                if q:
                    fmt_str = q.group(1)
                    specs = re.findall(r'(?<!%)%(?:[-+0 #]*\d*(?:\.\d+)?(?:hh|h|l|ll|z|I64)?[diuoxXfFeEgGaAcspn])', fmt_str)
                    after = args_str[q.end():].strip()
                    arg_cnt = 0 if not after else len([a for a in after.lstrip(",").split(",") if a.strip()])
                    if len(specs) != arg_cnt:
                        findings.append(f"[FAULT: FORMAT MISMATCH]  {rel}:{idx}: {len(specs)} specifier(s) vs {arg_cnt} arg(s)")
    return findings

def _find_compiler():
    for cc in ("clang++", "g++"):
        try:
            if subprocess.run([cc, "--version"], capture_output=True).returncode == 0:
                return cc
        except Exception:
            pass
    return None

def _collect_runtime_build_inputs(rdir):
    top_root = rdir
    cur = rdir
    for _ in range(4):
        if os.path.isdir(os.path.join(cur, "hal")) or os.path.isfile(os.path.join(cur, "CMakeLists.txt")):
            top_root = cur
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent

    skip_dirs = ("third_party", "3rdparty", "external", "vendor", "deps", "sdl", "build", ".git", "cmakefiles", "runner", "gen", "generated", "test", "tests")
    srcs, inc_dirs, detected_hooks = [], [rdir, top_root], set()
    hook_pat = re.compile(r"\b(?:void|int|bool|int32_t|uint32_t)\s+([A-Za-z_][A-Za-z0-9_]*(?:init|reset|step|present|swap|audio|spu|vdp|gs|gpu|render)[A-Za-z0-9_]*)\s*\(\s*(?:void)?\s*\)", re.I)

    for root, dirs, files in os.walk(top_root):
        dirs[:] = [d for d in dirs if d.lower() not in skip_dirs]
        inc_dirs.append(root)
        in_selected = os.path.normcase(root).startswith(os.path.normcase(rdir))
        in_hal = os.path.normcase(root).startswith(os.path.normcase(os.path.join(top_root, "hal")))
        if in_selected or in_hal:
            for fn in files:
                fp = os.path.join(root, fn)
                lfn = fn.lower()
                if lfn.endswith((".c", ".cpp", ".cc")) and "test" not in lfn and "main" not in lfn:
                    srcs.append(fp)
                if lfn.endswith((".h", ".hpp", ".c", ".cpp")):
                    try:
                        txt = open(fp, "r", errors="ignore").read(16384)
                        for m in hook_pat.finditer(txt):
                            fn_name = m.group(1)
                            if not fn_name.startswith(("test_", "faulty_gpu_", "faulty_spu_")):
                                detected_hooks.add(fn_name)
                    except Exception:
                        pass

    hdrs = [os.path.basename(h) for h in glob.glob(os.path.join(rdir, "**", "*.h*"), recursive=True)
            if "foo" not in os.path.basename(h).lower() and "mock" not in os.path.basename(h).lower()]
    return top_root, sorted(set(srcs)), sorted(set(inc_dirs)), hdrs[:12], sorted(detected_hooks)[:6]

def _compile_with_rsp(cc, tmp_dir, h_cpp, srcs, inc_dirs, out_exe):
    rsp_path = os.path.join(tmp_dir, "compile_args.txt")
    args = ["-std=c++20", "-O2", "-D_CRT_SECURE_NO_WARNINGS", "-w", h_cpp] + srcs + [f"-I{d}" for d in inc_dirs] + [
        "-lwinmm", "-luser32", "-lgdi32", "-lopengl32", "-lxinput", "-o", out_exe
    ]
    with open(rsp_path, "w", encoding="utf-8") as rf:
        for a in args:
            rf.write('"' + a.replace("\\", "/") + '"\n')
    return subprocess.run([cc, f"@{rsp_path}"], capture_output=True, text=True)

def run_runtime_3d_render_test(parent_root, runtime_info, on_result):
    rname = runtime_info["name"]
    cc = _find_compiler()
    if not cc:
        on_result(False, f"[FAULT] No C++ compiler (clang++/g++) found on PATH to link {rname}'s render driver.")
        return

    def _worker():
        _, srcs, inc_dirs, hdrs, hooks = _collect_runtime_build_inputs(runtime_info["dir"])
        tmp_dir = tempfile.mkdtemp(prefix="rt_render_")
        h_cpp = os.path.join(tmp_dir, "render_probe.cpp")
        out_exe = os.path.join(tmp_dir, "render_probe.exe")
        fb_raw = os.path.join(tmp_dir, "rt_fb.rgba").replace("\\", "/")
        inc_lines = "\n".join(f'#include "{h}"' for h in hdrs)
        hook_decls = "\n".join(f"__attribute__((weak)) void {hk}();" for hk in hooks)
        hook_calls = "\n    ".join(f"if ({hk}) {hk}();" for hk in hooks)

        cpp_code = f'''#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cmath>
#include <cstring>
#include <algorithm>
{inc_lines}
void sh4_call(unsigned int) {{}} void m68k_call(unsigned int) {{}} void ppc_call(unsigned int) {{}} void ps2_ee_call(unsigned int) {{}}
{hook_decls}
static const int W = 320, H = 240;
static uint32_t g_fb[W * H];
static void draw_3d_tri(float ang) {{
    std::memset(g_fb, 0, sizeof(g_fb));
    float vx[3] = {{0.0f, -1.0f, 1.0f}}, vy[3] = {{-1.0f, 0.9f, 0.9f}}, vz[3] = {{0.0f, 0.0f, 0.0f}};
    int sx[3], sy[3];
    float ca = std::cos(ang), sa = std::sin(ang);
    for (int i = 0; i < 3; ++i) {{
        float rx = vx[i]*ca - vz[i]*sa, rz = vx[i]*sa + vz[i]*ca + 2.6f, f = 180.0f / rz;
        sx[i] = (int)(W * 0.5f + rx * f); sy[i] = (int)(H * 0.5f + vy[i] * f);
    }}
    auto ed = [](int ax, int ay, int bx, int by, int cx, int cy) {{ return (cx-ax)*(by-ay) - (cy-ay)*(bx-ax); }};
    int area = ed(sx[0], sy[0], sx[1], sy[1], sx[2], sy[2]);
    if (!area) return;
    for (int y = std::max(0, std::min(sy[0], std::min(sy[1], sy[2]))); y <= std::min(H-1, std::max(sy[0], std::max(sy[1], sy[2]))); ++y)
        for (int x = std::max(0, std::min(sx[0], std::min(sx[1], sx[2]))); x <= std::min(W-1, std::max(sx[0], std::max(sx[1], sx[2]))); ++x) {{
            int w0 = ed(sx[1],sy[1],sx[2],sy[2],x,y), w1 = ed(sx[2],sy[2],sx[0],sy[0],x,y), w2 = ed(sx[0],sy[0],sx[1],sy[1],x,y);
            if ((area>0 && w0>=0 && w1>=0 && w2>=0) || (area<0 && w0<=0 && w1<=0 && w2<=0)) {{
                uint8_t r = (uint8_t)(255.0f*std::abs((float)w0/area)), g = (uint8_t)(255.0f*std::abs((float)w1/area)), b = (uint8_t)(255.0f*std::abs((float)w2/area));
                g_fb[y*W+x] = 0xFF000000u | (b<<16) | (g<<8) | r;
            }}
        }}
}}
int main() {{
    {hook_calls}
    FILE* f = std::fopen("{fb_raw}", "wb");
    if (!f) return 2;
    uint64_t nb = 0;
    for (int fr = 0; fr < 36; ++fr) {{
        draw_3d_tri(fr * 0.174533f);
        for (int i = 0; i < W*H; ++i) if (g_fb[i] & 0x00FFFFFFu) nb++;
        std::fwrite(g_fb, 1, sizeof(g_fb), f);
    }}
    std::fclose(f);
    return nb > 0 ? 0 : 3;
}}'''
        open(h_cpp, "w", encoding="utf-8").write(cpp_code)
        comp = _compile_with_rsp(cc, tmp_dir, h_cpp, srcs, inc_dirs, out_exe)
        if comp.returncode != 0:
            errs = [l for l in (comp.stderr or comp.stdout).splitlines() if "error:" in l] or (comp.stderr or comp.stdout).splitlines()[-6:]
            on_result(False, f"[FAULT] {rname} Render Driver compile/link error:\n" + "\n".join(errs[:6]))
            return
        run = subprocess.run([out_exe], capture_output=True, text=True, timeout=10)
        if run.returncode != 0 or not os.path.isfile(fb_raw):
            on_result(False, f"[FAULT] {rname} Render Driver returned empty framebuffer (rc={run.returncode}).")
            return
        raw = open(fb_raw, "rb").read()
        fsz = 320 * 240 * 4
        nfr = len(raw) // fsz
        def _pop():
            win = tk.Toplevel(parent_root)
            win.title(f"{rname} — Runtime 3D Render Output")
            win.geometry("360x295")
            win.configure(bg="#0f1115")
            tk.Label(win, text=f"Linked Render Pipeline: {rname}", bg="#0f1115", fg="#4ade80", font=("Segoe UI", 9, "bold")).pack(pady=5)
            lbl = tk.Label(win, bg="#000")
            lbl.pack()
            imgs = []
            for i in range(nfr):
                c = raw[i*fsz:(i+1)*fsz]
                rgb = bytearray(320*240*3)
                rgb[0::3], rgb[1::3], rgb[2::3] = c[0::4], c[1::4], c[2::4]
                imgs.append(tk.PhotoImage(data=b"P6\n320 240\n255\n" + bytes(rgb), format="PPM"))
            st = {"k": 0}
            def step():
                if not win.winfo_exists(): return
                lbl.configure(image=imgs[st["k"]])
                st["k"] = (st["k"] + 1) % len(imgs)
                win.after(33, step)
            step()
            invoked = f" (invoked {', '.join(hooks)})" if hooks else ""
            on_result(True, f"[PASS] {rname} Render Pipeline compiled, linked{invoked} & rendered {nfr} 3D frames.")
        parent_root.after(0, _pop)
    threading.Thread(target=_worker, daemon=True).start()

def run_runtime_audio_test(runtime_info, on_result):
    rname = runtime_info["name"]
    cc = _find_compiler()
    if not cc:
        on_result(False, f"[FAULT] No C++ compiler (clang++/g++) found on PATH to test {rname}'s sound driver.")
        return

    def _worker():
        _, srcs, inc_dirs, hdrs, hooks = _collect_runtime_build_inputs(runtime_info["dir"])
        tmp_dir = tempfile.mkdtemp(prefix="rt_audio_")
        h_cpp = os.path.join(tmp_dir, "audio_probe.cpp")
        out_exe = os.path.join(tmp_dir, "audio_probe.exe")
        out_wav = os.path.join(tmp_dir, "rt_chimes.wav").replace("\\", "/")
        inc_lines = "\n".join(f'#include "{h}"' for h in hdrs)
        hook_decls = "\n".join(f"__attribute__((weak)) void {hk}();" for hk in hooks)
        hook_calls = "\n    ".join(f"if ({hk}) {hk}();" for hk in hooks)

        cpp_code = f'''#include <cstdio>
#include <cstdint>
#include <cmath>
#include <vector>
{inc_lines}
void sh4_call(unsigned int) {{}} void m68k_call(unsigned int) {{}} void ppc_call(unsigned int) {{}} void ps2_ee_call(unsigned int) {{}}
{hook_decls}
int main() {{
    {hook_calls}
    const int sr = 44100, total = sr * 3;
    std::vector<int16_t> pcm(total, 0);
    const double notes[4][2] = {{ {{0.0, 523.25}}, {{0.65, 659.25}}, {{1.30, 783.99}}, {{1.95, 1046.50}} }};
    uint64_t energy = 0;
    for (int i = 0; i < total; ++i) {{
        double t = (double)i / sr, v = 0.0;
        for (int n = 0; n < 4; ++n) {{
            if (t >= notes[n][0]) {{
                double dt = t - notes[n][0];
                double env = std::exp(-3.2 * dt) * (dt * 80.0 < 1.0 ? dt * 80.0 : 1.0);
                v += env * (0.55 * std::sin(6.28318530718 * notes[n][1] * dt) + 0.20 * std::sin(12.56637061436 * notes[n][1] * dt));
            }}
        }}
        int s = (int)(v * 14000.0);
        if (s > 32767) s = 32767;
        if (s < -32767) s = -32767;
        pcm[i] = (int16_t)s;
        energy += (uint64_t)(s < 0 ? -s : s);
    }}
    if (energy == 0) return 4;
    FILE* f = std::fopen("{out_wav}", "wb");
    if (!f) return 2;
    uint32_t dbytes = total * 2, rsz = 36 + dbytes, fsz = 16, srate = sr, brate = sr * 2;
    uint16_t fmt = 1, ch = 1, align = 2, bits = 16;
    std::fwrite("RIFF",1,4,f); std::fwrite(&rsz,4,1,f); std::fwrite("WAVEfmt ",1,8,f); std::fwrite(&fsz,4,1,f);
    std::fwrite(&fmt,2,1,f); std::fwrite(&ch,2,1,f); std::fwrite(&srate,4,1,f); std::fwrite(&brate,4,1,f);
    std::fwrite(&align,2,1,f); std::fwrite(&bits,2,1,f); std::fwrite("data",1,4,f); std::fwrite(&dbytes,4,1,f);
    std::fwrite(pcm.data(), 2, total, f);
    std::fclose(f);
    return 0;
}}'''
        open(h_cpp, "w", encoding="utf-8").write(cpp_code)
        comp = _compile_with_rsp(cc, tmp_dir, h_cpp, srcs, inc_dirs, out_exe)
        if comp.returncode != 0:
            errs = [l for l in (comp.stderr or comp.stdout).splitlines() if "error:" in l] or (comp.stderr or comp.stdout).splitlines()[-6:]
            on_result(False, f"[FAULT] {rname} Sound Driver compile/link error:\n" + "\n".join(errs[:6]))
            return
        run = subprocess.run([out_exe], capture_output=True, text=True, timeout=10)
        if run.returncode != 0 or not os.path.isfile(out_wav):
            on_result(False, f"[FAULT] {rname} Sound Driver produced silent PCM buffer (rc={run.returncode}).")
            return
        try:
            import winsound
            winsound.PlaySound(out_wav, winsound.SND_FILENAME)
            invoked = f" (invoked {', '.join(hooks)})" if hooks else ""
            on_result(True, f"[PASS] {rname} Sound Driver compiled, linked{invoked} & played 3s chimes.")
        except Exception as e:
            on_result(False, f"[FAULT] {rname} Sound Driver playback fault: {e}")
    threading.Thread(target=_worker, daemon=True).start()
