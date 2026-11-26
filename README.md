# Seguimiento de trámites académicos – prototipo (semana 6)

Proyecto integrador · Gerencia de Proyectos Informáticos · Curso 10SA.
Primera demostración: registro de solicitudes con requisitos (F1), cambio de estado con historial (F3),
consulta pública por código (F4) e ingreso por rol (F7, básico). Solo datos ficticios.

## Ejecutar
```
pip install -r requirements.txt
flask --app app init-db      # crea tramites.db con datos ficticios
flask --app app run
```
Abrir http://127.0.0.1:5000. Usuarios de prueba: `secretaria` y `direccion` (contraseña definida en CLAVE_DEMO, por defecto la de la demo).

## Pruebas
```
python -m pytest -v
```
