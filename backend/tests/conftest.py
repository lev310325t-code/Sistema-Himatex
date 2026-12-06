import os
os.environ['SECRET_KEY'] = 'clave-de-prueba-aislada-de-mas-de-32-caracteres'
os.environ['DATABASE_URL'] = 'sqlite://'

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database import Base, get_db
from app.main import app
from app.auth import hasher
from app.models import User


@pytest.fixture
def client():
    engine = create_engine('sqlite://', connect_args={'check_same_thread': False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, expire_on_commit=False)
    with Session() as db:
        db.add(User(username='admin@gmail.com', password_hash=hasher.hash('Clave-Ab12!')))
        db.commit()

    def test_db():
        with Session() as db:
            yield db

    app.dependency_overrides[get_db] = test_db
    with TestClient(app) as c:
        login = c.post('/api/auth/login', json={'username': 'admin@gmail.com', 'password': 'Clave-Ab12!'})
        c.headers['Authorization'] = 'Bearer ' + login.json()['access_token']
        yield c
    app.dependency_overrides.clear()
    engine.dispose()
