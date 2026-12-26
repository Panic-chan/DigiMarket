"""DigiMarket: интернет-магазин цифровых товаров. Python 3, Tkinter, JSON."""
import csv, hashlib, json, os, zipfile
import tkinter as tk
import data_io as io
from data_validator import manual
from pathlib import Path
from datetime import datetime
from market.manager import DataManager
from market.constants import MIN_RATING, MAX_RATING, TABLES, DISPUTE_DAYS
from tkinter import ttk, messagebox as mb, filedialog

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
NAMES = TABLES
db = {}
manager = DataManager(db)
ROLES = {"Покупатель": "buyer", "Продавец": "seller", "Администратор": "admin"}
STATES = {"active":"В продаже", "moderation":"На проверке", "rejected":"Отклонён",
          "paid":"Оплачен", "dispute":"Открыт спор", "completed":"Завершён", "refunded":"Возврат"}

def state(rec):
    return STATES.get(rec["status"], rec["status"])

from market import catalog as inventory, orders, theme
from market.catalog import stock
from market.orders import expired
from market.theme import BG, CARD, DARK, ACCENT, MUTED, COLORS
from market.demo import DEMO


# ---------- данные ----------
def path(name):
    return os.path.join(DIR, name + ".json")

def save():
    for n in NAMES:
        with open(path(n), "w", encoding="utf-8") as f:
            json.dump(db[n], f, ensure_ascii=False, indent=2)

find = manager.find
add = manager.add


def pw_hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 100_000).hex()

def new_user(login, password, role):
    salt = os.urandom(16).hex()
    return add("users", login=login, salt=salt, password_hash=pw_hash(password, salt),
               role=role, balance=0.0, rating=0.0, is_blocked=False)

def load():
    os.makedirs(DIR, exist_ok=True)
    for n in NAMES:
        db[n] = []
        if os.path.exists(path(n)):
            with open(path(n), encoding="utf-8") as f:
                db[n] = json.load(f)
    if not db["users"]:  # демонстрационные данные
        new_user("admin", "admin", "admin")
        seller = new_user("seller", "seller", "seller")
        new_user("buyer", "buyer", "buyer")
    add_demo_goods()
    settle()

def add_demo_goods():
    """Один раз добавляет демо-товары, в том числе в уже существующую базу."""
    marker = os.path.join(DIR, "demo_v2.txt")
    if os.path.exists(marker):
        return
    seller = next((u for u in db["users"] if u["role"] == "seller"), None)
    if not seller:
        return
    titles = {p["title"] for p in db["products"]}
    for category, goods in DEMO.items():
        cat = next((c for c in db["categories"] if c["name"] == category), None) or add("categories", name=category)
        for title, price in goods:
            if title not in titles:
                add("products", seller_id=seller["id"], category_id=cat["id"], title=title,
                    description="Цифровой товар. Код выдаётся сразу после оплаты.",
                    price=float(price), status="active", reject_reason="",
                    keys=[{"value": f"DEMO-{os.urandom(4).hex().upper()}", "is_sold": False} for _ in range(5)])
    save()
    with open(marker, "w") as f:
        f.write("ok")

def settle():
    orders.settle_due(db)
    save()


def setup_style():
    theme.setup_style(root)


def label(parent, text, size=10, color=DARK, bg=CARD, bold=False, **kw):
    return tk.Label(parent, text=text, fg=color, bg=bg,
                    font=("Segoe UI", size, "bold" if bold else "normal"), **kw)

