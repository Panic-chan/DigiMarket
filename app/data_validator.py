"""Pure validators for the DigiMarket desktop application."""
from dataclasses import dataclass, field
from datetime import datetime
import math, re
from market.constants import TABLES, MIN_RATING, MAX_RATING

@dataclass
class ValidationResult:
    data: dict = field(default_factory=dict)
    errors: list = field(default_factory=list)
    changes: list = field(default_factory=list)

    @property
    def ok(self):
        return not self.errors

    def checked(self):
        if not self.ok:
            raise ValueError('\n'.join(self.errors))
        return self.data

def text(v):
    return isinstance(v,str) and bool(v.strip())

def number(v):
    return type(v) in (float,int) and math.isfinite(v)

def uid(v):
    return type(v) is int and v>0

def manual(title,description,price):
    r=ValidationResult()
    if not text(title): r.errors.append('Укажите название')
    if not text(description): r.errors.append('Укажите описание')
    s=str(price).strip().replace(',','.')
    if not re.fullmatch(r'[0-9]{1,10}(?:\.[0-9]{1,2})?',s) or float(s)<=0:
        r.errors.append('Цена должна быть положительной, до 10 цифр и двух знаков после запятой')
    if r.ok:
        r.data=dict(title=title.strip(),description=description.strip(),price=float(s))
    return r

def validate_row(row,kind,db,fix=False):
    r=ValidationResult(dict(row))
    d=r.data
    for k,v in row.items():
        if not isinstance(v,str):
            r.errors.append('Пропущено поле или нарушено число столбцов')
            return r
        s=v.strip() if fix else v
        if fix and k=='price':
            s=s.replace(',','.')
        if fix and k in ('title','name'):
            s=' '.join(s.split())
        if s!=v: r.changes.append(f'{k}: «{v}» → «{s}»')
        if not s.strip() or s!=s.strip(): r.errors.append(f'{k}: пустое поле или пробелы по краям')
        d[k]=s
    for k in (['id'] if kind=='categories' else ['id','seller_id','category_id']):
        if not re.fullmatch('[1-9][0-9]{0,17}',d.get(k,'')):
            r.errors.append(f'{k}: нужен положительный целый номер')
        else: d[k]=int(d[k])
    if kind=='products':
        if d.get('category_id') not in {x['id'] for x in db['categories']}: r.errors.append('Нет такой категории')
        if d.get('seller_id') not in {x['id'] for x in db['users'] if x['role']=='seller'}: r.errors.append('Нет такого продавца')
        if ',' in d.get('price',''): r.errors.append('В CSV нужна десятичная точка')
        m=manual(d.get('title'),d.get('description'),d.get('price'))
        r.errors.extend(m.errors)
        if m.ok: d.update(m.data)
    elif not text(d.get('name')): r.errors.append('Требуется название')
    return r

def require(test,msg):
    if not test: raise ValueError(msg)

def check_database(db):
    require(isinstance(db,dict),'Нужен объект данных')
    for name in TABLES:
        rows=db.get(name)
        require(isinstance(rows,list),f'{name}: нужен список')
        ids=set()
        for x in rows:
            require(isinstance(x,dict) and uid(x.get('id')) and x['id'] not in ids,f'{name}: неверный или повторный id')
            ids.add(x['id'])
    users={}
    logins=set()
    for u in db['users']:
        require(text(u['login']) and u['login'] not in logins and u['role'] in ('admin','seller','buyer'),'Ошибка учётной записи')
        require(type(u['is_blocked']) is bool and number(u['balance']) and u['balance']>=0 and number(u['rating']) and 0<=u['rating']<=MAX_RATING,'Ошибка профиля')
        for k,n in [('salt',32),('password_hash',64)]:
            require(re.fullmatch('[a-fA-F0-9]{%d}'%n,u[k]),'Неверный формат учётных данных')
        users[u['id']]=u['role']
        logins.add(u['login'])
    require(any(u['role']=='admin' and not u['is_blocked'] for u in db['users']),'Нет активного администратора')
    cats=set()
    for c in db['categories']:
        require(text(c['name']) and c['name'].strip().casefold() not in cats,'Пустая или повторная категория')
        cats.add(c['name'].strip().casefold())
    categories={c['id'] for c in db['categories']}
    sold=set()
    keys=set()
    for p in db['products']:
        require(uid(p['seller_id']) and users.get(p['seller_id'])=='seller' and uid(p['category_id']) and p['category_id'] in categories,'Ошибка связей товара')
        require(text(p['title']) and text(p['description']) and number(p['price']) and p['price']>0 and p['status'] in ('active','moderation','rejected') and isinstance(p['reject_reason'],str),'Неверные поля товара')
        require(isinstance(p['keys'],list),'Нужен список ключей')
        for k in p['keys']:
            require(text(k['value']) and k['value'] not in keys and type(k['is_sold']) is bool,'Ошибка или повтор ключа')
            keys.add(k['value'])
            if k['is_sold']: sold.add((p['id'],k['value']))
    for o in db['orders']:
        pair=(o['product_id'],o['key'])
        require(uid(o['buyer_id']) and users.get(o['buyer_id'])=='buyer' and uid(o['product_id']) and pair in sold,'Ошибка покупателя или выданного ключа')
        sold.remove(pair)
        require(number(o['price']) and o['price']>0 and o['status'] in ('paid','completed','dispute','refunded'),'Неверный заказ')
        require(datetime.fromisoformat(o['date']).tzinfo is None,'Ожидается местное время')
        v=o['review']
        if v is not None: require(uid(v['rating']) and MIN_RATING<=v['rating']<=MAX_RATING and isinstance(v['text'],str),'Ошибка отзыва')
        d=o['dispute']
        if d is None: require(o['status'] in ('paid','completed'),'Нет данных спора')
        else: require(text(d['reason']) and isinstance(d['answer'],str) and d['decision']=={'dispute':'','refunded':'refund','completed':'rejected'}[o['status']],'Ошибка спора')
    require(not sold,'Есть проданный ключ без заказа')

def validate_json(obj):
    r=ValidationResult()
    try:
        require(isinstance(obj,dict) and obj.get('source')=='DigiMarket' and type(obj.get('version')) is int and obj['version']==1,'Неверный источник или версия')
        datetime.fromisoformat(obj['created'])
        check_database(obj['data'])
        r.data=obj['data']
    except (TypeError,KeyError,ValueError,OverflowError,IndexError) as e:
        r.errors.append(f'Ошибка JSON: {e}')
    return r
