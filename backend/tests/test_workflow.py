from datetime import date
from uuid import uuid4


def items(c):
    for kind, name in [('categoria','Ruana'),('modelo','R01'),('color','Negro')]:
        assert c.post('/api/catalogs',json={'kind':kind,'name':name}).status_code==201
    p=c.post('/api/products',json={'sku':'R001','name':'Ruana doble cara','category':'Ruana','model':'R01','color':'Negro','price':'110'}).json()['id']
    m=c.post('/api/materials',json={'code':'L001','name':'Lana acrílica','color':'Negro','unit':'kg','minimum':'2','cost':0}).json()['id']
    vendor=c.post('/api/catalogs',json={'kind':'proveedor','name':'Proveedor de prueba'}).json()['id']
    return p,m,vendor


def document(c,kind,lines,**kw):
    payload={'request_key':str(uuid4()),'kind':kind,'date':str(date.today()),'lines':lines,**kw}
    r=c.post('/api/documents',json=payload)
    assert r.status_code==201,r.text
    return r.json()


def line(i,q,unit='kg',price='0'):
    return {'item_id':i,'quantity':str(q),'unit':unit,'price':price}


def confirm(c,d):
    return c.post(f"/api/documents/{d['id']}/confirm")


def recipe(c,p,m):
    r=c.put(f'/api/products/{p}/recipe',json={'confirmed':True,'lines':[{'material_id':m,'quantity':'0.7'}]})
    assert r.status_code==200,r.text


def order(c,p,q=12):
    r=c.post('/api/production',json={'product_id':p,'quantity':q,'responsible':'Taller'})
    assert r.status_code==201,r.text
    return r.json()


def test_full_cycle_partial_receipts_returns_and_dozen(client):
    c=client;p,m,v=items(c);recipe(c,p,m)
    purchase=document(c,'compra_lana',[line(m,10,price='40')],party_id=v)
    assert float(c.get('/api/materials').json()[0]['stock'])==0
    assert confirm(c,purchase).status_code==200
    o=order(c,p)
    assert float(c.get('/api/materials').json()[0]['stock'])==10
    issue=document(c,'salida_lana',[line(m,'8.4')],order_id=o['id'])
    assert confirm(c,issue).status_code==200
    assert confirm(c,issue).status_code==409
    first=document(c,'recepcion_produccion',[line(p,5,'unidad')],order_id=o['id'])
    assert confirm(c,first).status_code==200
    over=document(c,'recepcion_produccion',[line(p,8,'unidad')],order_id=o['id'])
    assert confirm(c,over).status_code==409
    assert c.get('/api/products').json()[0]['stock']==5
    second=document(c,'recepcion_produccion',[line(p,7,'unidad')],order_id=o['id'])
    assert confirm(c,second).status_code==200
    returned=document(c,'devolucion_lana',[line(m,'.4')],order_id=o['id'])
    assert confirm(c,returned).status_code==200
    assert c.post(f"/api/production/{o['id']}/close",json={'reason':'Producción completa; devolución conciliada.'}).status_code==200
    detail=c.get(f"/api/production/{o['id']}/consumption").json()
    assert float(detail['materials'][0]['net_delivered'])==8
    sale=document(c,'venta',[line(p,1,'docena','1200')])
    assert confirm(c,sale).status_code==200
    assert c.get('/api/products').json()[0]['stock']==0
    assert float(c.get('/api/materials').json()[0]['stock'])==2
    assert c.get('/api/sales').json()[0]['quantity']==12
    report=c.get(f'/api/reports/kardex?kind=material&item_id={m}').json()
    assert float(report['balance'])==2
    assert float(report['rows'][0]['incoming'])==10
    pdf=c.get(f'/api/documents/{sale["id"]}/pdf')
    assert pdf.content.startswith(b'%PDF')
    assert c.get(f'/api/reports/kardex.pdf?kind=material&item_id={m}').content.startswith(b'%PDF')