def form(title, fields):
    """fields: (подпись, значение) или (подпись, список вариантов). Возвращает список строк или None."""
    win = tk.Toplevel(root)
    win.title(title)
    win.transient(root)
    tk.Label(win,text=title,bg=BG,fg=DARK,font=("Segoe UI",14,"bold")).grid(row=0,columnspan=2,pady=10)
    win.configure(bg=BG)
    entries, result = [], []
    for row, (label, value) in enumerate(fields,1):
        ttk.Label(win, text=label).grid(row=row, column=0, sticky="w", padx=8, pady=4)
        if isinstance(value, list):
            w = ttk.Combobox(win, values=value, state="readonly", width=37)
            w.current(0)
        else:
            w = ttk.Entry(win, width=40, show="*" if label == "Пароль" else "")
            w.insert(0, value)
        w.grid(row=row, column=1, padx=8, pady=4)
        entries.append(w)

    def ok():
        result.extend(e.get().strip() for e in entries)
        win.destroy()

    ttk.Button(win, text="OK", command=ok).grid(row=len(fields)+1, column=1, sticky="e", padx=8, pady=8)
    previous = root.grab_current()
    win.grab_set()
    win.bind("<Return>", lambda e: ok())
    entries[0].focus_set()
    root.wait_window(win)
    if previous and previous.winfo_exists():
        previous.grab_set()
    return result or None

def table(parent, columns, rows):
    """rows: список (id, значения)."""
    area = ttk.Frame(parent)
    tree = ttk.Treeview(area, columns=columns, show="headings", height=14)
    for c in columns:
        tree.heading(c, text=c)
        tree.column(c, width=130)
    for id_, values in rows:
        tree.insert("", "end", iid=str(id_), values=values)
    area.pack(fill="both", expand=True, padx=8, pady=4)
    bar = ttk.Scrollbar(area, command=tree.yview)
    bar.pack(side="right", fill="y")
    tree.configure(yscrollcommand=bar.set)
    tree.pack( fill="both", expand=True)
    return tree

def picked(tree):
    if tree.selection():
        return int(tree.selection()[0])
    mb.showinfo("DigiMarket", "Сначала выберите строку")

def buttons(parent, *items):
    bar = ttk.Frame(parent)
    bar.pack(fill="x", padx=8, pady=4)
    for n, (text, command) in enumerate(items):
        ttk.Button(bar, text=text, command=command, style="TButton" if n else "Accent.TButton").pack(side="left", padx=3)

def clear():
    for w in root.winfo_children():
        w.destroy()

def error(text):
    mb.showerror("Ошибка", text)


# ---------- вход ----------
def login_screen():
    clear()
    box = tk.Frame(root, bg=CARD, padx=60, pady=40)
    box.pack(expand=True)
    label(box, "DigiMarket", 28, ACCENT, bold=True).pack()
    label(box, "Игры, подписки и нейросети за пару кликов", color=MUTED).pack(pady=(0, 24))

    def enter():
        data = form("Вход", [("Логин", ""), ("Пароль", ""), ("Роль", list(ROLES))])
        if not data:
            return
        login, password, role = data
        role = ROLES[role]
        for u in db["users"]:
            if u["login"] == login and u["role"] == role and u["password_hash"] == pw_hash(password, u["salt"]):
                if u["is_blocked"]:
                    return error("Учётная запись заблокирована")
                return main_screen(u)
        error("Неверный логин, пароль или роль")

    def register():
        data = form("Регистрация", [("Логин", ""), ("Пароль", ""), ("Роль", list(ROLES)[:2])])
        if not data:
            return
        if not data[0] or not data[1]:
            return error("Заполните все поля")
        if any(u["login"] == data[0] for u in db["users"]):
            return error("Логин занят")
        new_user(data[0], data[1], ROLES[data[2]])
        save()
        mb.showinfo("DigiMarket", "Регистрация выполнена")

    ttk.Button(box, text="Войти", command=enter, style="Accent.TButton").pack(fill="x", pady=3)
    ttk.Button(box, text="Регистрация", command=register).pack(fill="x", pady=3)

