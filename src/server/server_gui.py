import queue
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import scrolledtext

SERVER_SCRIPT = Path(__file__).with_name("server.py")


class ServerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Server")
        self.lines = queue.Queue()  # reader thread -> GUI
        self.proc = None



        top = tk.Frame(root)
        top.pack(fill="x", padx=8, pady=8)
        self.start_btn = tk.Button(top, text="Start", command=self.start_server)
        self.start_btn.pack(side="left")
        self.stop_btn = tk.Button(top, text="Stop", command=self.stop_server, state="disabled")
        self.stop_btn.pack(side="left", padx=4)
        tk.Button(top, text="Clear log", command=self.clear_log).pack(side="right")

                # bottom widgets first, so the log gets the remaining space
        self.status = tk.Label(root, text="Stopped", anchor="w")
        self.status.pack(fill="x", side="bottom", padx=8, pady=(0, 8))

        chat_frame = tk.Frame(root)
        chat_frame.pack(fill="x", side="bottom", padx=8, pady=(0, 8))
        self.chat_box = tk.Entry(chat_frame)
        self.chat_box.pack(side="left", fill="x", expand=True)
        self.chat_box.bind("<Return>", self.send_message)
        self.chat_box.focus()
        self.send_btn = tk.Button(chat_frame, text="Send", command=self.send_message)
        self.send_btn.pack(side="left", padx=(4, 0))

        self.log = scrolledtext.ScrolledText(root, width=70, height=20, state="disabled")
        self.log.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.poll()

    # --- actions ---
    def start_server(self):
        if self.proc:
            return
        try:
            self.proc = subprocess.Popen(
                [sys.executable, "-u", str(SERVER_SCRIPT)],  # -u: unbuffered output
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,  # tracebacks show up in the log too
                text=True,
                bufsize=1,
            )
        except OSError as e:
            self.append_log(f"Could not start: {e}")
            return
        threading.Thread(target=self._read_output, args=(self.proc,), daemon=True).start()
        self._set_running(True)

    def stop_server(self):
        if not self.proc:
            return
        try:
            self.proc.stdin.close()  # ask the server to shut down cleanly
            self.proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        self.proc = None
        self._set_running(False)
        self.append_log("Server stopped.")

    def on_close(self):
        self.stop_server()
        self.root.destroy()

    # --- internals ---
    def _read_output(self, proc):
        for line in proc.stdout:  # runs in a background thread
            self.lines.put(line.rstrip())

    def poll(self):
        """Main thread: show new output and notice if the server exited on its own."""
        try:
            while True:
                self.append_log(self.lines.get_nowait())
        except queue.Empty:
            pass
        if self.proc and self.proc.poll() is not None:
            self.append_log(f"Server exited (code {self.proc.returncode}).")
            self.proc = None
            self._set_running(False)
        self.root.after(100, self.poll)

    def _set_running(self, running):
        self.start_btn.config(state="disabled" if running else "normal")
        self.stop_btn.config(state="normal" if running else "disabled")
        self.status.config(text="Running" if running else "Stopped")

    def append_log(self, text):
        self.log.config(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.config(state="disabled")

    def clear_log(self):
        self.log.config(state="normal")
        self.log.delete("1.0", "end")
        self.log.config(state="disabled")

    def send_message(self, event=None):
        message = self.chat_box.get().strip()
        if not message:
            return
        if not self.proc:
            self.append_log("Server is not running.")
            return
        try:
            self.proc.stdin.write(message + "\n")
            self.proc.stdin.flush()
        except OSError as e:
            self.append_log(f"Could not send: {e}")
            return
        self.append_log(f"<SERVER>: {message}")
        self.chat_box.delete(0, "end")

    def recieve_message(self, user, message):
        self.append_log(f"{user}: {message}")


if __name__ == "__main__":
    root = tk.Tk()
    ServerGUI(root)
    root.mainloop()