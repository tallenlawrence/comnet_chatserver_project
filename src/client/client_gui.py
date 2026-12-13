import queue
import tkinter as tk
from tkinter import scrolledtext, simpledialog

from client import ChatClient


class clientGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Client")
        self.lines = queue.Queue()  # reader thread -> GUI
        self.net = ChatClient(self.lines)
        self.name = simpledialog.askstring("Name", "Username (no spaces):", parent=root) or "guest"
        self.name = self.name.replace(" ", "_")
        root.title(f"Client - {self.name}")

        top = tk.Frame(root)
        top.pack(fill="x", padx=8, pady=8)
      
        connect_frame = tk.Frame(root)
        
        connect_frame.pack(fill="x", side="top", padx=4, pady=(0, 8))
          
        self.connect_label = tk.Label(connect_frame, text="Enter server IP address:")
        self.connect_label.pack(side="left", padx=(0, 0), pady=(0,8))

        self.connect_box = tk.Entry(connect_frame)
        self.connect_box.pack(side="left", fill="x", expand=True)
        self.connect_box.bind("<Return>", self.connect_to_host)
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

        root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.poll()

    def on_close(self):
        self.net.close()
        self.root.destroy()

    def poll(self):
        """Main thread: show messages from the network thread."""
        try:
            while True:
                item = self.lines.get_nowait()
                if isinstance(item, tuple):  # (kind, text)
                    kind, value = item
                    if kind == "status":
                        self.status.config(text=value)
                    elif kind == "connect_btn":
                        command = self.net.close if value == "Disconnect" else self.connect_to_host
                        self.connect_btn.config(text=value, command=command)
                else:
                    self.append_log(item)
        except queue.Empty:
            pass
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
        text = self.chat_box.get().strip()
        if not text:
            return
        parts = text.split(maxsplit=2)
        if parts[0] == "/dm":
            if len(parts) < 3:
                self.append_log("Usage: /dm <name> <message>")
                return
            self.net.send_dm(parts[1], parts[2])
        elif parts[0] == "/help":
            self.append_log("commands:")
            self.append_log("/help - lists all commands")
            self.append_log("/dm <name> <message> - sends a private message to a user")
        elif parts[0][0] == "/":
            self.append_log("Unknown command. Use /help for list of commands")
        else:
            self.net.send_public(text)
        self.chat_box.delete(0, "end")

    def connect_to_host(self, event=None):
        host = self.connect_box.get().strip()
        self.append_log(f"Attempting to connect to {host}")
        self.net.connect(host, self.name)


if __name__ == "__main__":
    root = tk.Tk()
    clientGUI(root)
    root.mainloop()