import queue
import subprocess
import sys
import threading
import tkinter as tk
import asyncio
from pathlib import Path
from tkinter import scrolledtext

CLIENT_SCRIPT = Path(__file__).with_name("client.py")
from client import connect_to_server


class clientGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Client")
        self.lines = queue.Queue()  # reader thread -> GUI
        self.proc = None



        top = tk.Frame(root)
        top.pack(fill="x", padx=8, pady=8)
      
        connect_frame = tk.Frame(root)
        
        connect_frame.pack(fill="x", side="top", padx=4, pady=(0, 8))
          
        self.connect_label = tk.Label(connect_frame, text="Enter server IP address:")
        self.connect_label.pack(side="left", padx=(0, 0), pady=(0,8))

        self.connect_box = tk.Entry(connect_frame)
        self.connect_box.pack(side="left", fill="x", expand=True)
        self.connect_box.bind("<Return>", self.send_message)
        self.connect_box.focus()
        self.connect_btn = tk.Button(connect_frame, text="Connect", command=self.connect_to_host)
        self.connect_btn.pack(side="left", padx=(4, 0))
        
                # bottom widgets first, so the log gets the remaining space
        self.status = tk.Label(root, text="Not connected", anchor="w")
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

        # root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.poll()

    # # --- actions ---
    # def start_server(self):
    #     if self.proc:
    #         return
    #     try:
    #         self.proc = subprocess.Popen(
    #             [sys.executable, "-u", str(SERVER_SCRIPT)],  # -u: unbuffered output
    #             stdout=subprocess.PIPE,
    #             stderr=subprocess.STDOUT,  # tracebacks show up in the log too
    #             text=True,
    #             bufsize=1,
    #         )
    #     except OSError as e:
    #         self.append_log(f"Could not start: {e}")
    #         return
    #     threading.Thread(target=self._read_output, args=(self.proc,), daemon=True).start()
    #     self._set_running(True)

    # def stop_server(self):
    #     if not self.proc:
    #         return
    #     self.proc.terminate()
    #     try:
    #         self.proc.wait(timeout=3)
    #     except subprocess.TimeoutExpired:
    #         self.proc.kill()
    #     self.proc = None
    #     self._set_running(False)
    #     self.append_log("Server stopped.")

    # def on_close(self):
    #     self.stop_server()
    #     self.root.destroy()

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
        self.append_log(f"<Client>: {message}")
        self.chat_box.delete(0, "end")

    def connect_to_host(self, event=None):
        host = self.connect_box.get().strip()
        self.append_log(f"Attempting to connect to {host}")
        connection_statement = connect_to_server(host)
        threading.Thread(
        target=lambda: asyncio.run(connect_to_server(host)),
        daemon=True
    ).start()
        # if self.proc:
        #     return
        # try:
        #     self.proc = subprocess.Popen(
        #         [sys.executable, "-u", str(CLIENT_SCRIPT)],  # -u: unbuffered output
        #         stdout=subprocess.PIPE,
        #         stderr=subprocess.STDOUT,  # tracebacks show up in the log too
        #         text=True,
        #                 bufsize=1,
        #     )
        # except OSError as e:
        #     self.append_log(f"Could not start: {e}")
        #     return
        # threading.Thread(target=self._read_output, args=(self.proc,), daemon=True).start()
        # self._set_running(True)
        self.append_log(f"Connected to {host}")


if __name__ == "__main__":
    root = tk.Tk()
    clientGUI(root)
    root.mainloop()