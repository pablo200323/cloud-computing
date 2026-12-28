CREATE TABLE usuarios (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    nombre text NOT NULL,
    email text NOT NULL UNIQUE,
    rol text NOT NULL
        CHECK (rol IN ('PARTICIPANTE', 'ORGANIZADOR', 'ADMINISTRADOR'))
);

CREATE TABLE actividades (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    organizador_id uuid NOT NULL REFERENCES usuarios (id),
    titulo text NOT NULL,
    descripcion text NOT NULL,
    categoria text NOT NULL,
    lugar text NOT NULL,
    inicio timestamptz NOT NULL,
    fin timestamptz NOT NULL,
    aforo integer NOT NULL CHECK (aforo > 0),
    apertura_inscripcion timestamptz NOT NULL,
    cierre_inscripcion timestamptz NOT NULL,
    estado text NOT NULL DEFAULT 'BORRADOR'
        CHECK (estado IN ('BORRADOR', 'PUBLICADA', 'CANCELADA')),
    CONSTRAINT fin_tras_inicio CHECK (fin > inicio),
    CONSTRAINT cierre_tras_apertura
        CHECK (cierre_inscripcion > apertura_inscripcion),
    -- Nobody can sign up once the activity has started
    CONSTRAINT cierre_antes_de_inicio
        CHECK (cierre_inscripcion <= inicio)
);
