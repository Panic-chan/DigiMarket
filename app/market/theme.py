from tkinter import ttk

BG, CARD, DARK, ACCENT, MUTED = "#f2f3f8", "#ffffff", "#1e1f36", "#6c4cf1", "#6b6f85"
COLORS = {"Игры": "#3b5bdb", "Подписки": "#0c8f5b", "Нейросети": "#8a3ffc", "Пополнения": "#d9660f"}

def setup_style(root):
    root.configure(bg=BG)
    st = ttk.Style()
    st.theme_use("clam")
    st.configure(".", background=BG, foreground=DARK, font=("Segoe UI", 10))
    st.configure("TButton", padding=(14, 7), background=CARD, borderwidth=0)
    st.map("TButton", background=[("active", "#e4e1fb")])
    st.configure("Accent.TButton", background=ACCENT, foreground="white")
    st.map("Accent.TButton", background=[("disabled", "#b9b6c9"), ("active", "#5537d6")])
    st.configure("TNotebook", borderwidth=0)
    st.configure("TNotebook.Tab", padding=(18, 8))
    st.map("TNotebook.Tab", background=[("selected", CARD)], foreground=[("selected", ACCENT)])
    st.configure("TEntry", padding=6, fieldbackground=CARD)
    st.configure("TCombobox", padding=6, fieldbackground=CARD)
    st.map("TCombobox", fieldbackground=[("readonly", CARD)],
           selectbackground=[("readonly", CARD)], selectforeground=[("readonly", DARK)])
    st.configure("Treeview", rowheight=30, background=CARD, fieldbackground=CARD, borderwidth=0)
    st.configure("Treeview.Heading", background="#e4e1fb", font=("Segoe UI", 10, "bold"), padding=6)
    st.map("Treeview", background=[("selected", ACCENT)], foreground=[("selected", "white")])

