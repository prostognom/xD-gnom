import threading
from socket import *
from customtkinter import *

# Статуси: ключ -> (текст, колір крапки)
STATUSES = {
    'online': ('У апарата', '#2ecc71'),
    'away': ('Пошел кушать', '#f1c40f'),
    'dnd': ('Месячные', '#e74c3c'),
}
UNKNOWN_COLOR = '#95a5a6'  # колір, якщо статус невідомий
STATUS_PREFIX = '/status:'  # службове повідомлення: "імʼя@/status:away"


class MainWindow(CTk):
    def __init__(self):
        super().__init__()

        # Тема: 'dark' або 'light'
        self.theme = 'dark'
        set_appearance_mode(self.theme)

        self.geometry('400x300')
        self.title("Мій чат")

        # Меню
        self.menu_frame = CTkFrame(self, width=30, height=300)
        self.menu_frame.pack_propagate(False)
        self.menu_frame.place(x=0, y=0)

        self.is_show_menu = False
        self.speed_animate_menu = -5
        self.menu_widgets = []

        self.btn = CTkButton(
            self, text='▶️',
            command=self.toggle_show_menu,
            width=30
        )
        self.btn.place(x=0, y=0)

        # Поле чату
        self.chat_field = CTkTextbox(
            self,
            font=('Arial', 14, 'bold'),
            state='disabled'
        )

        # Кольори для крапок статусів (теги тексту)
        for key, (_, color) in STATUSES.items():
            self.chat_field.tag_config(key, foreground=color)
        self.chat_field.tag_config('unknown', foreground=UNKNOWN_COLOR)

        # Поле вводу
        self.message_entry = CTkEntry(
            self,
            placeholder_text='Введіть повідомлення:',
            height=40
        )

        # Кнопка відправки
        self.send_button = CTkButton(
            self,
            text='>',
            width=50,
            height=40,
            command=self.send_message
        )

        # Відправка по Enter
        self.message_entry.bind('<Return>', self.send_message)
        self.message_entry.bind('<KP_Enter>', self.send_message)

        self.username = "Gnom"

        # Статуси
        self.status = 'online'
        self.user_statuses = {self.username: self.status}

        # Підключення до сервера
        self.sock = socket(AF_INET, SOCK_STREAM)

        try:
            self.sock.connect(('localhost', 8080))

            threading.Thread(
                target=self.recv_message,
                daemon=True
            ).start()

            self.send_status()  # повідомляємо всім, що ми в мережі

        except Exception as e:
            self.add_message(str(e))

        self.adaptive_ui()

    # Відкриття меню
    def toggle_show_menu(self):
        self.is_show_menu = not self.is_show_menu

        self.speed_animate_menu *= -1

        if self.is_show_menu:
            self.btn.configure(text='◀️')

            # Імʼя
            self.label = CTkLabel(self.menu_frame, text='Імʼя')
            self.label.pack(pady=(30, 5))

            self.entry = CTkEntry(self.menu_frame)
            self.entry.insert(0, self.username)
            self.entry.pack()

            self.save_btn = CTkButton(
                self.menu_frame,
                text="Зберегти",
                command=self.change_username
            )
            self.save_btn.pack(pady=5)

            # Статус
            self.status_label = CTkLabel(self.menu_frame, text='Статус')
            self.status_label.pack(pady=(20, 5))

            self.status_menu = CTkOptionMenu(
                self.menu_frame,
                values=[text for text, _ in STATUSES.values()],
                command=self.change_status
            )
            self.status_menu.set(STATUSES[self.status][0])
            self.status_menu.pack()

            # Перемикач теми
            self.theme_switch = CTkSwitch(
                self.menu_frame,
                text='Темна тема',
                command=self.toggle_theme
            )
            if self.theme == 'dark':
                self.theme_switch.select()
            self.theme_switch.pack(pady=20)

            self.menu_widgets = [
                self.label, self.entry, self.save_btn,
                self.status_label, self.status_menu, self.theme_switch
            ]

        else:
            self.btn.configure(text='▶️')

            for widget in self.menu_widgets:
                widget.destroy()
            self.menu_widgets = []

        self.show_menu()

    def change_username(self):
        self.username = self.entry.get()
        self.user_statuses[self.username] = self.status
        self.send_status()

    # Зміна теми
    def toggle_theme(self):
        self.theme = 'light' if self.theme == 'dark' else 'dark'
        set_appearance_mode(self.theme)

    # Зміна статусу
    def change_status(self, selected_text):
        for key, (text, _) in STATUSES.items():
            if text == selected_text:
                self.status = key
                break

        self.user_statuses[self.username] = self.status
        self.send_status()
        self.add_message(f"Ваш статус: {selected_text}", self.status)

    def send_status(self):
        data = f"{self.username}@{STATUS_PREFIX}{self.status}\n"

        try:
            self.sock.sendall(data.encode('utf-8'))
        except Exception:
            pass

    # Ключ статусу користувача (для кольору крапки)
    def status_key(self, name):
        key = self.user_statuses.get(name)
        return key if key in STATUSES else 'unknown'

    # Анімація меню
    def show_menu(self):
        width = self.menu_frame.winfo_width()

        if self.is_show_menu and width < 200:
            self.menu_frame.configure(width=width + 5)
            self.after(10, self.show_menu)

        elif not self.is_show_menu and width > 30:
            self.menu_frame.configure(width=width - 5)
            self.after(10, self.show_menu)

    # Адаптивний інтерфейс
    def adaptive_ui(self):
        self.menu_frame.configure(height=self.winfo_height())

        menu_width = self.menu_frame.winfo_width()

        self.chat_field.place(x=menu_width)
        self.chat_field.configure(
            width=self.winfo_width() - menu_width,
            height=self.winfo_height() - 40
        )

        self.send_button.place(
            x=self.winfo_width() - 50,
            y=self.winfo_height() - 40
        )

        self.message_entry.place(
            x=menu_width,
            y=self.winfo_height() - 40
        )

        self.message_entry.configure(
            width=self.winfo_width() - menu_width - 50
        )

        self.after(50, self.adaptive_ui)

    # Відображення повідомлення
    # status_key: 'online' / 'away' / 'dnd' / 'unknown' -> перед текстом буде кольорова крапка
    def add_message(self, text, status_key=None):
        self.chat_field.configure(state='normal')

        if status_key is not None:
            self.chat_field.insert('end', '●', status_key)
            self.chat_field.insert('end', ' ')

        self.chat_field.insert('end', text + '\n')
        self.chat_field.configure(state='disabled')
        self.chat_field.see('end')

    # Обробка вхідного повідомлення (викликається в головному потоці)
    def show_incoming(self, name, message):
        if message.startswith(STATUS_PREFIX):
            key = message[len(STATUS_PREFIX):].strip()

            if key in STATUSES:
                self.user_statuses[name] = key
                text, _ = STATUSES[key]
                self.add_message(f"{name} — {text}", key)
        else:
            self.add_message(f"{name}: {message}", self.status_key(name))

    # Відправка повідомлення
    def send_message(self, event=None):
        message = self.message_entry.get()

        if message:
            data = f"{self.username}@{message}\n"

            try:
                self.sock.sendall(data.encode('utf-8'))
            except:
                self.add_message("Помилка відправки")

            self.message_entry.delete(0, END)

    def recv_message(self):
        buffer = ""

        while True:
            try:
                data = self.sock.recv(4096).decode('utf-8')

                if not data:
                    break

                buffer += data

                while '\n' in buffer:
                    line, buffer = buffer.split('\n', 1)

                    if '@' in line:
                        name, message = line.split('@', 1)

                        self.after(0, self.show_incoming, name, message)

            except Exception as e:
                print("Помилка отримання:", e)
                break


win = MainWindow()
win.mainloop()