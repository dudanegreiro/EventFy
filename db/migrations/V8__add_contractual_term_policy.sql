ALTER TABLE public.reserva
    ADD COLUMN prazo_contratual_dias smallint,
    ADD COLUMN prazo_contratual_politica varchar(16);

UPDATE public.reserva
SET prazo_contratual_dias = 45,
    prazo_contratual_politica = 'pma-45d-v1';

ALTER TABLE public.reserva
    ALTER COLUMN prazo_contratual_dias SET DEFAULT 60,
    ALTER COLUMN prazo_contratual_politica SET DEFAULT 'pma-60d-v2',
    ALTER COLUMN prazo_contratual_dias SET NOT NULL,
    ALTER COLUMN prazo_contratual_politica SET NOT NULL;

ALTER TABLE public.reserva
    ADD CONSTRAINT reserva_prazo_contratual_dias_ck
        CHECK (prazo_contratual_dias IN (45, 60)),
    ADD CONSTRAINT reserva_prazo_contratual_politica_ck
        CHECK (
            (prazo_contratual_politica = 'pma-45d-v1' AND prazo_contratual_dias = 45)
            OR
            (prazo_contratual_politica = 'pma-60d-v2' AND prazo_contratual_dias = 60)
        );

CREATE OR REPLACE FUNCTION public.aplicar_prazo_contratual_reserva()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.prazo_contratual_dias IS NULL
       OR NEW.prazo_contratual_politica IS NULL THEN
        IF COALESCE(NEW.criado_em, now()) >=
           timestamptz '2026-12-02 00:00:00+00' THEN
            NEW.prazo_contratual_dias := 60;
            NEW.prazo_contratual_politica := 'pma-60d-v2';
        ELSE
            NEW.prazo_contratual_dias := 45;
            NEW.prazo_contratual_politica := 'pma-45d-v1';
        END IF;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER reserva_prazo_contratual_trg
BEFORE INSERT ON public.reserva
FOR EACH ROW
EXECUTE FUNCTION public.aplicar_prazo_contratual_reserva();