def test_atomic_multi_line_shortage(client):
    c=client;p,m,v=items(c);recipe(c,p,m);o=order(c,p,2)
    d=document(c,'salida_lana',[line(m,'1.4')],order_id=o['id'])
    assert confirm(c,d).status_code==409
    assert c.get('/api/documents').json()[0]['status']=='borrador'
    assert c.get('/api/inventory/movements').json()==[]
    assert c.get('/api/production').json()[0]['status']=='pendiente'


def test_draft_resume_edit_and_idempotency(client):
    c=client;p,m,v=items(c)
    d=document(c,'compra_lana',[line(m,10)],party_id=v)
    payload={k:d[k] for k in ['request_key','kind','date','reference','notes','party_id','order_id','lines']}
    assert c.post('/api/documents',json=payload).json()['id']==d['id']
    payload['lines'][0]['quantity']='12'
    assert c.put(f'/api/documents/{d["id"]}',json=payload).status_code==200
    assert float(c.get('/api/materials').json()[0]['stock'])==0
    assert confirm(c,d).status_code==200
    assert float(c.get('/api/materials').json()[0]['stock'])==12
    assert c.put(f'/api/documents/{d["id"]}',json=payload).status_code==409
    assert c.post(f'/api/documents/{d["id"]}/discard').status_code==409


def test_draft_discard_no_inventory_effect(client):
    c=client;p,m,v=items(c);d=document(c,'compra_lana',[line(m,10)],party_id=v)
    assert c.post(f'/api/documents/{d["id"]}/discard').status_code==200
    assert confirm(c,d).status_code==409
    assert float(c.get('/api/materials').json()[0]['stock'])==0


def test_invalid_units_prices_and_duplicates(client):
    c=client;p,m,v=items(c)
    for lines in [[line(p,'1.5','unidad')],[line(p,1,'kg')],[line(p,1,'unidad','-1')],[line(p,1,'unidad'),line(p,2,'unidad')]]:
        r=c.post('/api/documents',json={'request_key':str(uuid4()),'kind':'venta','date':str(date.today()),'lines':lines})
        assert r.status_code==422,r.text
    assert c.post('/api/materials',json={'code':'L001','name':'Otra','color':'Gris','unit':'kg','cost':0}).status_code==409


def test_unvalidated_recipe_and_over_return(client):
    c=client;p,m,v=items(c)
    assert c.post('/api/production',json={'product_id':p,'quantity':2,'responsible':'Taller'}).status_code==409
    recipe(c,p,m);o=order(c,p,2)
    ret=document(c,'devolucion_lana',[line(m,1)],order_id=o['id'])
    assert confirm(c,ret).status_code==409


def test_role_authorization_and_disabled_session(client):
    c=client;p,m,v=items(c)
    u=c.post('/api/users',json={'username':'supervisor@gmail.com','password':'Clave-Ab12!','role':'supervisor'}).json()
    admin_token=c.headers['Authorization']
    token=c.post('/api/auth/login',json={'username':'supervisor@gmail.com','password':'Clave-Ab12!'}).json()['access_token']
    c.headers['Authorization']='Bearer '+token
    assert c.get('/api/users').status_code==403
    assert c.post('/api/users',json={'username':'otro@gmail.com','password':'Clave-Ab12!','role':'supervisor'}).status_code==403
    assert c.post('/api/catalogs',json={'kind':'cliente','name':'Cliente nuevo'}).status_code==201
    assert c.get('/api/audit').status_code==200
    c.headers['Authorization']=admin_token
    assert c.put(f'/api/users/{u["id"]}/access',json={'role':'supervisor','active':False}).status_code==200
    c.headers['Authorization']='Bearer '+token
    assert c.get('/api/products').status_code==401


