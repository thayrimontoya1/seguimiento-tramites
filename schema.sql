-- Modelo básico de datos. Sin cédulas, nombres, teléfonos ni correos (RNF-01, D15).
DROP TABLE IF EXISTS historial;
DROP TABLE IF EXISTS solicitud;
DROP TABLE IF EXISTS requisito;
DROP TABLE IF EXISTS tipo_tramite;
DROP TABLE IF EXISTS usuario;

CREATE TABLE usuario (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  usuario TEXT UNIQUE NOT NULL,
  clave_hash TEXT NOT NULL,
  rol TEXT NOT NULL CHECK (rol IN ('secretaria','direccion'))
);
CREATE TABLE tipo_tramite (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nombre TEXT NOT NULL
);
CREATE TABLE requisito (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  tipo_id INTEGER NOT NULL REFERENCES tipo_tramite(id),
  descripcion TEXT NOT NULL,
  orden INTEGER NOT NULL
);
CREATE TABLE solicitud (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  codigo TEXT UNIQUE NOT NULL,
  tipo_id INTEGER NOT NULL REFERENCES tipo_tramite(id),
  fecha_recepcion TEXT NOT NULL,
  estado TEXT NOT NULL,
  actualizado TEXT NOT NULL
);
CREATE TABLE historial (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  solicitud_id INTEGER NOT NULL REFERENCES solicitud(id),
  estado TEXT NOT NULL,
  fecha_hora TEXT NOT NULL,
  usuario TEXT NOT NULL
);

-- Tipos de trámite y requisitos de prueba (pendientes de validar con la secretaría, S3)
INSERT INTO tipo_tramite(nombre) VALUES ('Certificado de matrícula'), ('Certificado de notas'), ('Solicitud de homologación');
INSERT INTO requisito(tipo_id, descripcion, orden) VALUES
 (1,'Solicitud dirigida a la dirección de carrera',1),(1,'Comprobante de matrícula vigente',2),
 (2,'Solicitud dirigida a la dirección de carrera',1),(2,'Récord académico impreso',2),(2,'Comprobante de pago de especie',3),
 (3,'Solicitud de homologación firmada',1),(3,'Programas analíticos de las asignaturas',2),(3,'Certificado de notas de la institución de origen',3),(3,'Copia del pensum',4);
