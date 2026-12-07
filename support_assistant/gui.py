"""Tkinter desktop interface."""
import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from .config import DEFAULT_MODEL, DEFAULT_DRAFT_COUNT
from .pipeline import run_workflow

BG = "#111827"
PANEL = "#1F2937"
TEXT = "#F9FAFB"
MUTED = "#9CA3AF"
ACCENT = "#38BDF8"

def launch():
    root = tk.Tk()
    root.title("Pehla Kadam | Support Triage Assistant")
    root.geometry("900x690")
    root.minsize(780, 610)
    root.configure(bg=BG)

    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    style.configure("TFrame", background=BG)
    style.configure("Panel.TFrame", background=PANEL)
    style.configure("TLabel", background=BG, foreground=TEXT, font=("Segoe UI", 10))
    style.configure("Title.TLabel", background=BG, foreground=TEXT, font=("Segoe UI Semibold", 20))
    style.configure("Sub.TLabel", background=BG, foreground=MUTED, font=("Segoe UI", 9))
    style.configure("Panel.TLabel", background=PANEL, foreground=TEXT)
    style.configure("TEntry", fieldbackground="#374151", foreground=TEXT, insertcolor=TEXT)
    style.configure("TButton", font=("Segoe UI Semibold", 9), padding=(12, 8))
    style.configure("Accent.TButton", background=ACCENT, foreground="#082F49")
    style.map("Accent.TButton", background=[("active", "#7DD3FC")])
    style.configure("Horizontal.TProgressbar", troughcolor="#374151", background=ACCENT)

    csv_var, policy_var = tk.StringVar(), tk.StringVar()
    out_var = tk.StringVar(value=os.path.join(os.path.expanduser("~"), "PehlaKadam_Output"))
    token_var = tk.StringVar(value=os.getenv("HF_TOKEN", ""))
    model_var = tk.StringVar(value=DEFAULT_MODEL)
    draft_var = tk.StringVar(value=str(DEFAULT_DRAFT_COUNT))
    status_var = tk.StringVar(value="Ready — choose your CSV and reply policy.")

    outer = ttk.Frame(root, padding=22)
    outer.pack(fill="both", expand=True)
    header = ttk.Frame(outer)
    header.pack(fill="x", pady=(0, 16))
    ttk.Label(header, text="Pehla Kadam", style="Title.TLabel").pack(anchor="w")
    ttk.Label(header, text="AI SUPPORT TRIAGE  /  HUGGING FACE INFERENCE", style="Sub.TLabel").pack(anchor="w", pady=(3, 0))

    panel = ttk.Frame(outer, style="Panel.TFrame", padding=18)
    panel.pack(fill="x")
    def file_row(parent, label, variable, kind):
        line = ttk.Frame(parent, style="Panel.TFrame")
        line.pack(fill="x", pady=6)
        ttk.Label(line, text=label, style="Panel.TLabel", width=19).pack(side="left")
        ttk.Entry(line, textvariable=variable).pack(side="left", fill="x", expand=True, padx=8)
        def browse():
            if kind == "csv":
                value = filedialog.askopenfilename(filetypes=[("CSV files", "*.csv")])
            elif kind == "txt":
                value = filedialog.askopenfilename(filetypes=[("Text files", "*.txt")])
            else:
                value = filedialog.askdirectory()
            if value:
                variable.set(value)
        ttk.Button(line, text="Browse", command=browse).pack(side="left")
    file_row(panel, "Support messages CSV", csv_var, "csv")
    file_row(panel, "Reply policy TXT", policy_var, "txt")
    file_row(panel, "Output folder", out_var, "dir")

    options = ttk.Frame(outer)
    options.pack(fill="x", pady=14)
    ttk.Label(options, text="Hugging Face token").grid(row=0, column=0, sticky="w", pady=6)
    token_entry = ttk.Entry(options, textvariable=token_var, show="•", width=48)
    token_entry.grid(row=0, column=1, sticky="ew", padx=10, pady=6)
    ttk.Label(options, text="Model").grid(row=1, column=0, sticky="w", pady=6)
    ttk.Entry(options, textvariable=model_var).grid(row=1, column=1, sticky="ew", padx=10, pady=6)
    ttk.Label(options, text="Replies to draft").grid(row=2, column=0, sticky="w", pady=6)
    ttk.Entry(options, textvariable=draft_var, width=8).grid(row=2, column=1, sticky="w", padx=10, pady=6)
    options.columnconfigure(1, weight=1)

    note = ttk.Label(outer, text="Tip: create a Hugging Face token with Inference Providers permission. The token is used only for this run.", style="Sub.TLabel")
    note.pack(anchor="w", pady=(0, 12))

    actions = ttk.Frame(outer)
    actions.pack(fill="x")
    progress = ttk.Progressbar(actions, mode="determinate", maximum=100)
    progress.pack(side="left", fill="x", expand=True, padx=(0, 12))
    run_btn = ttk.Button(actions, text="Run workflow", style="Accent.TButton")
    run_btn.pack(side="right")

    ttk.Label(outer, textvariable=status_var, style="Sub.TLabel").pack(anchor="w", pady=(12, 5))
    log_frame = ttk.Frame(outer, style="Panel.TFrame", padding=10)
    log_frame.pack(fill="both", expand=True)
    log_box = tk.Text(log_frame, bg="#0B1220", fg="#D1D5DB", insertbackground=TEXT,
                      relief="flat", font=("Consolas", 9), wrap="word", height=14)
    scroll = ttk.Scrollbar(log_frame, command=log_box.yview)
    log_box.configure(yscrollcommand=scroll.set)
    log_box.pack(side="left", fill="both", expand=True)
    scroll.pack(side="right", fill="y")
    log_box.configure(state="disabled")

    def write_log(message):
        def update():
            log_box.configure(state="normal")
            log_box.insert("end", message + "\n")
            log_box.see("end")
            log_box.configure(state="disabled")
        root.after(0, update)

    def progress_update(done, total):
        def update():
            progress.configure(value=(done / total * 100) if total else 0)
            status_var.set(f"Drafting replies: {done}/{total}")
        root.after(0, update)

    def run():
        if not csv_var.get() or not policy_var.get():
            messagebox.showwarning("Missing files", "Please select both the support CSV and reply policy TXT.")
            return
        try:
            draft_count = int(draft_var.get())
            if not 0 <= draft_count <= 200:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Invalid draft count", "Enter a number between 0 and 200.")
            return
        run_btn.configure(state="disabled")
        progress.configure(value=0)
        status_var.set("Processing messages…")
        write_log("Starting workflow. Keep this window open.")
        def worker():
            try:
                output, report = run_workflow(
                    csv_var.get(), policy_var.get(), out_var.get(),
                    token_var.get().strip(), model_var.get().strip() or DEFAULT_MODEL,
                    draft_count, write_log, progress_update
                )
                def done():
                    run_btn.configure(state="normal")
                    status_var.set(f"Completed — {report['messages_processed']} messages tagged; {report['drafts_generated']} replies drafted.")
                    messagebox.showinfo("Workflow completed", f"Output CSV:\n{output}\n\nRun report includes model/token usage and fallback counts.")
                root.after(0, done)
            except Exception as exc:
                write_log(f"ERROR: {exc}")
                def failed():
                    run_btn.configure(state="normal")
                    status_var.set("Run failed — see log.")
                    messagebox.showerror("Workflow failed", str(exc))
                root.after(0, failed)
        threading.Thread(target=worker, daemon=True).start()

    run_btn.configure(command=run)
    root.mainloop()
