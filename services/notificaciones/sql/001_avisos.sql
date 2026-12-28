CREATE TABLE avisos (
    -- The id of the event, so a repeated one can't be saved twice
    id uuid PRIMARY KEY,
    usuario_id uuid NOT NULL,
    actividad_id uuid NOT NULL,
    tipo text NOT NULL,
    mensaje text NOT NULL,
    fecha timestamptz NOT NULL
);

CREATE INDEX avisos_de_un_usuario ON avisos (usuario_id, fecha DESC);