def main_screen(user):
    settle()
    clear()
    top = tk.Frame(root, bg=DARK, padx=18, pady=10)
    top.pack(fill="x")
    label(top, "DigiMarket", 16, "white", DARK, True).pack(side="left")
    ttk.Button(top, text="Выйти", command=login_screen).pack(side="right")
    role = {"buyer": "покупатель", "seller": "продавец", "admin": "администратор"}[user["role"]]
    label(top, f"{user['login']} · {role}", color="#c9c6f5", bg=DARK).pack(side="right", padx=14)
    tabs = ttk.Notebook(root)
    tabs.pack(fill="both", expand=True)
    pages = {"buyer": [("Каталог", catalog), ("Мои покупки", purchases)],
             "seller": [("Мои товары", my_products), ("Продажи и споры", sales)],
             "admin": [("Модерация", moderation), ("Пользователи", users_page),
                       ("Категории", categories), ("Споры", disputes), ("Отчёты", reports), ("Обмен данными", exchange)]}
    frames = []
    for title, builder in pages[user["role"]]:
        frame = ttk.Frame(tabs)
        tabs.add(frame, text=title)
        frames.append((frame, builder))

    def refresh(_=None):
        frame, builder = frames[tabs.index("current")]
        for w in frame.winfo_children():
            w.destroy()
        save()
        builder(frame, user, refresh)

    tabs.bind("<<NotebookTabChanged>>", refresh)
    refresh()


# ---------- покупатель ----------
def scroll_area(parent):
    canvas = tk.Canvas(parent, bg=BG, highlightthickness=0)
    bar = ttk.Scrollbar(parent, command=canvas.yview)
    inner = tk.Frame(canvas, bg=BG)
    window = canvas.create_window(0, 0, window=inner, anchor="nw")
    inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.bind("<Configure>", lambda e: canvas.itemconfigure(window, width=e.width))
    canvas.configure(yscrollcommand=bar.set)
    bar.pack(side="right", fill="y")
    canvas.pack(fill="both", expand=True)

    def wheel(e):
        if canvas.winfo_exists() and str(e.widget).startswith(str(canvas)):
            canvas.yview_scroll(-1 if e.num == 4 or e.delta > 0 else 1, "units")

    for event in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
        root.bind_all(event, wheel)
    return canvas, inner

