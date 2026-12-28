CREATE TABLE retenciones (
    actividad_id uuid NOT NULL REFERENCES cupos,
    usuario_id uuid NOT NULL,
    expira_en timestamptz NOT NULL,
    -- One place per person, even if they send two requests at the same time
    PRIMARY KEY (actividad_id, usuario_id)
);

-- The clock looks for expired holds every few seconds
CREATE INDEX retenciones_expira_en ON retenciones (expira_en);