def test_snapshot_and_substitution_authorization(client):
    c=client;p,m,v=items(c);recipe(c,p,m);o=order(c,p,2)
    c.put(f'/api/products/{p}/recipe',json={'confirmed':True,'lines':[{'material_id':m,'quantity':'0.8'}]})
    assert c.get('/api/production').json()[0]['recipe_snapshot'][0]['quantity']=='1.4000'
    d=document(c,'compra_lana',[line(m,10)],party_id=v);confirm(c,d)
    changed=document(c,'salida_lana',[line(m,'1.5')],order_id=o['id'])
    assert confirm(c,changed).status_code==422
    payload={k:changed[k] for k in ['request_key','kind','date','reference','notes','party_id','order_id','lines']};payload['notes']='Ajuste autorizado por supervisión.'
    assert c.put(f'/api/documents/{changed["id"]}',json=payload).status_code==200
    assert confirm(c,changed).status_code==200


def test_permissions_password_and_no_fabricated_forecast(client):
    c=client;items(c)
    assert c.post('/api/users',json={'username':'usuario@gmail.com','password':'abcdefghijkl','role':'supervisor'}).status_code==422
    assert c.get('/api/planning').json()['rows'][0]['forecast'] is None
    assert c.post('/api/inventory/receipts',json={}).status_code==404
    assert c.get('/api/sales/export').status_code==200
    assert c.get('/api/audit').json()


def test_fifo_cost_layers_and_return(client):
    c=client;p,m,v=items(c);recipe(c,p,m)
    for qty,cost in [(10,'10'),(5,'12')]:
        assert confirm(c,document(c,'compra_lana',[line(m,qty,price=cost)],party_id=v)).status_code==200
    o=order(c,p,10)
    d=document(c,'salida_lana',[line(m,12)],order_id=o['id'],notes='Cantidad revisada por supervisor.')
    assert confirm(c,d).status_code==200
    value=c.get(f'/api/reports/wool-valued?item_id={m}').json()
    assert float(value['rows'][-1]['movement_value'])==124
    assert float(value['balance_value'])==36
    assert confirm(c,document(c,'devolucion_lana',[line(m,1)],order_id=o['id'])).status_code==200
    value=c.get(f'/api/reports/wool-valued?item_id={m}').json()
    assert float(value['balance_value'])==48
    assert c.get(f'/api/reports/wool-valued.pdf?item_id={m}').content.startswith(b'%PDF')


def test_purchase_multiple_materials(client):
    c=client;p,m,v=items(c)
    second=c.post('/api/materials',json={'code':'L002','name':'Lana gris','color':'Gris','unit':'kg','cost':0}).json()['id']
    d=document(c,'compra_lana',[line(m,10),line(second,8)],party_id=v)
    assert confirm(c,d).status_code==200
    assert [float(x['stock']) for x in c.get('/api/materials').json()]==[10,8]
    recipe(c,p,m);o=order(c,p,10)
    issue=document(c,'salida_lana',[line(m,5),line(second,9)],order_id=o['id'],notes='Cambio autorizado de materiales.')
    assert confirm(c,issue).status_code==409
    assert [float(x['stock']) for x in c.get('/api/materials').json()]==[10,8]


def test_missing_cost_blocks_valuation_not_physical_kardex(client):
    c=client;p,m,v=items(c)
    assert confirm(c,document(c,'compra_lana',[line(m,10)],party_id=v)).status_code==200
    assert c.get(f'/api/reports/wool-valued?item_id={m}').status_code==409
    assert c.get(f'/api/reports/kardex?kind=material&item_id={m}').status_code==200


def test_new_security_policy(client):
    c=client
    for i,password in enumerate(['Aa1!bcde','Aa1!bcdefghi']):
        r=c.post('/api/users',json={'username':f'usuario{i}@gmail.com','password':password,'role':'supervisor'})
        assert r.status_code==201,r.text
    for password in ['Aa1!bcd','Aa1!bcdefghij','abcdefgh','ABCDEFGH','Abcdefgh','Aa123456','Aa1! bcde']:
        assert c.post('/api/users',json={'username':'otro@gmail.com','password':password,'role':'supervisor'}).status_code==422
    assert c.post('/api/users',json={'username':'otro@empresa.bo','password':'Aa1!bcde','role':'supervisor'}).status_code==422
    assert c.post('/api/users',json={'username':'otro@gmail.com','password':'Aa1!bcde','role':'ventas'}).status_code==422
