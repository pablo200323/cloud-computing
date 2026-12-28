CREATE TABLE inscripciones (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    actividad_id uuid NOT NULL REFERENCES cupos,
    usuario_id uuid NOT NULL,
    estado text NOT NULL DEFAULT 'CONFIRMADA'
        CHECK (estado IN ('CONFIRMADA', 'CANCELADA')),
    origen text NOT NULL,
    confirmada_en timestamptz NOT NULL DEFAULT now()
);

-- Cancelled ones stay, so the same person can sign up again
CREATE UNIQUE INDEX una_confirmada_por_persona
    ON inscripciones (actividad_id, usuario_id)
    WHERE estado = 'CONFIRMADA';

-- The sum is lower than the capacity while some places are on hold
ALTER TABLE cupos
    ADD COLUMN confirmadas integer NOT NULL DEFAULT 0
        CHECK (confirmadas >= 0),
    ADD CONSTRAINT confirmadas_dentro_del_aforo
        CHECK (confirmadas + plazas_libres <= aforo);