def catalog(frame, user, refresh):
    bar = ttk.Frame(frame, padding=10)
    bar.pack(fill="x")
    ttk.Label(bar, text="Поиск по названию").pack(side="left", padx=6)
    query = ttk.Entry(bar, width=30)
    query.pack(side="left")
    cats = {"Все категории": None, **{c["name"]: c["id"] for c in db["categories"]}}
    cat = ttk.Combobox(bar, values=list(cats), state="readonly", width=18)
    cat.current(0)
    cat.pack(side="left", padx=8)
    order = ttk.Combobox(bar, values=["Сначала дешёвые", "Сначала дорогие"], state="readonly", width=18)
    order.current(0)
    order.pack(side="left")
    holder = ttk.Frame(frame)

    def search(_=None):
        for w in holder.winfo_children():
            w.destroy()
        found = inventory.search(db["products"], query.get(), cats[cat.get()], order.current() == 1)
        canvas, grid = scroll_area(holder)
        for col in range(3):
            grid.columnconfigure(col, weight=1, uniform="card")
        for n, p in enumerate(found):
            name = find("categories", p["category_id"])["name"]
            tile = tk.Frame(grid, bg=CARD)
            tile.grid(row=n // 3, column=n % 3, padx=8, pady=8, sticky="nsew")
            label(tile, name.upper(), 9, "white", COLORS.get(name, ACCENT), True, pady=14).pack(fill="x")
            label(tile, p["title"], 12, bold=True, wraplength=230, height=2).pack(padx=10, pady=(8, 0))
            seller = find("users", p["seller_id"])["login"]
            label(tile, f"{seller} · в наличии {stock(p)}", 9, MUTED).pack()
            label(tile, f"{p['price']:.2f} ₽", 16, ACCENT, bold=True).pack(pady=4)
            ttk.Button(tile, text="Подробнее", style="Accent.TButton",
                       command=lambda i=p["id"]: card(i, user, search)).pack(fill="x", padx=12, pady=(0, 12))
        if not found:
            label(grid, "Товары не найдены", 13, MUTED, BG).grid(row=0, column=1, pady=40)

    ttk.Button(bar, text="Найти", command=search, style="Accent.TButton").pack(side="left", padx=8)
    query.bind("<Return>", search)
    cat.bind("<<ComboboxSelected>>", search)
    order.bind("<<ComboboxSelected>>", search)
    holder.pack(fill="both", expand=True)
    search()

def card(product_id, user, on_close):
    p = find("products", product_id)
    seller = find("users", p["seller_id"])
    win = tk.Toplevel(root)
    win.title(p["title"])
    win.transient(root)
    win.grab_set()
    win.configure(bg=CARD)
    reviews = [f"{o['review']['rating']}/{MAX_RATING}: {o['review']['text']}" for o in db["orders"]
               if o["product_id"] == p["id"] and o["review"]]
    label(win, p["title"], 16, bold=True, wraplength=380).pack(padx=30, pady=(20, 4))
    label(win, f"{p['price']:.2f} ₽", 22, ACCENT, bold=True).pack()
    text = (f"{p['description']}\n\nПродавец: {seller['login']}, рейтинг {seller['rating']:.1f}\n"
            f"В наличии: {stock(p)}\n\nОтзывы:\n" + ("\n".join(reviews) or "пока нет"))
    label(win, text, color=MUTED, wraplength=380, justify="left").pack(padx=30, pady=12)

    def buy():
        data = form("Оплата", [("E-mail для чека", ""), ("Способ оплаты", ["Банковская карта", "СБП"])])
        if not data:
            return
        if data[0].count("@") != 1 or not all(data[0].split("@")) or " " in data[0]:
            return error("Укажите корректный e-mail")
        if not mb.askyesno("Платёжная система (имитация)", f"Подтвердить платёж {p['price']} ₽?"):
            return error("Платёж отклонён, заказ не создан")
        try:
            order = orders.purchase(db, p, user["id"])
        except ValueError as exc:
            win.destroy()
            on_close()
            return error(str(exc))
        save()
        mb.showinfo("Покупка", f"Ваш ключ: {order['key']}")
        win.destroy()
        on_close()

    ttk.Button(win, text="Оплатить", command=buy, style="Accent.TButton",
               state="normal" if stock(p) else "disabled").pack(pady=(0, 20))

def purchases(frame, user, refresh):
    ttk.Label(frame,text=f"Ключи и заказы  ·  Спор можно открыть в течение {DISPUTE_DAYS} дней после оплаты",padding=10).pack(anchor="w")
    tree = table(frame, ("Товар", "Цена", "Дата", "Статус", "Ключ"),
                 [(o["id"], (find("products", o["product_id"])["title"], o["price"], o["date"],
                             state(o), o["key"])) for o in db["orders"] if o["buyer_id"] == user["id"]])

    def copy():
        if (i := picked(tree)):
            root.clipboard_clear()
            root.clipboard_append(find("orders", i)["key"])

    def dispute():
        if not (i := picked(tree)):
            return
        o = find("orders", i)
        if o["status"] == "paid" and expired(o):
            settle()
            refresh()
        if o["status"] != "paid":
            return error(f"Спор можно открыть по оплаченному заказу в течение {DISPUTE_DAYS} дней")
        data = form("Спор", [("Причина", "")])
        if data and data[0]:
            try:
                orders.open_dispute(o, data[0])
            except ValueError as exc:
                settle()
                refresh()
                return error(str(exc))
            refresh()

    def review():
        if not (i := picked(tree)):
            return
        o = find("orders", i)
        if o["review"] or o["status"] not in ("paid", "completed"):
            return error("Отзыв по этому заказу оставить нельзя")
        data = form("Отзыв", [("Оценка", [str(n) for n in range(MAX_RATING, MIN_RATING - 1, -1)]), ("Текст", "")])
        if not data:
            return
        orders.review_order(db, o, int(data[0]), data[1])
        refresh()

    buttons(frame, ("Копировать ключ", copy), ("Открыть спор", dispute), ("Оставить отзыв", review))


# ---------- продавец ----------
def read_keys():
    name = filedialog.askopenfilename(title="Файл ключей", filetypes=[("Текст", "*.txt")])
    if not name:
        return []
    with open(name, encoding="utf-8-sig") as f:
        codes=[s.strip() for s in f if s.strip()]
    try:
        return inventory.prepare_keys(db["products"], codes)
    except ValueError as exc:
        error(str(exc))
        return []

def product_form(p=None):
    cats = [c["name"] for c in db["categories"]]
    if not cats:
        return error("Сначала создайте категорию")
    if p:  # текущая категория первой в списке
        cats.sort(key=lambda n: n != find("categories", p["category_id"])["name"])
    data = form("Товар", [("Название", p["title"] if p else ""), ("Категория", cats),
                          ("Цена, ₽", p["price"] if p else ""), ("Описание", p["description"] if p else "")])
    if not data:
        return None
    title, cat, price, desc = data
    result = manual(title,desc,price)
    if not result.ok:
        return error("\n".join(result.errors))
    result.data["category_id"] = next(c["id"] for c in db["categories"] if c["name"]==cat)
    return result.data

def my_products(frame, user, refresh):
    ttk.Label(frame,text="Загружайте ключи из файла TXT, по одному в каждой строке.",padding=10).pack(anchor="w")
    tree = table(frame, ("Товар", "Цена", "Остаток", "Статус", "Причина отказа"),
                 [(p["id"], (p["title"], p["price"], stock(p), state(p), p["reject_reason"]))
                  for p in db["products"] if p["seller_id"] == user["id"]])

    def create():
        rec = product_form()
        if not rec:
            return
        keys = read_keys()
        if not keys:
            return error("Файл ключей пуст или не выбран")
        add("products", seller_id=user["id"], status="moderation", reject_reason="", keys=keys, **rec)
        refresh()

    def edit():
        if (i := picked(tree)):
            p = find("products", i)
            rec = product_form(p)
            if rec:
                if (rec["title"], rec["description"]) != (p["title"], p["description"]):
                    p.update(status="moderation", reject_reason="")
                p.update(rec)
                refresh()

    def more_keys():
        if (i := picked(tree)):
            find("products", i)["keys"] += read_keys()
            refresh()

    buttons(frame, ("Добавить товар", create), ("Изменить", edit), ("Добавить ключи", more_keys))

def sales(frame, user, refresh):
    ttk.Label(frame, text=f"Баланс: {user['balance']:.2f} ₽").pack(anchor="w", padx=8, pady=4)
    rows = []
    for o in db["orders"]:
        p = find("products", o["product_id"])
        if p["seller_id"] == user["id"]:
            rows.append((o["id"], (p["title"], o["price"], state(o),
                                   o["dispute"]["reason"] if o["dispute"] else "")))
    tree = table(frame, ("Товар", "Цена", "Статус", "Причина спора"), rows)

    def answer():
        if not (i := picked(tree)):
            return
        o = find("orders", i)
        if o["status"] != "dispute":
            return error("По этому заказу нет открытого спора")
        data = form("Ответ в споре", [("Ответ", o["dispute"]["answer"])])
        if data:
            o["dispute"]["answer"] = data[0]
            refresh()

    def withdraw():
        data = form("Вывод денег (имитация)", [("Сумма", "")])
        if not data:
            return
        try:
            orders.withdraw(user, data[0])
        except ValueError as exc:
            return error(str(exc))
        refresh()

    buttons(frame, ("Ответить в споре", answer), ("Вывести деньги", withdraw))


# ---------- администратор ----------
def admin_action(refresh, action, *args):
    """Report a rejected operation or refresh saved data on success."""
    try:
        action(*args)
    except ValueError as exc:
        return error(str(exc))
    refresh()


def moderation(frame, user, refresh):
    ttk.Label(frame,text="Товары на проверке",padding=10).pack(anchor="w")
    tree = table(frame, ("Товар", "Продавец", "Цена", "Описание"),
                 [(p["id"], (p["title"], find("users", p["seller_id"])["login"], p["price"], p["description"]))
                  for p in db["products"] if p["status"] == "moderation"])

    def approve():
        if (i := picked(tree)):
            admin_action(refresh, manager.moderate, i)

    def reject():
        if (i := picked(tree)):
            data = form("Отклонить", [("Причина", "")])
            if data and data[0]:
                admin_action(refresh, manager.moderate, i, data[0])

    buttons(frame, ("Одобрить", approve), ("Отклонить", reject))

def users_page(frame, user, refresh):
    tree = table(frame, ("Логин", "Роль", "Заблокирован"),
                 [(u["id"], (u["login"], next(k for k,v in ROLES.items() if v == u["role"]), "да" if u["is_blocked"] else "нет")) for u in db["users"]])

    def block():
        if (i := picked(tree)):
            admin_action(refresh, manager.toggle_block, user["id"], i)

    buttons(frame, ("Заблокировать / разблокировать", block))

def categories(frame, user, refresh):
    tree = table(frame, ("Категория",), [(c["id"], (c["name"],)) for c in db["categories"]])

    def edit(number=None):
        current = find("categories", number)["name"] if number else ""
        data = form("Категория", [("Название", current)])
        if data and data[0]:
            admin_action(refresh, manager.category, data[0], number)

    def rename():
        if (i := picked(tree)):
            edit(i)

    def delete():
        if (i := picked(tree)):
            admin_action(refresh, manager.remove_category, i)

    buttons(frame, ("Добавить", edit), ("Переименовать", rename), ("Удалить", delete))

def disputes(frame, user, refresh):
    ttk.Label(frame,text="Открытые споры",padding=10).pack(anchor="w")
    tree = table(frame, ("Заказ", "Причина", "Ответ продавца"),
                 [(o["id"], (o["id"], o["dispute"]["reason"], o["dispute"]["answer"]))
                  for o in db["orders"] if o["status"] == "dispute"])

    def decide(refund):
        if (i := picked(tree)):
            o = find("orders", i)
            orders.resolve(db, o, refund)
            refresh()

    buttons(frame, ("Вернуть деньги", lambda: decide(True)), ("Отклонить спор", lambda: decide(False)))

def reports(frame, user, refresh):
    ttk.Label(frame, text="Отчёты и резервное копирование", font=("Segoe UI", 16, "bold")).pack(anchor="w", padx=14, pady=16)
    ttk.Label(frame, text="Отчёт содержит заказы за выбранные даты, включая возвраты. В архив входят четыре файла JSON.").pack(anchor="w", padx=14, pady=8)
    for key, title in [("paid","Оплачено"),("completed","Завершено"),("dispute","Открыто споров"),("refunded","Возвратов")]:
        count = sum(o["status"] == key for o in db["orders"])
        ttk.Label(frame, text=f"{title} за всё время: {count}",padding=(14,6)).pack(anchor="w")
    def report():
        today = datetime.now().date()
        data = form("Период (ГГГГ-ММ-ДД)", [("С", today.replace(day=1)), ("По", today)])
        if not data:
            return
        try:
            dates = [datetime.strptime(d, "%Y-%m-%d").date() for d in data]
            if dates[0] > dates[1]:
                raise ValueError
            data = [d.isoformat() for d in dates]
        except ValueError:
            return error("Проверьте даты и порядок границ периода")
        rows = [o for o in db["orders"] if data[0] <= o["date"][:10] <= data[1]]
        if not rows:
            return error("Нет продаж за период")
        name = os.path.join(DIR, f"report_{today:%Y%m%d}.csv")
        with open(name, "w", newline="", encoding="utf-8-sig") as f:
            out = csv.writer(f, delimiter=";")
            out.writerow(["Заказ", "Дата", "Товар", "Цена", "Статус"])
            for o in rows:
                out.writerow([o["id"], o["date"], find("products", o["product_id"])["title"],
                              o["price"], o["status"]])
        mb.showinfo("Отчёт", f"Создан файл:\n{name}")

    def backup():
        save()
        name = os.path.join(DIR, f"backup_{datetime.now():%Y%m%d_%H%M%S}.zip")
        with zipfile.ZipFile(name, "w") as z:
            for n in NAMES:
                z.write(path(n), n + ".json")
        mb.showinfo("Резервная копия", f"Создан файл:\n{name}")

    buttons(frame, ("Отчёт о продажах (CSV)", report), ("Резервная копия", backup))


def exchange(frame,user,refresh):
    area=ttk.Frame(frame,padding=20)
    area.pack(fill='both',expand=True)
    ttk.Label(area,text='Обмен данными',font=('Segoe UI',16,'bold')).pack(anchor='w')
    ttk.Label(area,text='Полная копия JSON содержит учётные данные и ключи. Храните её в закрытой папке.',padding=(0,8)).pack(anchor='w')
    pending={}
    fix=tk.BooleanVar(value=False)
    log=tk.Text(area,height=10,font=('Segoe UI',11),wrap='word',state='disabled')
    def show(lines):
        log.config(state='normal')
        log.delete('1.0','end')
        log.insert('end','\n'.join(lines))
        log.config(state='disabled')
    def export():
        folder=filedialog.askdirectory(title='Папка для новой выгрузки')
        if not folder:return
        try:
            dest=Path(folder)/datetime.now().strftime('DigiMarket_%Y%m%d_%H%M%S_%f')
            io.export_all(db,dest)
            show(['Создано пять файлов',str(dest),'database.json, categories.csv, products.csv, orders.csv, report.txt'])
        except (ValueError,OSError,csv.Error) as e:show([str(e)])
    def cancel():
        pending.clear()
        apply.config(state='disabled')
        show(['Данные не изменены. Выберите файл для проверки.'])
    def preview(kind):
        cancel()
        ext='json' if kind=='json' else 'csv'
        path=filedialog.askopenfilename(filetypes=[(ext.upper(),'*.'+ext)])
        if not path:return
        try:
            if kind=='json':
                new=io.import_json(path)
                lines=['Будут полностью заменены все четыре таблицы. Потребуется повторный вход.']+[f'{k}: {len(new[k])}' for k in NAMES]
            else:
                new,lines=io.import_csv(db,kind,path,fix.get())
            pending.update(new=new,kind=kind)
            show([Path(path).name]+lines+['Проверка пройдена. Для сохранения нажмите «Применить».'])
            apply.config(state='normal')
        except (ValueError,OSError,csv.Error,RecursionError) as e:show(['Импорт отклонён',str(e),'Данные не изменены.'])
    def commit():
        if not pending or not mb.askyesno('Импорт','Применить изменения? Перед записью будет создана локальная копия JSON.'):return
        backup=Path(DIR)/datetime.now().strftime('before_%Y%m%d_%H%M%S_%f.json')
        prev=db.copy()
        try:
            io.export_json(db,backup)
            db.update({k:pending['new'][k] for k in NAMES})
            save()
        except (OSError,ValueError) as e:
            db.update(prev)
            return error(str(e))
        full=pending['kind']=='json'
        cancel()
        show(['Изменения сохранены.','Копия прежних данных: '+str(backup)])
        if full:login_screen()
    ttk.Button(area,text='Выгрузить все файлы',command=export,style='Accent.TButton').pack(anchor='w',pady=6)
    ttk.Separator(area).pack(fill='x',pady=9)
    ttk.Label(area,text='Проверка перед импортом',font=('Segoe UI',13,'bold')).pack(anchor='w')
    ttk.Checkbutton(area,text='Предложить исправления CSV (пробелы и десятичная запятая)',variable=fix,command=cancel).pack(anchor='w',pady=6)
    row=ttk.Frame(area)
    row.pack(fill='x',pady=4)
    for title,kind in [('Категории CSV','categories'),('Товары CSV','products'),('Полная копия JSON','json')]:
        ttk.Button(row,text=title,command=lambda k=kind:preview(k)).pack(side='left',padx=3)
    log.pack(fill='both',expand=True,pady=8)
    apply=ttk.Button(area,text='Применить',style='Accent.TButton',command=commit)
    apply.pack(side='left')
    ttk.Button(area,text='Отменить',command=cancel).pack(side='left',padx=6)
    cancel()

if __name__ == "__main__":
    root = tk.Tk()
    root.title("DigiMarket")
    root.geometry("1100x680")
    root.minsize(990, 560)
    setup_style()
    load()
    login_screen()
    root.mainloop()
