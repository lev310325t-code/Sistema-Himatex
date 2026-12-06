def test_structured_colors(client):
    maker = client.post('/api/catalogs', json={'kind':'fabricante','name':'Cruceña'}).json()['id']
    payload = {'kind':'color','name':'Negro','color_code':'8050','color_name':'Negro','manufacturer_id':maker,'color_hex':'#000000'}
    response = client.post('/api/catalogs', json=payload)
    assert response.status_code == 201, response.text
    item = response.json()
    assert item['color_code'] == '8050'
    assert client.post('/api/catalogs', json={**payload,'color_name':'Otro'}).status_code == 409
    assert client.post('/api/catalogs', json={**payload,'manufacturer_id':99999}).status_code == 422
    assert client.post('/api/materials', json={'code':'L001','name':'Lana','color':item['name'],'unit':'kg'}).status_code == 201
    updated = client.put('/api/catalogs/'+str(item['id']), json={**payload,'name':item['name'],'color_name':'Negro intenso'}).json()
    assert updated['name'] == item['name']
    assert updated['color_name'] == 'Negro intenso'
    assert client.put('/api/catalogs/'+str(item['id']), json={'kind':'color','name':item['name'],'active':False}).json()['color_code'] == '8050'
    assert client.get('/api/materials').json()[0]['color'] == item['name']


def test_legacy_color(client):
    old = client.post('/api/catalogs', json={'kind':'color','name':'Hortensia'}).json()
    assert old['color_code'] is None
    response = client.put('/api/catalogs/'+str(old['id']), json={'kind':'color','name':'Hortensia','color_code':'1835','color_name':'Hortensia'})
    assert response.status_code == 200
    assert response.json()['name'] == 'Hortensia'
