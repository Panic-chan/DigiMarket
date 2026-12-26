from test_io import fixture,TemporaryDirectory,deepcopy
from data_validator import manual,validate_row,validate_json

def run():
    with TemporaryDirectory() as folder:
        db=fixture(folder)
        for i,(name,desc,price,ok) in enumerate([
            ('Игра','ПК','490',True),('Игра','ПК','490,50',True),(' ','ПК','1',False),
            ('Игра','','1',False),('Игра','ПК','0',False),('Игра','ПК','-1',False),
            ('Игра','ПК','nan',False),('Игра','ПК','1.999',False)],1):
            result=manual(name,desc,price)
            assert result.ok==ok and (not ok or result.data['price']==float(price.replace(',','.')))
            print(f'M{i}',repr(name),repr(desc),price,'принято' if ok else 'отклонено')
        row=dict(id='101',title='Игра',description='ПК',price='490',seller_id='2',category_id='1')
        for i,(patch,ok) in enumerate([({},True),({'id':'0'},False),({'seller_id':'3'},False),
                ({'category_id':'999'},False),({'price':'4,5'},False),({'title':' Игра'},False),
                ({'description':''},False),({'id':'1.5'},False)],1):
            assert validate_row(row|patch,'products',db).ok==ok
            print(f'A{i}',patch,'принято' if ok else 'отклонено')
        for i,(key,val,expected) in enumerate([('title','  Pixel   Garden ','Pixel Garden'),('price','490,50',490.5),
                ('description',' ПК ','ПК'),('category_id',' 1 ',1),('title','   ',None),
                ('price','-4',None),('price','1,2,3',None),('seller_id','999',None)],1):
            src=row|{key:val}
            v=validate_row(src,'products',db,True)
            assert src[key]==val and (not v.ok if expected is None else v.ok and v.data[key]==expected and v.changes)
            print(f'F{i}',key,repr(val),'→',expected if v.ok else 'отклонено')
        obj=dict(source='DigiMarket',version=1,created='2026-01-01',data=db)
        assert validate_json(obj).ok
        print('J1 Корректная копия принята')
        for i,change in enumerate([lambda x:x.update(version=2),lambda x:x['data'].pop('orders'),
                lambda x:x['data'].update(products={}),lambda x:x['data']['users'][0].update(is_blocked=True),
                lambda x:x['data']['products'][0].update(category_id=999),
                lambda x:x['data']['products'][0]['keys'][0].update(is_sold=True),
                lambda x:x['data']['orders'].append(dict(id=1,product_id=1,key='X',buyer_id=3))],2):
            c=deepcopy(obj)
            change(c)
            v=validate_json(c)
            assert not v.ok
            print(f'J{i}',v.errors[0])
if __name__=='__main__':run()
