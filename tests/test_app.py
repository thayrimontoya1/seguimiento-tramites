import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pytest
from werkzeug.security import generate_password_hash
import app as m


@pytest.fixture
def client():
    fd, path = tempfile.mkstemp()
    m.app.config.update(TESTING=True, DB_PATH=path)
    with m.app.app_context():
        m.init_db()
        db = m.get_db()
        db.execute("INSERT INTO usuario(usuario,clave_hash,rol) VALUES ('sec',?, 'secretaria')", (generate_password_hash('x'),))
        db.execute("INSERT INTO usuario(usuario,clave_hash,rol) VALUES ('dir',?, 'direccion')", (generate_password_hash('x'),))
        db.commit()
    yield m.app.test_client()
    os.close(fd); os.remove(path)


def login(c, u):
    return c.post('/login', data={'usuario': u, 'clave': 'x'})


def registrar(c, tipo=1, reqs=(1, 2)):
    return c.post('/registrar', data={'tipo_id': tipo, 'fecha': '2026-11-24', 'req': list(reqs), 'accion': 'guardar'},
                  follow_redirects=True)


def test_registro_genera_codigo_y_estado_recibida(client):  # RF-01
    login(client, 'sec')
    r = registrar(client)
    assert 'Código de consulta' in r.get_data(as_text=True)
    with m.app.app_context():
        s = m.get_db().execute('SELECT * FROM solicitud').fetchone()
    assert len(s['codigo']) == 6 and s['estado'] == 'Recibida'


def test_registro_rechaza_requisitos_incompletos(client):  # RF-02
    login(client, 'sec')
    r = registrar(client, reqs=(1,))
    assert 'Faltan requisitos' in r.get_data(as_text=True)


def test_consulta_publica_por_codigo(client):  # RF-04
    login(client, 'sec'); registrar(client)
    with m.app.app_context():
        cod = m.get_db().execute('SELECT codigo FROM solicitud').fetchone()[0]
    client.get('/salir')
    r = client.post('/consulta', data={'codigo': cod}).get_data(as_text=True)
    assert 'Recibida' in r and cod in r


def test_codigo_inexistente_no_revela_datos(client):  # RF-04 / RNF-03
    r = client.post('/consulta', data={'codigo': 'ZZZZZZ'}).get_data(as_text=True)
    assert 'No se encontró' in r


def test_sin_sesion_no_registra(client):  # RF-08
    r = client.get('/registrar')
    assert r.status_code == 302 and '/login' in r.headers['Location']


def test_secretaria_no_saca_de_firma(client):  # RF-05 roles
    login(client, 'sec'); registrar(client)
    for _ in range(2):
        client.post('/estado/1')
    r = client.post('/estado/1', follow_redirects=True).get_data(as_text=True)
    assert 'no puede realizar' in r
    client.get('/salir'); login(client, 'dir')
    r = client.post('/estado/1', follow_redirects=True).get_data(as_text=True)
    assert 'Lista' in r
