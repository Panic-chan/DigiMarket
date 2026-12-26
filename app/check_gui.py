"""Integration checks with a temporary data store. Run on a desktop with Tk."""
import os, tempfile, subprocess, sys, glob, csv, zipfile
import digimarket as d
from tkinter import ttk
from datetime import datetime,timedelta
os.chdir(os.path.dirname(os.path.abspath(__file__)))
temp=tempfile.TemporaryDirectory()
d.DIR=temp.name
r=d.root=d.tk.Tk()
r.geometry('1100x680+15+15')
r.report_callback_exception=lambda *args:sys.excepthook(*args)
d.setup_style()
d.load()
d.login_screen()
msgs=[]
d.mb.showinfo=lambda a,b: msgs.append(b)
d.mb.showerror=d.mb.showinfo
d.mb.askyesno=lambda *args:True
d.filedialog.askopenfilename=lambda **kw:'keys.txt'
def walk(w):
    for x in w.winfo_children():
        yield x
        yield from walk(x)
def get(cls,w=r):
    return next(x for x in walk(w) if isinstance(x,cls))
def press(name):
    next(x for x in walk(r) if isinstance(x,ttk.Button) and x['text']==name).invoke()
    r.update()
def tab(name):
    n=get(ttk.Notebook)
    n.select(next(t for t in n.tabs() if n.tab(t,'text')==name))
    r.update()
def select(last=True):
    t=get(ttk.Treeview,get(ttk.Notebook).nametowidget(get(ttk.Notebook).select()))
    i=t.get_children()[-1 if last else 0]
    t.selection_set(i)
    t.see(i)
    r.update()
def shot(name,w=r):
    r.update()
    if '--capture' in sys.argv:
        subprocess.run(['import','-window',str(w.winfo_id()),'screens/'+name+'.png'],check=True,timeout=6)
def form(action,vals,snap=None):
    def fill():
        w=r.grab_current()
        try:
            for x,v in zip([x for x in walk(w) if isinstance(x,ttk.Entry)],vals):
                if isinstance(x,ttk.Combobox):x.set(v)
                else:x.delete(0,'end');x.insert(0,v)
            if snap:shot(snap,w)
            press('OK')
        except Exception:
            w.destroy()
            raise
    r.after(100,fill)
    press(action)
def login(user):
    if any(isinstance(x,ttk.Notebook) for x in walk(r)):press('Выйти')
    form('Войти',[user,user,next(k for k,v in d.ROLES.items() if v==user)])
    get(ttk.Notebook)
def passed(s):print('OK',s,flush=True)
shot('start')
form('Регистрация',['demo','sample','Покупатель'],'register')
assert len(d.db['users'])==4
form('Регистрация',['demo','sample','Покупатель'])
assert msgs[-1]=='Логин занят' and len(d.db['users'])==4
passed('Регистрация и повтор логина')
form('Войти',['buyer','wrong','Покупатель'],'login')
assert msgs[-1].startswith('Неверный')
passed('Неверный пароль')
login('seller')
prod=['Pixel Garden','Игры','490','Ключ для ПК']
form('Добавить товар',[*prod[:2],'0',prod[-1]])
assert len(d.db['products'])==27
passed('Нулевая цена')
form('Добавить товар',prod,'new')
p=d.db['products'][-1]
assert p['status']=='moderation' and d.stock(p)==3
select()
shot('seller')
passed('Создание товара и загрузка трёх ключей')
login('admin')
select()
shot('moderation')
press('Одобрить')
assert p['status']=='active'
passed('Одобрение товара')
tab('Пользователи')
select(False)
press('Заблокировать / разблокировать')
assert msgs[-1]=='Нельзя заблокировать себя'
shot('users')
passed('Запрет самоблокировки')
tab('Категории')
select(False)
press('Удалить')
assert msgs[-1]=='В категории есть товары'
shot('cats')
passed('Запрет удаления занятой категории')
login('buyer')
shot('catalog')
def card():
    tab('Каталог')
    e=get(ttk.Entry)
    e.delete(0,'end')
    e.insert(0,'pixel')
    press('Найти')
    press('Подробнее')
