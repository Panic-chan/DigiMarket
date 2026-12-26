from tempfile import TemporaryDirectory
from pathlib import Path
from copy import deepcopy
import data_io as io
import digimarket as d
import csv

def fixture(folder):
    d.DIR=str(folder)
    d.load()
    return deepcopy(d.db)

def run():
    with TemporaryDirectory() as tmp:
        base=Path(tmp)
        db=fixture(base)
        orig=deepcopy(db)
        f=base/'file'
        examples=Path(__file__).parent/'examples'
        def rejects(kind,path):
            try: io.import_csv(db,kind,path)
            except ValueError:return True
            return False
        io.export_json(db,f)
        assert io.import_json(f)==db
        print('01 JSON: полное совпадение')
        f.write_text('{',encoding='utf8')
        try: io.import_json(f)
        except ValueError: pass
        else: raise AssertionError
        print('02 Повреждённый JSON отклонён')
        for i,k in enumerate(['categories','products'],3):
            io.export_csv(db,k,f)
            assert io.import_csv(db,k,f)[0]==db
            print(f'{i:02} Повторный импорт {k} без изменений')
        new,_=io.import_csv(db,'categories',examples/'categories.csv')
        assert len(new['categories'])==5
        print('05 Добавление категории')
        f.write_text('id;name\n51;Учёба\n',encoding='utf8')
        new,_=io.import_csv(new,'categories',f)
        assert len(new['categories'])==5 and new['categories'][-1]['name']=='Учёба'
        print('06 Переименование по id')
        new,_=io.import_csv(db,'products',examples/'products.csv')
        assert len(new['products'])==28 and new['products'][-1]['keys']==[] and new['products'][-1]['status']=='moderation'
        print('07 Новый товар на модерации')
        row=(examples/'products.csv').read_text(encoding='utf8')
        f.write_text(row.replace('101;','1;'),encoding='utf8')
        new,_=io.import_csv(db,'products',f)
        assert new['products'][0]['keys']==db['products'][0]['keys'] and new['products'][0]['price']==490.5
        print('08 Обновление цены с сохранением ключей')
        f.write_text(row+row.splitlines(True)[1],encoding='utf8')
        assert rejects('products',f)
        print('09 Повтор id отклонён')
        assert rejects('products',examples/'error.csv') and db==orig
        print('10 Ошибка второй записи без изменения базы')
        assert rejects('products',examples/'fix.csv')
        new,info=io.import_csv(db,'products',examples/'fix.csv',True)
        assert new['products'][-1]['title']=='Pixel Garden' and len(info)==3
        print('11 Строгий отказ и два исправления')
        io.export_csv(db,'orders',f)
        assert f.read_text(encoding='utf-8-sig').strip().split(';')==io.FIELDS['orders'] and rejects('orders',f)
        print('12 Заказы доступны только для экспорта в CSV')
        io.export_report_txt(dict(db,orders=[dict(price=490,status='completed'),dict(price=490,status='refunded')]),f)
        assert '490.00 руб.' in f.read_text(encoding='utf8')
        print('13 TXT без возврата в сумме продаж')
        io.export_all(db,base/'all')
        assert {p.name for p in (base/'all').iterdir()}=={'database.json','products.csv','categories.csv','report.txt','orders.csv'} and db==orig
        print('14 Комплект из пяти файлов')
if __name__=='__main__':run()
