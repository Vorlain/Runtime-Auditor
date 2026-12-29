import os, re, glob, threading, datetime
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from profiles import CONSOLE_PROFILES
from hw_tests import scan_mismatched_and_out_of_order, run_runtime_3d_render_test, run_runtime_audio_test

class RuntimeAuditorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Runtime Auditor — Console Runtime Implementation Scanner")
        self.root.geometry("1150x780")
        self.root.configure(bg="#16181d")
        self.root_dir = r"D:\Recompile Projects" if os.path.isdir(r"D:\Recompile Projects") else os.getcwd()
        self.items = {}
        self.hw_faults = []
        self.report_text = ""
        self._build_ui()
        self.scan_runtimes()

    def _build_ui(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#16181d")
        style.configure("TLabel", background="#16181d", foreground="#e6e6e6", font=("Segoe UI", 10))
        style.configure("TButton", font=("Segoe UI", 9, "bold"), padding=6)
        style.configure("Treeview", background="#0f1115", foreground="#e6e6e6", fieldbackground="#0f1115", rowheight=24, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", background="#242730", foreground="#ffffff", font=("Segoe UI", 9, "bold"))
        style.map("Treeview", background=[("selected", "#2563eb")])
        style.configure("TNotebook", background="#16181d", borderwidth=0)
        style.configure("TNotebook.Tab", background="#242730", foreground="#cccccc", padding=[12, 6])
        style.map("TNotebook.Tab", background=[("selected", "#2563eb")], foreground=[("selected", "#ffffff")])

        top = ttk.Frame(self.root, padding=(10, 10, 10, 4))
        top.pack(fill="x")
        ttk.Button(top, text="Scan Folder", command=self.choose_and_scan).pack(side="left", padx=(0, 6))
        ttk.Label(top, text="Console Family:").pack(side="left", padx=(10, 4))
        self.plat_var = tk.StringVar(value="Auto-Detect")
        self.plat_combo = ttk.Combobox(top, textvariable=self.plat_var, width=36, state="readonly",
                                       values=["Auto-Detect"] + list(CONSOLE_PROFILES.keys()))
        self.plat_combo.pack(side="left", padx=4)
        self.run_btn = ttk.Button(top, text="Audit Selected Runtime", command=self.start_audit)
        self.run_btn.pack(side="right", padx=(6, 0))

        list_frame = ttk.Frame(self.root, padding=(10, 4))
        list_frame.pack(fill="x")
        cols = ("name", "console", "files", "path")
        self.tree = ttk.Treeview(list_frame, columns=cols, show="headings", height=7)
        self.tree.heading("name", text="Runtime Name")
        self.tree.heading("console", text="Detected Console Family")
        self.tree.heading("files", text="Source Files")
        self.tree.heading("path", text="Runtime Directory")
        self.tree.column("name", width=210)
        self.tree.column("console", width=260)
        self.tree.column("files", width=110)
        self.tree.column("path", width=510)
        ys = ttk.Scrollbar(list_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=ys.set)
        ys.pack(side="right", fill="y")
        self.tree.pack(fill="x", expand=True)
        self.tree.bind("<Double-1>", lambda _e: self.start_audit())

        bar2 = ttk.Frame(self.root, padding=(10, 2, 10, 6))
        bar2.pack(fill="x")
        ttk.Button(bar2, text="Test 3D Render", command=self.trigger_render_test).pack(side="left", padx=(0, 6))
        ttk.Button(bar2, text="Test 3s Audio Chimes", command=self.trigger_audio_test).pack(side="left", padx=4)
        ttk.Button(bar2, text="Export Runtime Audit Report", command=self.save_report).pack(side="left", padx=4)
        self.status_var = tk.StringVar(value="Scanning for runtimes...")
        ttk.Label(bar2, textvariable=self.status_var, foreground="#60a5fa").pack(side="right", padx=6)

        self.nb = ttk.Notebook(self.root)
        self.nb.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.tabs = {}
        for name in ["1. Runtime Modules & Files", "2. Driver & Hardware Coverage", "3. Deactivated & Stubbed Code", "4. Bus, MMIO, RPC & Syscalls", "5. Mismatched & Out-of-Order"]:
            f = ttk.Frame(self.nb)
            self.nb.add(f, text=name)
            txt = tk.Text(f, bg="#0f1115", fg="#d8dee9", insertbackground="white", font=("Consolas", 10), wrap="none", bd=0, padx=10, pady=10)
            tsy = ttk.Scrollbar(f, orient="vertical", command=txt.yview)
            tsx = ttk.Scrollbar(f, orient="horizontal", command=txt.xview)
            txt.configure(yscrollcommand=tsy.set, xscrollcommand=tsx.set)
            tsy.pack(side="right", fill="y")
            tsx.pack(side="bottom", fill="x")
            txt.pack(fill="both", expand=True)
            self.tabs[name] = txt

    def _detect_console(self, hint_text):
        best_name = list(CONSOLE_PROFILES.keys())[0]
        best_score = -1
        for cname, prof in CONSOLE_PROFILES.items():
            hits = len(re.findall(prof["detect"], hint_text, re.I))
            if hits > best_score:
                best_score = hits
                best_name = cname
        return best_name

    def choose_and_scan(self):
        d = filedialog.askdirectory(initialdir=self.root_dir, title="Select Directory to Scan for Runtimes")
        if d:
            self.root_dir = d
            self.scan_runtimes()

    def scan_runtimes(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        self.items.clear()
        base_dir = self.root_dir
        if not os.path.isdir(base_dir):
            self.status_var.set(f"Directory not found: {base_dir}")
            return

        skip_segments = (
            "runtime-auditor", "third_party", "3rdparty", "external", "vendor", "deps", "sdl",
            "cmakefiles", ".git", "build", "port", "tools", "toolkits", "playable", "autorecomp",
            "clean", "windows", "mod", "mods", "patch", "launcher", "_recomp", "recomp_"
        )
        runtime_keywords = ("runtime", "hle", "hal", "kernel", "ultra64", "libdragon", "consoles")

        def _collect_cpp(folder):
            out = []
            for root, dirs, files in os.walk(folder):
                dirs[:] = [d for d in dirs if not any(ex in d.lower() for ex in skip_segments)]
                for fn in files:
                    if fn.lower().endswith((".c", ".cpp", ".cc", ".cxx", ".h", ".hpp")):
                        out.append(os.path.join(root, fn))
            return sorted(out)

        entries = []
        seen_paths = set()

        for root, dirs, files in os.walk(base_dir):
            # Prune non-runtime / third_party / build folders
            kept_dirs = []
            for d in sorted(dirs):
                ld = d.lower()
                is_rt = any(rk in ld for rk in runtime_keywords)
                if not is_rt and any(ex in ld for ex in skip_segments):
                    continue
                kept_dirs.append(d)
            dirs[:] = kept_dirs

            rel_root = os.path.relpath(root, base_dir)
            if rel_root == ".":
                continue
            lrel = rel_root.lower()
            bname = os.path.basename(root).lower()

            # Match any folder whose name or parent indicates a runtime/console implementation
            if any(rk in bname for rk in runtime_keywords) or os.path.basename(os.path.dirname(root)).lower() == "consoles":
                norm_p = os.path.normcase(os.path.abspath(root))
                if norm_p in seen_paths:
                    continue
                seen_paths.add(norm_p)
                srcs = _collect_cpp(root)
                if not srcs:
                    continue
                disp_name = rel_root.replace("\\", "/")
                forced = "Multi-Console Master Runtime (All Families)" if bname == "masterruntimes" else None
                entries.append((disp_name, root, srcs, forced))

                # Also expose individual single-file console runtimes inside consoles/
                if bname == "consoles":
                    for fn in sorted(files):
                        if fn.lower().endswith((".c", ".cpp", ".cc", ".cxx")):
                            stem = os.path.splitext(fn)[0]
                            fp = os.path.join(root, fn)
                            hdr = os.path.join(root, stem + ".h")
                            pair = [fp] + ([hdr] if os.path.isfile(hdr) else [])
                            entries.append((f"{disp_name}/{stem}", root, pair, None))

        for disp_name, rdir, srcs, forced_label in entries:
            if forced_label:
                plat = list(CONSOLE_PROFILES.keys())[0]
                col_label = forced_label
            else:
                sample = (disp_name + "\n") * 4 + "\n".join(os.path.basename(f) for f in srcs[:30])
                for sf in srcs[:8]:
                    try:
                        sample += "\n" + open(sf, "r", errors="ignore").read(4096)
                    except Exception:
                        pass
                plat = self._detect_console(sample)
                col_label = plat.split(" (")[0]
            iid = self.tree.insert("", "end", values=(disp_name, col_label, f"{len(srcs)} C/C++ files", rdir))
            self.items[iid] = {"dir": rdir, "srcs": srcs, "plat": plat, "name": disp_name}

        kids = self.tree.get_children()
        if kids:
            self.tree.selection_set(kids[0])
            self.tree.focus(kids[0])
            self.status_var.set(f"Found {len(kids)} runtime(s) across all folders & subfolders in {base_dir}.")
        else:
            self.status_var.set(f"No native C/C++ runtime folders found in {base_dir}.")
    def _record_hw_test(self, ok, msg):
        def _ui():
            if ok:
                self.status_var.set(msg)
            else:
                self.hw_faults.append(msg)
                self.status_var.set(msg)
                tab3 = self.tabs["3. Deactivated & Stubbed Code"]
                tab3.insert("1.0", f"{msg}\n")
                messagebox.showerror("Hardware Driver Fault", msg)
        self.root.after(0, _ui)

    def trigger_render_test(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("No Runtime Selected", "Select a runtime row first.")
            return
        info = self.items[sel[0]]
        self.status_var.set(f"Compiling & testing {info['name']} 3D render pipeline...")
        run_runtime_3d_render_test(self.root, info, self._record_hw_test)

    def trigger_audio_test(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("No Runtime Selected", "Select a runtime row first.")
            return
        info = self.items[sel[0]]
        self.status_var.set(f"Compiling & testing {info['name']} sound driver (3s chimes)...")
        run_runtime_audio_test(info, self._record_hw_test)

    def start_audit(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("No Runtime Selected", "Select a runtime from the list first.")
            return
        info = self.items[sel[0]]
        plat = info["plat"] if self.plat_var.get() == "Auto-Detect" else self.plat_var.get()
        self.run_btn.config(state="disabled")
        self.status_var.set(f"Auditing runtime {info['name']} ({plat})...")
        threading.Thread(target=self._audit_worker, args=(info, plat), daemon=True).start()

    def _audit_worker(self, info, plat):
        rdir, srcs = info["dir"], info["srcs"]
        prof = CONSOLE_PROFILES.get(plat, list(CONSOLE_PROFILES.values())[0])
        s1, s2, s3, s4, s5 = [], [], [], [], []

        s1.append("=========================================================================")
        s1.append(f"  RUNTIME IMPLEMENTATION AUDIT  |  {datetime.datetime.now():%Y-%m-%d %H:%M:%S}")
        s1.append("=========================================================================")
        s1.append(f"Runtime Name     : {info['name']}")
        s1.append(f"Console Family   : {plat}")
        s1.append(f"Runtime Path     : {rdir}")
        s1.append(f"Source Files     : {len(srcs)}\n")

        full_code = []
        total_lines = 0
        defined_funcs = set()
        called_funcs = set()
        deactivated = []
        mmio_addrs = set()
        syscalls_rpcs = set()

        s1.append("[Runtime Source Files & Line Counts]")
        for sf in sorted(srcs):
            try:
                content = open(sf, "r", errors="ignore").read()
            except Exception:
                continue
            lines = content.splitlines()
            total_lines += len(lines)
            rel = os.path.relpath(sf, rdir)
            s1.append(f"  {rel:<42} ({len(lines):>5} lines)")
            full_code.append(content)

            # Extract function definitions & calls
            for m in re.finditer(r"\b([A-Za-z_][A-Za-z0-9_]{3,})\s*\([^;{}]*\)\s*\{", content):
                fn = m.group(1)
                if fn not in ("if", "for", "while", "switch", "catch"):
                    defined_funcs.add(fn)
            for m in re.finditer(r"\b([A-Za-z_][A-Za-z0-9_]{3,})\s*\(", content):
                called_funcs.add(m.group(1))

            # Scan for deactivated / stubbed / commented-out code blocks
            for idx, ln in enumerate(lines, 1):
                stripped = ln.strip()
                if re.match(r"^#\s*if\s+0\b", stripped):
                    deactivated.append(f"  [DISABLED BLOCK #if 0] {rel}:{idx}: {stripped}")
                elif re.search(r"\b(TODO|FIXME|STUB|UNIMPLEMENTED|DUMMY|NOT\s+IMPLEMENTED|DISABLED)\b", stripped, re.I):
                    deactivated.append(f"  [STUB / TODO MARKER]  {rel}:{idx}: {stripped[:100]}")
                elif re.match(r"^//\s*(?:[A-Za-z_][A-Za-z0-9_:]*\s*=\s*)?[A-Za-z_][A-Za-z0-9_:]{2,}\s*\([^;]*\)\s*;", stripped):
                    deactivated.append(f"  [COMMENTED DRIVER]    {rel}:{idx}: {stripped[:100]}")

            # Scan for MMIO / Hardware Registers & Syscall / RPC IDs
            for m in re.finditer(r"\b0x(?:1[0-9A-Fa-f]{7}|04[0-9A-Fa-f]{6}|8000[0-9A-Fa-f]{4}|534E4446)\b", content):
                mmio_addrs.add(m.group(0))
            for m in re.finditer(r"(?:(?:syscall|svc_id|sid|fno|cmd_id|cmd|irq|cause)\s*==\s*(0x[0-9A-Fa-f]+u?|\d+u?)|case\s+(0x[0-9A-Fa-f]{1,4}u?)\s*:)", content, re.I):
                syscalls_rpcs.add(f"{m.group(0)}  ({rel})")

        blob = "\n".join(full_code)
        s1.append(f"\nTotal Runtime Code: {total_lines} lines across {len(srcs)} files")

        # Tab 2: Driver & Hardware Coverage
        s2.append(f"[Driver & Hardware Subsystem Coverage — {plat}]")
        for label, pat in prof["checks"]:
            matches = re.findall(pat, blob, re.I)
            if len(matches) >= 3:
                status = f"IMPLEMENTED ({len(matches)} refs)"
            elif len(matches) > 0:
                status = f"PARTIAL / STUB ({len(matches)} refs)"
            else:
                status = "MISSING (0 refs)"
            s2.append(f"  [{status:<24}] {label}")

        # Unused / Unwired driver functions defined in runtime
        unwired = sorted(f for f in defined_funcs if f not in called_funcs and not f.startswith("main"))
        s2.append(f"\n[Defined Runtime Functions Never Called Internally ({len(unwired)})]")
        for fn in unwired[:60]:
            s2.append(f"  - {fn}()")

        # Tab 3: Deactivated & Stubbed Code
        s3.append(f"[Deactivated Blocks, Commented Drivers & Stub Markers: {len(deactivated)} found]")
        if deactivated:
            s3.extend(deactivated[:150])
        else:
            s3.append("  No #if 0 blocks or STUB/TODO markers detected.")

        # Tab 4: Hardware MMIO, Bus, RPC & Syscall Map
        s4.append(f"[Hardware MMIO Registers & Service IDs Handled ({len(mmio_addrs)})]")
        for addr in sorted(mmio_addrs):
            s4.append(f"  - {addr}")
        s4.append(f"\n[Handled Syscalls, RPC Function Numbers & IRQ Causes ({len(syscalls_rpcs)})]")
        for sr in sorted(syscalls_rpcs)[:120]:
            s4.append(f"  - {sr}")

        mm_findings = scan_mismatched_and_out_of_order(srcs, rdir)
        s5.append(f"[Mismatched Format Strings, Braces, #if/#endif & Out-of-Order Cases: {len(mm_findings)}]")
        if mm_findings:
            s5.extend(mm_findings)
        else:
            s5.append("  No mismatched format strings, braces, #if/#endif blocks, or out-of-order cases detected.")
        if self.hw_faults:
            s3.insert(0, "[Hardware Verification Faults]")
            for hf in self.hw_faults: s3.insert(1, f"  {hf}")
        self.root.after(0, lambda: self._finish_audit(s1, s2, s3, s4, s5))

    def _finish_audit(self, s1, s2, s3, s4, s5):
        for tab, lines in zip(self.tabs.values(), [s1, s2, s3, s4, s5]):
            tab.delete("1.0", "end")
            tab.insert("1.0", "\n".join(lines))
        self.run_btn.config(state="normal")
        self.status_var.set("Runtime implementation audit complete.")

    def save_report(self):
        path = filedialog.asksaveasfilename(defaultextension=".txt", initialfile="runtime_implementation_audit.txt")
        if not path:
            return
        full = "\n\n".join(t.get("1.0", "end").strip() for t in self.tabs.values())
        open(path, "w", encoding="utf-8").write(full)
        self.status_var.set(f"Saved report to {path}")

if __name__ == "__main__":
    root = tk.Tk()
    RuntimeAuditorApp(root)
    root.mainloop()













