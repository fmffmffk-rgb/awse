import socket
import threading
import json
from tkinter import *
from tkinter import scrolledtext, ttk, messagebox

class ChatClient:
    def __init__(self):
        self.client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.nickname = ""
        self.connected = False
        self.create_gui()
    
    def create_gui(self):
        self.root = Tk()
        self.root.title("Chat Client")
        self.root.geometry("500x600")
        
        # إطار الاتصال
        self.connection_frame = Frame(self.root)
        self.connection_frame.pack(pady=10)
        
        Label(self.connection_frame, text="Server IP:").grid(row=0, column=0, padx=5)
        self.ip_entry = Entry(self.connection_frame, width=15)
        self.ip_entry.insert(0, "localhost")
        self.ip_entry.grid(row=0, column=1, padx=5)
        
        Label(self.connection_frame, text="Port:").grid(row=0, column=2, padx=5)
        self.port_entry = Entry(self.connection_frame, width=10)
        self.port_entry.insert(0, "5555")
        self.port_entry.grid(row=0, column=3, padx=5)
        
        Label(self.connection_frame, text="Nickname:").grid(row=1, column=0, padx=5, pady=5)
        self.nickname_entry = Entry(self.connection_frame, width=20)
        self.nickname_entry.grid(row=1, column=1, columnspan=3, padx=5, pady=5)
        
        self.connect_button = Button(self.connection_frame, text="Connect", 
                                     command=self.connect_to_server, bg="green", fg="white")
        self.connect_button.grid(row=2, column=0, columnspan=4, pady=10)
        
        # إطار المستخدمين
        self.users_frame = Frame(self.root)
        self.users_frame.pack(fill=X, padx=10, pady=5)
        
        Label(self.users_frame, text="Online Users:", font=("Arial", 10, "bold")).pack(anchor=W)
        
        self.users_listbox = Listbox(self.users_frame, height=8, width=20)
        self.users_listbox.pack(side=LEFT, fill=Y, padx=(0, 10))
        
        scrollbar = Scrollbar(self.users_frame)
        scrollbar.pack(side=LEFT, fill=Y)
        self.users_listbox.config(yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.users_listbox.yview)
        
        # زر تحديث المستخدمين
        self.refresh_button = Button(self.users_frame, text="Refresh Users", 
                                     command=self.request_users_list)
        self.refresh_button.pack(side=LEFT, padx=5)
        
        # إطار الدردشة
        self.chat_frame = Frame(self.root)
        self.chat_frame.pack(fill=BOTH, expand=True, padx=10, pady=5)
        
        self.chat_display = scrolledtext.ScrolledText(self.chat_frame, height=15, width=50)
        self.chat_display.pack(fill=BOTH, expand=True)
        self.chat_display.config(state=DISABLED)
        
        # إطار الإرسال
        self.input_frame = Frame(self.root)
        self.input_frame.pack(fill=X, padx=10, pady=5)
        
        Label(self.input_frame, text="To:").pack(side=LEFT, padx=5)
        
        self.recipient_var = StringVar()
        self.recipient_var.set("all")
        self.recipient_combo = ttk.Combobox(self.input_frame, 
                                          textvariable=self.recipient_var,
                                          width=15)
        self.recipient_combo.pack(side=LEFT, padx=5)
        
        self.message_entry = Entry(self.input_frame, width=30)
        self.message_entry.pack(side=LEFT, padx=5, fill=X, expand=True)
        self.message_entry.bind("<Return>", lambda e: self.send_message())
        
        self.send_button = Button(self.input_frame, text="Send", 
                                  command=self.send_message, bg="blue", fg="white")
        self.send_button.pack(side=LEFT, padx=5)
        
        # إضافة خيارات للمستلم
        self.recipient_combo['values'] = ['all']
        
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.root.mainloop()
    
    def connect_to_server(self):
        try:
            host = self.ip_entry.get()
            port = int(self.port_entry.get())
            self.nickname = self.nickname_entry.get()
            
            if not self.nickname:
                messagebox.showerror("Error", "Please enter a nickname")
                return
            
            self.client.connect((host, port))
            self.client.send(self.nickname.encode('utf-8'))
            
            self.connected = True
            self.connect_button.config(text="Connected", bg="gray", state=DISABLED)
            self.nickname_entry.config(state=DISABLED)
            
            # بدء استقبال الرسائل
            receive_thread = threading.Thread(target=self.receive_messages)
            receive_thread.daemon = True
            receive_thread.start()
            
            self.display_message(f"Connected to server as {self.nickname}")
            
        except Exception as e:
            messagebox.showerror("Connection Error", f"Cannot connect: {str(e)}")
    
    def receive_messages(self):
        while self.connected:
            try:
                message = self.client.recv(1024).decode('utf-8')
                if message:
                    if message.startswith("USERS_LIST:"):
                        # تحديث قائمة المستخدمين
                        users = message[11:].split(',')
                        self.update_users_list(users)
                    else:
                        self.display_message(message)
            except:
                break
    
    def display_message(self, message):
        self.chat_display.config(state=NORMAL)
        self.chat_display.insert(END, message + "\n")
        self.chat_display.config(state=DISABLED)
        self.chat_display.see(END)
    
    def send_message(self):
        if not self.connected:
            messagebox.showwarning("Not Connected", "You are not connected to server")
            return
        
        message = self.message_entry.get()
        recipient = self.recipient_var.get()
        
        if not message:
            return
        
        try:
            data = {
                'type': 'message',
                'to': recipient,
                'content': message
            }
            
            self.client.send(json.dumps(data).encode('utf-8'))
            self.display_message(f"You to {recipient}: {message}")
            self.message_entry.delete(0, END)
            
        except Exception as e:
            messagebox.showerror("Error", f"Cannot send message: {str(e)}")
    
    def request_users_list(self):
        if self.connected:
            try:
                data = {'type': 'get_users'}
                self.client.send(json.dumps(data).encode('utf-8'))
            except:
                pass
    
    def update_users_list(self, users):
        self.recipient_combo['values'] = ['all'] + [user for user in users if user != self.nickname]
        
        self.users_listbox.delete(0, END)
        for user in users:
            if user == self.nickname:
                self.users_listbox.insert(END, f"{user} (You)")
            else:
                self.users_listbox.insert(END, user)
    
    def on_closing(self):
        if self.connected:
            self.connected = False
            self.client.close()
        self.root.destroy()

if __name__ == "__main__":
    client = ChatClient()