card()
shot('card',r.grab_current())
form('Оплатить',['bad','СБП'])
assert not d.db['orders'] and d.stock(p)==3 and 'e-mail' in msgs[-1]
passed('Ошибочный адрес')
d.mb.askyesno=lambda *a:False
form('Оплатить',['demo@example.org','СБП'])
assert not d.db['orders'] and d.stock(p)==3
passed('Отмена оплаты')
d.mb.askyesno=lambda *a:True
form('Оплатить',['demo@example.org','СБП'],'pay')
o=d.db['orders'][0]
assert o['key']=='TRAINING-001' and d.stock(p)==2
passed('Покупка и выдача первого ключа')
tab('Мои покупки')
select()
shot('orders')
form('Оставить отзыв',['5','Спасибо, всё работает'],'review')
assert d.db['users'][1]['rating']==5
passed('Пересчёт рейтинга')
card()
form('Оплатить',['demo@example.org','СБП'])
tab('Мои покупки')
select()
form('Открыть спор',['Код уже активирован'],'reason')
assert d.db['orders'][1]['status']=='dispute'
passed('Открытие спора по второму заказу')
login('seller')
tab('Продажи и споры')
select()
form('Ответить в споре',['Готов вернуть оплату'],'reply')
select()
shot('sales')
passed('Ответ продавца')
login('admin')
tab('Споры')
select()
shot('disputes')
press('Вернуть деньги')
assert d.db['orders'][1]['status']=='refunded' and d.db['users'][1]['balance']==0
passed('Возврат без начисления продавцу')
tab('Отчёты')
shot('reports')
form('Отчёт о продажах (CSV)',['2026-03-02','2026-03-01'])
assert not glob.glob(d.DIR+'/*.csv')
passed('Обратный диапазон дат')
form('Отчёт о продажах (CSV)',[])
press('Резервная копия')
with open(glob.glob(d.DIR+'/*.csv')[0],encoding='utf-8-sig') as f:
    rows=list(csv.reader(f,delimiter=';'))
    assert len(rows)==3 and rows[2][-1]=='refunded'
with zipfile.ZipFile(glob.glob(d.DIR+'/*.zip')[0]) as z:
    assert len(z.namelist())==4 and not z.testzip()
passed('Две строки CSV и четыре файла в ZIP')
login('buyer')
tab('Мои покупки')
select(False)
o['date']=(datetime.now()-timedelta(days=4)).isoformat()
press('Открыть спор')
d.load()
assert d.db['orders'][0]['status']=='completed' and d.db['users'][1]['balance']==490
passed('Просроченный спор, начисление 490 ₽ и повторная загрузка')
login('admin')
tab('Обмен данными')
d.filedialog.askdirectory=lambda **kw:d.DIR
press('Выгрузить все файлы')
shot('export')
folder=glob.glob(d.DIR+'/DigiMarket_*')[0]
assert len(os.listdir(folder))==5
passed('Выгрузка пяти файлов')
def choose(name):
    d.filedialog.askopenfilename=lambda **kw:name
choose('examples/error.csv')
press('Товары CSV')
assert 'Строка 3' in get(d.tk.Text).get('1.0','end')
shot('error')
passed('Отказ без частичной записи')
get(ttk.Checkbutton).invoke()
choose('examples/fix.csv')
press('Товары CSV')
shot('preview')
press('Отменить')
assert len(d.db['products'])==28
passed('Отмена предварительного просмотра')
press('Товары CSV')
press('Применить')
assert d.db['products'][-1]['price']==490.5 and len(d.db['products'])==29
passed('Запись после исправления')
choose(folder+'/database.json')
press('Полная копия JSON')
shot('restore')
press('Применить')
assert len(d.db['products'])==28 and len(glob.glob(d.DIR+'/before*'))==2
passed('Восстановление JSON и две страховочные копии')
if '--capture' in sys.argv:
    login('seller')
    tab('Продажи и споры')
    form('Вывести деньги',['90,50'],'withdraw')
r.destroy()
temp.cleanup()
