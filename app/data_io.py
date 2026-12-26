"""File operations. Import functions never overwrite their input."""
import csv,json
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from data_validator import validate_row,validate_json,check_database,require

FIELDS={'categories':['id','name'],
        'products':['id','seller_id','category_id','title','price','description'],
        'orders':['id','buyer_id','product_id','price','date','status']}

def export_json(db,path):
    check_database(db)
    obj=dict(source='DigiMarket',version=1,created=datetime.now().isoformat(timespec='seconds'),data=db)
    Path(path).write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')

def import_json(path):
    return validate_json(json.loads(Path(path).read_text(encoding='utf-8-sig'))).checked()

def export_csv(db,kind,path):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,FIELDS[kind],delimiter=';',extrasaction='ignore')
        w.writeheader()
        w.writerows(db[kind])

def import_csv(db,kind,path,fix=False):
    require(kind in ('products','categories'),'Заказы доступны только для выгрузки')
    result=deepcopy(db)
    old={x['id']:x for x in result[kind]}
    seen=set()
    changes=[]
    added=updated=0
    with open(path,encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f,delimiter=';',strict=True)
        require(reader.fieldnames==FIELDS[kind],'Ожидается заголовок '+';'.join(FIELDS[kind]))
        for row in reader:
            n=reader.line_num
            v=validate_row(row,kind,db,fix)
            require(v.ok,f'Строка {n}: '+', '.join(v.errors))
            changes.extend(f'Строка {n}, {s}' for s in v.changes)
            d=v.data
            i=d['id']
            require(i not in seen,f'Строка {n}: повтор id {i}')
            seen.add(i)
            if i in old:
                x=old[i]
                if kind=='products': require(x['seller_id']==d['seller_id'],f'Строка {n}: смена владельца запрещена')
                if any(x[k]!=z for k,z in d.items()):
                    x.update(d)
                    if kind=='products': x.update(status='moderation',reject_reason='')
                    updated+=1
            else:
                if kind=='products': d.update(status='moderation',reject_reason='',keys=[])
                result[kind].append(d)
                added+=1
    require(seen,'Нет строк данных')
    check_database(result)
    return result,[f'Добавлено: {added}. Изменено: {updated}. Исправлений: {len(changes)}.']+changes

def export_report_txt(db,path):
    orders=db['orders']
    total=sum(x['price'] for x in orders if x['status']=='completed')
    lines=['DigiMarket. Сводка',f"Товаров: {len(db['products'])}",f"Категорий: {len(db['categories'])}",
           f'Заказов: {len(orders)}',f'Завершённые продажи: {total:.2f} руб.']
    for state in ('paid','completed','dispute','refunded'):
        lines.append(f"{state}: {sum(o['status']==state for o in orders)}")
    lines+=['','Остатки по товарам']
    for p in db['products']:
        lines.append(f"{p['title']} — {sum(not k['is_sold'] for k in p['keys'])} шт.")
    Path(path).write_text('\n'.join(lines)+'\n',encoding='utf8')

def export_all(db,folder):
    folder=Path(folder)
    folder.mkdir(parents=True,exist_ok=True)
    export_json(db,folder/'database.json')
    for kind in FIELDS: export_csv(db,kind,folder/(kind+'.csv'))
    export_report_txt(db,folder/'report.txt')
