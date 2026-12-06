from datetime import date
from test_workflow import items, document, line, confirm


def test_finished_outgoing_is_not_sale_and_is_idempotent(client):
    p,m,v=items(client)
    assert confirm(client,document(client,'inicial_prendas',[line(p,12,unit='unidad')])).status_code==200
    out=document(client,'salida_prendas',[line(p,2,unit='unidad')],notes='Donación autorizada DEMO')
    assert confirm(client,out).status_code==200
    assert confirm(client,out).status_code==409
    assert client.get('/api/products').json()[0]['stock']==10
    assert client.get('/api/sales').json()==[]
    report=client.get('/api/reports/movements?warehouse=terminados&direction=salida').json()
    assert float(report['total_quantity'])==2
    assert report['rows'][0]['kind']=='salida_prendas'
    kd=client.get(f'/api/reports/kardex?kind=producto&item_id={p}').json()
    assert float(kd['balance'])==10
    over=document(client,'salida_prendas',[line(p,11,unit='unidad')],notes='Baja por daño DEMO')
    assert confirm(client,over).status_code==409
    assert client.get('/api/products').json()[0]['stock']==10


def test_reports_dates_csv_and_drafts(client):
    p,m,v=items(client)
    document(client,'inicial_lana',[line(m,99)])  # borrador: no efecto ni reporte
    assert confirm(client,document(client,'compra_lana',[line(m,10)],party_id=v)).status_code==200
    data=client.get('/api/reports/movements?warehouse=insumos&direction=ingreso').json()
    assert len(data['rows'])==1 and float(data['total_quantity'])==10
    assert client.get('/api/reports/movements?warehouse=insumos&direction=ingreso&start=2025-02-02&end=2025-01-01').status_code==422
    assert client.get('/api/reports/movements?warehouse=insumos&direction=ingreso&end=2000-01-01').json()['rows']==[]
    export=client.get('/api/reports/movements?warehouse=insumos&direction=ingreso&format=csv')
    assert export.status_code==200 and 'compra_lana' in export.text


def test_roles_and_new_parameters_and_outgoing_reason(client):
    roles=client.get('/api/roles').json()
    assert 'usuarios' in roles['administrador'] and 'usuarios' not in roles['supervisor']
    for kind in ['unidad','fabricante','motivo_salida']:
        assert client.post('/api/catalogs',json={'kind':kind,'name':'Referencia DEMO '+kind}).status_code==201
    p,m,v=items(client)
    assert client.post('/api/documents',json={'request_key':'reason-test','kind':'salida_prendas','date':str(date.today()),'lines':[line(p,1,unit='unidad')],'notes':''}).status_code==422
    client.headers.pop('Authorization')
    assert client.get('/api/reports/movements?warehouse=insumos&direction=ingreso').status_code==401
    assert client.get('/api/roles').status_code==401
