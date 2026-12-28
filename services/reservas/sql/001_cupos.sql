CREATE TABLE cupos (
    actividad_id uuid PRIMARY KEY,
    organizador_id uuid NOT NULL,
    titulo text NOT NULL,
    aforo integer NOT NULL CHECK (aforo > 0),
    plazas_libres integer NOT NULL,
    inicio timestamptz NOT NULL,
    apertura_inscripcion timestamptz NOT NULL,
    cierre_inscripcion timestamptz NOT NULL,
    -- Last defence against overbooking
    CONSTRAINT plazas_dentro_del_aforo
        CHECK (plazas_libres BETWEEN 0 AND aforo)
);
