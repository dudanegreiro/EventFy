ALTER TABLE public.evento
    DROP CONSTRAINT evento_periodo_ck;

ALTER TABLE public.evento
    ADD CONSTRAINT evento_periodo_ck CHECK (data_fim >= data_inicio);
