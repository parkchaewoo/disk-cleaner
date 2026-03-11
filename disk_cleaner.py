#!/usr/bin/env python3
"""Disk Usage Analyzer & Cleanup Tool - GUI application for analyzing and cleaning up files by type."""

import os
import sys
import json
import fnmatch
import threading
import collections
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog

# --- Configuration ---
CONFIG_PATH = os.path.join(os.path.expanduser("~"), ".disk_cleaner_config.json")


def format_size(size_bytes):
    """Convert bytes to human-readable string."""
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if abs(size_bytes) < 1024.0:
            return f"{size_bytes:,.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:,.2f} PB"


def parse_patterns(pattern_string):
    """Split pattern string by semicolons into a list of patterns."""
    return [p.strip() for p in pattern_string.split(";") if p.strip()]


def matches_any_pattern(rel_path, basename, patterns):
    """Check if a file matches any of the given patterns.

    If pattern contains a path separator, match against full relative path.
    Otherwise, match against basename only.
    """
    for pat in patterns:
        pat_normalized = pat.replace("\\", os.sep).replace("/", os.sep)
        if os.sep in pat_normalized:
            rel_normalized = rel_path.replace("\\", os.sep).replace("/", os.sep)
            if fnmatch.fnmatch(rel_normalized, pat_normalized):
                return True
        else:
            if fnmatch.fnmatch(basename, pat_normalized):
                return True
    return False


def load_config():
    """Load configuration from JSON file."""
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"last_folder": "", "last_pattern": "", "presets": {}}


def save_config(config):
    """Save configuration to JSON file."""
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
    except OSError:
        pass


class DiskCleanerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Disk Usage Cleaner")
        self.root.geometry("800x600")
        self.root.minsize(600, 450)

        self.config = load_config()
        self.scan_root = tk.StringVar(value=self.config.get("last_folder", ""))
        self.status_text = tk.StringVar(value="Ready")
        self.pattern_var = tk.StringVar(value=self.config.get("last_pattern", ""))
        self.summary_text = tk.StringVar(value="")

        self.file_data = {}  # ext -> [count, total_bytes]
        self.scanning = False
        self.sort_reverse = {}

        self._build_ui()

    def _build_ui(self):
        # --- Top: Folder selection ---
        top_frame = tk.Frame(self.root, padx=8, pady=6)
        top_frame.pack(fill=tk.X)
        tk.Label(top_frame, text="Folder:").pack(side=tk.LEFT)
        tk.Entry(top_frame, textvariable=self.scan_root).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=4)
        tk.Button(top_frame, text="Browse...", command=self._browse_folder).pack(side=tk.LEFT, padx=2)
        tk.Button(top_frame, text="Scan", command=self._start_scan, bg="#4CAF50", fg="white").pack(side=tk.LEFT, padx=2)

        # --- Middle: Treeview ---
        tree_frame = tk.Frame(self.root)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=4)

        columns = ("extension", "files", "size")
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", selectmode="extended")
        self.tree.heading("extension", text="Extension", command=lambda: self._sort_column("extension"))
        self.tree.heading("files", text="Files", command=lambda: self._sort_column("files"))
        self.tree.heading("size", text="Total Size", command=lambda: self._sort_column("size"))
        self.tree.column("extension", width=200, anchor=tk.W)
        self.tree.column("files", width=100, anchor=tk.E)
        self.tree.column("size", width=150, anchor=tk.E)

        scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # --- Summary ---
        tk.Label(self.root, textvariable=self.summary_text, anchor=tk.W, padx=12,
                 font=("", 10, "bold")).pack(fill=tk.X)

        # --- Pattern area ---
        pat_frame = tk.LabelFrame(self.root, text="Delete Patterns", padx=8, pady=6)
        pat_frame.pack(fill=tk.X, padx=8, pady=4)

        row1 = tk.Frame(pat_frame)
        row1.pack(fill=tk.X)
        tk.Label(row1, text="Pattern:").pack(side=tk.LEFT)
        tk.Entry(row1, textvariable=self.pattern_var).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=4)
        tk.Button(row1, text="Preview", command=self._preview_delete).pack(side=tk.LEFT, padx=2)
        tk.Button(row1, text="Delete Matching", command=self._start_delete,
                  bg="#f44336", fg="white").pack(side=tk.LEFT, padx=2)

        row2 = tk.Frame(pat_frame)
        row2.pack(fill=tk.X, pady=(4, 0))
        tk.Label(row2, text="Examples: *.dbc; doc\\*.html; qc\\**\\*",
                 fg="gray", font=("", 9)).pack(side=tk.LEFT)

        # Preset controls
        tk.Button(row2, text="Save Preset", command=self._save_preset).pack(side=tk.RIGHT, padx=2)
        tk.Button(row2, text="Delete Preset", command=self._delete_preset).pack(side=tk.RIGHT, padx=2)
        self.preset_var = tk.StringVar()
        preset_names = list(self.config.get("presets", {}).keys())
        self.preset_combo = ttk.Combobox(row2, textvariable=self.preset_var, values=preset_names,
                                         width=20, state="readonly")
        self.preset_combo.pack(side=tk.RIGHT, padx=2)
        self.preset_combo.bind("<<ComboboxSelected>>", self._load_preset)
        tk.Label(row2, text="Presets:").pack(side=tk.RIGHT, padx=(8, 2))

        # --- Progress bar ---
        prog_frame = tk.Frame(self.root, padx=8, pady=4)
        prog_frame.pack(fill=tk.X)
        self.progress = ttk.Progressbar(prog_frame, mode="determinate", maximum=100)
        self.progress.pack(fill=tk.X)

        # --- Status bar ---
        tk.Label(self.root, textvariable=self.status_text, anchor=tk.W, padx=8,
                 relief=tk.SUNKEN, bd=1).pack(fill=tk.X, side=tk.BOTTOM)

    def _browse_folder(self):
        folder = filedialog.askdirectory(initialdir=self.scan_root.get() or None)
        if folder:
            self.scan_root.set(folder)

    def _save_preset(self):
        pattern = self.pattern_var.get().strip()
        if not pattern:
            messagebox.showwarning("Warning", "패턴을 먼저 입력하세요.")
            return
        name = simpledialog.askstring("Save Preset", "프리셋 이름:")
        if not name:
            return
        if "presets" not in self.config:
            self.config["presets"] = {}
        self.config["presets"][name] = pattern
        save_config(self.config)
        self.preset_combo["values"] = list(self.config["presets"].keys())
        self.preset_var.set(name)
        messagebox.showinfo("Saved", f"프리셋 '{name}' 저장 완료.")

    def _load_preset(self, event=None):
        name = self.preset_var.get()
        if name and name in self.config.get("presets", {}):
            self.pattern_var.set(self.config["presets"][name])

    def _delete_preset(self):
        name = self.preset_var.get()
        if not name:
            messagebox.showwarning("Warning", "삭제할 프리셋을 선택하세요.")
            return
        if name in self.config.get("presets", {}):
            del self.config["presets"][name]
            save_config(self.config)
            self.preset_combo["values"] = list(self.config.get("presets", {}).keys())
            self.preset_var.set("")
            messagebox.showinfo("Deleted", f"프리셋 '{name}' 삭제됨.")

    # --- Scan ---
    def _start_scan(self):
        folder = self.scan_root.get().strip()
        if not folder or not os.path.isdir(folder):
            messagebox.showwarning("Warning", "유효한 폴더를 선택하세요.")
            return
        if self.scanning:
            messagebox.showwarning("Warning", "작업이 진행 중입니다.")
            return
        self.scanning = True
        self.progress["value"] = 0
        self.status_text.set("Counting files...")
        # Save last folder/pattern
        self.config["last_folder"] = folder
        self.config["last_pattern"] = self.pattern_var.get()
        save_config(self.config)
        threading.Thread(target=self._scan_worker, args=(folder,), daemon=True).start()

    def _scan_worker(self, folder):
        # Phase 1: count files
        total_files = 0
        for _, _, files in os.walk(folder, followlinks=False):
            total_files += len(files)
        if total_files == 0:
            self.root.after(0, self._scan_complete, {}, 0)
            return

        self.root.after(0, lambda: self.status_text.set(f"Scanning {total_files:,} files..."))

        # Phase 2: collect sizes
        data = collections.defaultdict(lambda: [0, 0])  # ext -> [count, bytes]
        processed = 0
        last_update = 0
        for dirpath, _, filenames in os.walk(folder, followlinks=False):
            for fname in filenames:
                filepath = os.path.join(dirpath, fname)
                try:
                    size = os.path.getsize(filepath)
                except OSError:
                    size = 0
                ext = os.path.splitext(fname)[1].lower()
                if not ext:
                    ext = "(no extension)"
                data[ext][0] += 1
                data[ext][1] += size
                processed += 1
                if processed - last_update >= 500:
                    last_update = processed
                    pct = processed / total_files * 100
                    self.root.after(0, lambda p=pct, pr=processed: (
                        self.progress.configure(value=p),
                        self.status_text.set(f"Scanning... {pr:,}/{total_files:,}")
                    ))

        self.root.after(0, self._scan_complete, dict(data), total_files)

    def _scan_complete(self, data, total_files):
        self.file_data = data
        self._update_table()
        total_size = sum(v[1] for v in data.values())
        total_count = sum(v[0] for v in data.values())
        self.summary_text.set(f"Total: {total_count:,} files, {format_size(total_size)}")
        self.progress["value"] = 100
        self.status_text.set(f"Scan complete - {len(data)} extension types found")
        self.scanning = False

    def _update_table(self):
        self.tree.delete(*self.tree.get_children())
        sorted_data = sorted(self.file_data.items(), key=lambda x: x[1][1], reverse=True)
        for ext, (count, total_bytes) in sorted_data:
            self.tree.insert("", tk.END, values=(ext, f"{count:,}", format_size(total_bytes)))

    def _sort_column(self, col):
        reverse = self.sort_reverse.get(col, False)
        self.sort_reverse[col] = not reverse

        items = [(self.tree.set(iid, col), iid) for iid in self.tree.get_children()]

        if col == "files":
            items.sort(key=lambda x: int(x[0].replace(",", "")), reverse=reverse)
        elif col == "size":
            # Sort by raw bytes from file_data
            def get_bytes(iid):
                ext = self.tree.set(iid, "extension")
                return self.file_data.get(ext, [0, 0])[1]
            children = list(self.tree.get_children())
            children.sort(key=get_bytes, reverse=reverse)
            for i, iid in enumerate(children):
                self.tree.move(iid, "", i)
            return
        else:
            items.sort(key=lambda x: x[0].lower(), reverse=reverse)

        for i, (_, iid) in enumerate(items):
            self.tree.move(iid, "", i)

    # --- Delete ---
    def _collect_matching_files(self, folder, patterns):
        """Walk folder and return list of (filepath, size) matching any pattern."""
        matching = []
        for dirpath, _, filenames in os.walk(folder, followlinks=False):
            for fname in filenames:
                filepath = os.path.join(dirpath, fname)
                rel_path = os.path.relpath(filepath, folder)
                if matches_any_pattern(rel_path, fname, patterns):
                    try:
                        size = os.path.getsize(filepath)
                    except OSError:
                        size = 0
                    matching.append((filepath, size))
        return matching

    def _preview_delete(self):
        folder = self.scan_root.get().strip()
        pattern_str = self.pattern_var.get().strip()
        if not folder or not os.path.isdir(folder):
            messagebox.showwarning("Warning", "유효한 폴더를 먼저 선택하세요.")
            return
        if not pattern_str:
            messagebox.showwarning("Warning", "삭제 패턴을 입력하세요.")
            return
        if self.scanning:
            messagebox.showwarning("Warning", "작업이 진행 중입니다.")
            return

        patterns = parse_patterns(pattern_str)
        self.status_text.set("Searching matching files...")
        matching = self._collect_matching_files(folder, patterns)

        if not matching:
            messagebox.showinfo("Preview", "패턴에 매칭되는 파일이 없습니다.")
            self.status_text.set("Ready")
            return

        total_size = sum(s for _, s in matching)
        # Build ext breakdown
        ext_stats = collections.defaultdict(lambda: [0, 0])
        for fp, sz in matching:
            ext = os.path.splitext(fp)[1].lower() or "(no extension)"
            ext_stats[ext][0] += 1
            ext_stats[ext][1] += sz

        lines = [f"매칭 파일: {len(matching):,}개, 총 {format_size(total_size)}", "",
                 "확장자별 내역:"]
        for ext, (cnt, sz) in sorted(ext_stats.items(), key=lambda x: x[1][1], reverse=True):
            lines.append(f"  {ext}: {cnt:,}개, {format_size(sz)}")
        lines.append("")
        # Show first 20 files
        lines.append("파일 목록 (최대 20개):")
        for fp, sz in matching[:20]:
            lines.append(f"  {os.path.relpath(fp, folder)} ({format_size(sz)})")
        if len(matching) > 20:
            lines.append(f"  ... 외 {len(matching) - 20:,}개")

        messagebox.showinfo("Preview - Delete Target", "\n".join(lines))
        self.status_text.set("Ready")

    def _start_delete(self):
        folder = self.scan_root.get().strip()
        pattern_str = self.pattern_var.get().strip()
        if not folder or not os.path.isdir(folder):
            messagebox.showwarning("Warning", "유효한 폴더를 먼저 선택하세요.")
            return
        if not pattern_str:
            messagebox.showwarning("Warning", "삭제 패턴을 입력하세요.")
            return
        if self.scanning:
            messagebox.showwarning("Warning", "작업이 진행 중입니다.")
            return

        patterns = parse_patterns(pattern_str)
        self.status_text.set("Searching matching files...")
        matching = self._collect_matching_files(folder, patterns)

        if not matching:
            messagebox.showinfo("Info", "패턴에 매칭되는 파일이 없습니다.")
            self.status_text.set("Ready")
            return

        total_size = sum(s for _, s in matching)
        confirm = messagebox.askyesno(
            "Confirm Deletion",
            f"{len(matching):,}개 파일 삭제 ({format_size(total_size)})\n\n"
            f"패턴: {pattern_str}\n\n"
            f"이 작업은 되돌릴 수 없습니다. 계속하시겠습니까?"
        )
        if not confirm:
            self.status_text.set("Cancelled")
            return

        self.scanning = True
        self.progress["value"] = 0
        # Save pattern
        self.config["last_pattern"] = pattern_str
        save_config(self.config)
        threading.Thread(target=self._delete_worker, args=(matching,), daemon=True).start()

    def _delete_worker(self, files_to_delete):
        total = len(files_to_delete)
        success_count = 0
        fail_count = 0
        deleted_size = 0
        failed_size = 0
        deleted_by_ext = collections.defaultdict(lambda: [0, 0])
        last_update = 0

        for i, (filepath, size) in enumerate(files_to_delete):
            try:
                os.remove(filepath)
                success_count += 1
                deleted_size += size
                ext = os.path.splitext(filepath)[1].lower() or "(no extension)"
                deleted_by_ext[ext][0] += 1
                deleted_by_ext[ext][1] += size
            except OSError:
                fail_count += 1
                failed_size += size

            if i - last_update >= 100 or i == total - 1:
                last_update = i
                pct = (i + 1) / total * 100
                self.root.after(0, lambda p=pct, idx=i: (
                    self.progress.configure(value=p),
                    self.status_text.set(f"Deleting... {idx + 1:,}/{total:,}")
                ))

        self.root.after(0, self._delete_complete, success_count, fail_count,
                        deleted_size, failed_size, dict(deleted_by_ext))

    def _delete_complete(self, success_count, fail_count, deleted_size, failed_size, deleted_by_ext):
        self.scanning = False
        self.progress["value"] = 100

        # Build result message
        lines = [
            f"삭제 완료!",
            f"",
            f"삭제된 파일: {success_count:,}개",
            f"확보된 용량: {format_size(deleted_size)}",
        ]
        if fail_count > 0:
            lines.append(f"실패: {fail_count:,}개 ({format_size(failed_size)})")
        lines.append("")
        lines.append("확장자별 삭제 내역:")
        for ext, (cnt, sz) in sorted(deleted_by_ext.items(), key=lambda x: x[1][1], reverse=True):
            lines.append(f"  {ext}: {cnt:,}개, {format_size(sz)}")

        messagebox.showinfo("Deletion Result", "\n".join(lines))
        self.status_text.set(f"Deleted {success_count:,} files, freed {format_size(deleted_size)}")

        # Auto rescan
        self._start_scan()


if __name__ == "__main__":
    root = tk.Tk()
    app = DiskCleanerApp(root)
    root.mainloop()
