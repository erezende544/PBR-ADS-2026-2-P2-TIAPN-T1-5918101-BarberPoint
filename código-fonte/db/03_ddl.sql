-- BarberPoint: estrutura do banco (PostgreSQL 15 ou mais novo; Supabase).
-- Ordem de execução: 03_ddl.sql, 04_dados.sql, 05_testes.sql.
-- Rodar uma vez, num banco sem as tabelas.

CREATE SCHEMA IF NOT EXISTS extensions;
CREATE EXTENSION IF NOT EXISTS btree_gist WITH SCHEMA extensions;

CREATE TABLE tb_forma_pagamento (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nm_nome     varchar(30) NOT NULL,
    cd_login_movimentacao  varchar(100),
    ip_movimentacao        varchar(45),
    ts_movimentacao        timestamptz NOT NULL DEFAULT now(),
    nr_versao              integer     NOT NULL DEFAULT 0,
    st_registro            varchar(10) NOT NULL DEFAULT 'ATIVO'
        CHECK (st_registro IN ('ATIVO','BLOQUEADO','INATIVO','EXCLUIDO')),
    ts_criacao             timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE tb_cliente (
    id                  bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nm_nome             varchar(120) NOT NULL,
    nr_telefone         varchar(20)  NOT NULL,
    id_forma_pagamento  bigint REFERENCES tb_forma_pagamento,
    cd_login_movimentacao  varchar(100),
    ip_movimentacao        varchar(45),
    ts_movimentacao        timestamptz NOT NULL DEFAULT now(),
    nr_versao              integer     NOT NULL DEFAULT 0,
    st_registro            varchar(10) NOT NULL DEFAULT 'ATIVO'
        CHECK (st_registro IN ('ATIVO','BLOQUEADO','INATIVO','EXCLUIDO')),
    ts_criacao             timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE tb_barbeiro (
    id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nm_nome      varchar(120) NOT NULL,
    nr_telefone  varchar(20)  NOT NULL,
    cd_login_movimentacao  varchar(100),
    ip_movimentacao        varchar(45),
    ts_movimentacao        timestamptz NOT NULL DEFAULT now(),
    nr_versao              integer     NOT NULL DEFAULT 0,
    st_registro            varchar(10) NOT NULL DEFAULT 'ATIVO'
        CHECK (st_registro IN ('ATIVO','BLOQUEADO','INATIVO','EXCLUIDO')),
    ts_criacao             timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE tb_usuario (
    id               bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ds_email         varchar(254) NOT NULL,
    ds_senha_hash    text NOT NULL,
    ds_salt          text NOT NULL,
    dt_hr_validacao  timestamptz,
    id_cliente       bigint REFERENCES tb_cliente,
    id_barbeiro      bigint REFERENCES tb_barbeiro,
    cd_login_movimentacao  varchar(100),
    ip_movimentacao        varchar(45),
    ts_movimentacao        timestamptz NOT NULL DEFAULT now(),
    nr_versao              integer     NOT NULL DEFAULT 0,
    st_registro            varchar(10) NOT NULL DEFAULT 'ATIVO'
        CHECK (st_registro IN ('ATIVO','BLOQUEADO','INATIVO','EXCLUIDO')),
    ts_criacao             timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_usuario_dono CHECK (num_nonnulls(id_cliente, id_barbeiro) = 1)
);

CREATE TABLE tb_sessao (
    id                bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_usuario        bigint NOT NULL REFERENCES tb_usuario ON DELETE CASCADE,
    cd_token          varchar(100) NOT NULL,
    dt_hr_expiracao   timestamptz  NOT NULL,
    cd_login_movimentacao  varchar(100),
    ip_movimentacao        varchar(45),
    ts_movimentacao        timestamptz NOT NULL DEFAULT now(),
    nr_versao              integer     NOT NULL DEFAULT 0,
    st_registro            varchar(10) NOT NULL DEFAULT 'ATIVO'
        CHECK (st_registro IN ('ATIVO','BLOQUEADO','INATIVO','EXCLUIDO')),
    ts_criacao             timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT uk_sessao_token UNIQUE (cd_token)
);

CREATE TABLE tb_servico (
    id                   bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nm_nome              varchar(60)   NOT NULL,
    vl_preco             numeric(10,2) NOT NULL,
    nr_duracao_minutos   integer       NOT NULL,
    cd_login_movimentacao  varchar(100),
    ip_movimentacao        varchar(45),
    ts_movimentacao        timestamptz NOT NULL DEFAULT now(),
    nr_versao              integer     NOT NULL DEFAULT 0,
    st_registro            varchar(10) NOT NULL DEFAULT 'ATIVO'
        CHECK (st_registro IN ('ATIVO','BLOQUEADO','INATIVO','EXCLUIDO')),
    ts_criacao             timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_servico_preco CHECK (vl_preco >= 0),
    CONSTRAINT ck_servico_duracao CHECK (nr_duracao_minutos > 0)
);

CREATE TABLE tb_barbeiro_servico (
    id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_barbeiro  bigint NOT NULL REFERENCES tb_barbeiro ON DELETE CASCADE,
    id_servico   bigint NOT NULL REFERENCES tb_servico,
    cd_login_movimentacao  varchar(100),
    ip_movimentacao        varchar(45),
    ts_movimentacao        timestamptz NOT NULL DEFAULT now(),
    nr_versao              integer     NOT NULL DEFAULT 0,
    st_registro            varchar(10) NOT NULL DEFAULT 'ATIVO'
        CHECK (st_registro IN ('ATIVO','BLOQUEADO','INATIVO','EXCLUIDO')),
    ts_criacao             timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT uk_barbeiro_servico UNIQUE (id_barbeiro, id_servico)
);

CREATE TABLE tb_expediente (
    id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_barbeiro    bigint   NOT NULL REFERENCES tb_barbeiro ON DELETE CASCADE,
    nr_dia_semana  smallint NOT NULL,   -- 1 = segunda ... 7 = domingo
    hr_inicio      time     NOT NULL,
    hr_fim         time     NOT NULL,
    cd_login_movimentacao  varchar(100),
    ip_movimentacao        varchar(45),
    ts_movimentacao        timestamptz NOT NULL DEFAULT now(),
    nr_versao              integer     NOT NULL DEFAULT 0,
    st_registro            varchar(10) NOT NULL DEFAULT 'ATIVO'
        CHECK (st_registro IN ('ATIVO','BLOQUEADO','INATIVO','EXCLUIDO')),
    ts_criacao             timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT uk_expediente UNIQUE (id_barbeiro, nr_dia_semana, hr_inicio),
    CONSTRAINT ck_expediente_dia CHECK (nr_dia_semana BETWEEN 1 AND 7),
    CONSTRAINT ck_expediente_horas CHECK (hr_fim > hr_inicio)
);

CREATE TABLE tb_agendamento (
    id                  bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    cd_agendamento      varchar(8)  NOT NULL,
    id_cliente          bigint      NOT NULL REFERENCES tb_cliente,
    id_barbeiro         bigint      NOT NULL REFERENCES tb_barbeiro,
    id_forma_pagamento  bigint      NOT NULL REFERENCES tb_forma_pagamento,
    dt_hr_inicio        timestamptz NOT NULL,
    dt_hr_fim           timestamptz NOT NULL,   -- calculado por gatilho
    dc_situacao         varchar(10) NOT NULL DEFAULT 'PENDENTE',
    nm_atendido         varchar(120),
    vl_troco_para       numeric(10,2),
    cd_login_movimentacao  varchar(100),
    ip_movimentacao        varchar(45),
    ts_movimentacao        timestamptz NOT NULL DEFAULT now(),
    nr_versao              integer     NOT NULL DEFAULT 0,
    st_registro            varchar(10) NOT NULL DEFAULT 'ATIVO'
        CHECK (st_registro IN ('ATIVO','BLOQUEADO','INATIVO','EXCLUIDO')),
    ts_criacao             timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_agendamento_situacao CHECK (dc_situacao IN
        ('PENDENTE','CONFIRMADO','CONCLUIDO','CANCELADO','RECUSADO','FALTOU')),
    CONSTRAINT ck_agendamento_periodo CHECK (dt_hr_fim >= dt_hr_inicio),
    CONSTRAINT ck_agendamento_troco CHECK (vl_troco_para > 0),
    CONSTRAINT ex_agendamento_horario EXCLUDE USING gist (
        id_barbeiro WITH =,
        tstzrange(dt_hr_inicio, dt_hr_fim) WITH &&
    ) WHERE (dc_situacao IN ('PENDENTE','CONFIRMADO','CONCLUIDO') AND st_registro <> 'EXCLUIDO')
);

CREATE TABLE tb_agendamento_servico (
    id                   bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_agendamento       bigint        NOT NULL REFERENCES tb_agendamento ON DELETE CASCADE,
    id_servico           bigint        NOT NULL REFERENCES tb_servico,
    vl_preco_cobrado     numeric(10,2) NOT NULL,   -- preço na data do agendamento
    nr_duracao_minutos   integer       NOT NULL,   -- duração na data do agendamento
    cd_login_movimentacao  varchar(100),
    ip_movimentacao        varchar(45),
    ts_movimentacao        timestamptz NOT NULL DEFAULT now(),
    nr_versao              integer     NOT NULL DEFAULT 0,
    st_registro            varchar(10) NOT NULL DEFAULT 'ATIVO'
        CHECK (st_registro IN ('ATIVO','BLOQUEADO','INATIVO','EXCLUIDO')),
    ts_criacao             timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT uk_agendamento_servico UNIQUE (id_agendamento, id_servico),
    CONSTRAINT ck_agendamento_servico_preco CHECK (vl_preco_cobrado >= 0),
    CONSTRAINT ck_agendamento_servico_duracao CHECK (nr_duracao_minutos > 0)
);

CREATE TABLE tb_pagamento (
    id                  bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_agendamento      bigint       NOT NULL REFERENCES tb_agendamento,
    id_forma_pagamento  bigint       REFERENCES tb_forma_pagamento,   -- a usada de fato
    dc_situacao         varchar(10)  NOT NULL DEFAULT 'LIBERADO',
    pc_taxa             numeric(5,2) NOT NULL,
    dt_hr_pagamento     timestamptz,
    cd_login_movimentacao  varchar(100),
    ip_movimentacao        varchar(45),
    ts_movimentacao        timestamptz NOT NULL DEFAULT now(),
    nr_versao              integer     NOT NULL DEFAULT 0,
    st_registro            varchar(10) NOT NULL DEFAULT 'ATIVO'
        CHECK (st_registro IN ('ATIVO','BLOQUEADO','INATIVO','EXCLUIDO')),
    ts_criacao             timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_pagamento_situacao CHECK (dc_situacao IN ('LIBERADO','PAGO')),
    CONSTRAINT ck_pagamento_pago CHECK (dc_situacao <> 'PAGO'
        OR (id_forma_pagamento IS NOT NULL AND dt_hr_pagamento IS NOT NULL)),
    CONSTRAINT ck_pagamento_taxa CHECK (pc_taxa BETWEEN 0 AND 100)
);

CREATE TABLE tb_lista_espera (
    id                  bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_cliente          bigint      NOT NULL REFERENCES tb_cliente,
    id_barbeiro         bigint      NOT NULL REFERENCES tb_barbeiro,
    id_forma_pagamento  bigint      NOT NULL REFERENCES tb_forma_pagamento,
    id_agendamento      bigint      REFERENCES tb_agendamento,
    dt_hr_desejada      timestamptz NOT NULL,
    dc_situacao         varchar(10) NOT NULL DEFAULT 'AGUARDANDO',
    nm_atendido         varchar(120),
    vl_troco_para       numeric(10,2),
    cd_login_movimentacao  varchar(100),
    ip_movimentacao        varchar(45),
    ts_movimentacao        timestamptz NOT NULL DEFAULT now(),
    nr_versao              integer     NOT NULL DEFAULT 0,
    st_registro            varchar(10) NOT NULL DEFAULT 'ATIVO'
        CHECK (st_registro IN ('ATIVO','BLOQUEADO','INATIVO','EXCLUIDO')),
    ts_criacao             timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_lista_situacao CHECK (dc_situacao IN ('AGUARDANDO','ATENDIDA','DESISTIU')),
    CONSTRAINT ck_lista_atendida CHECK ((dc_situacao = 'ATENDIDA') = (id_agendamento IS NOT NULL)),
    CONSTRAINT ck_lista_troco CHECK (vl_troco_para > 0)
);

CREATE TABLE tb_lista_espera_servico (
    id               bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_lista_espera  bigint NOT NULL REFERENCES tb_lista_espera ON DELETE CASCADE,
    id_servico       bigint NOT NULL REFERENCES tb_servico,
    cd_login_movimentacao  varchar(100),
    ip_movimentacao        varchar(45),
    ts_movimentacao        timestamptz NOT NULL DEFAULT now(),
    nr_versao              integer     NOT NULL DEFAULT 0,
    st_registro            varchar(10) NOT NULL DEFAULT 'ATIVO'
        CHECK (st_registro IN ('ATIVO','BLOQUEADO','INATIVO','EXCLUIDO')),
    ts_criacao             timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT uk_lista_espera_servico UNIQUE (id_lista_espera, id_servico)
);

-- Chaves únicas que ignoram registros excluídos (exclusão lógica).
CREATE UNIQUE INDEX uk_forma_pagamento_nome ON tb_forma_pagamento (nm_nome) WHERE st_registro <> 'EXCLUIDO';
CREATE UNIQUE INDEX uk_cliente_telefone ON tb_cliente (nr_telefone) WHERE st_registro <> 'EXCLUIDO';
CREATE UNIQUE INDEX uk_usuario_email ON tb_usuario (lower(ds_email)) WHERE st_registro <> 'EXCLUIDO';
CREATE UNIQUE INDEX uk_usuario_cliente ON tb_usuario (id_cliente) WHERE st_registro <> 'EXCLUIDO';
CREATE UNIQUE INDEX uk_usuario_barbeiro ON tb_usuario (id_barbeiro) WHERE st_registro <> 'EXCLUIDO';
CREATE UNIQUE INDEX uk_servico_nome ON tb_servico (nm_nome) WHERE st_registro <> 'EXCLUIDO';
CREATE UNIQUE INDEX uk_agendamento_codigo ON tb_agendamento (cd_agendamento) WHERE st_registro <> 'EXCLUIDO';
CREATE UNIQUE INDEX uk_pagamento_agendamento ON tb_pagamento (id_agendamento) WHERE st_registro <> 'EXCLUIDO';
CREATE UNIQUE INDEX uk_lista_agendamento ON tb_lista_espera (id_agendamento) WHERE st_registro <> 'EXCLUIDO';

CREATE INDEX ix_cliente_forma ON tb_cliente (id_forma_pagamento);
CREATE INDEX ix_sessao_usuario ON tb_sessao (id_usuario);
CREATE INDEX ix_barbeiro_servico_servico ON tb_barbeiro_servico (id_servico);
CREATE INDEX ix_agendamento_cliente ON tb_agendamento (id_cliente);
CREATE INDEX ix_agendamento_barbeiro_data ON tb_agendamento (id_barbeiro, dt_hr_inicio);
CREATE INDEX ix_agendamento_forma ON tb_agendamento (id_forma_pagamento);
CREATE INDEX ix_agendamento_servico_servico ON tb_agendamento_servico (id_servico);
CREATE INDEX ix_pagamento_forma ON tb_pagamento (id_forma_pagamento);
CREATE INDEX ix_lista_cliente ON tb_lista_espera (id_cliente);
CREATE INDEX ix_lista_barbeiro_data ON tb_lista_espera (id_barbeiro, dt_hr_desejada);
CREATE INDEX ix_lista_forma ON tb_lista_espera (id_forma_pagamento);
CREATE INDEX ix_lista_servico_servico ON tb_lista_espera_servico (id_servico);

CREATE FUNCTION fn_auditoria() RETURNS trigger
LANGUAGE plpgsql SET search_path = public, pg_temp AS $$
BEGIN
    -- O recálculo de dt_hr_fim vem de outro gatilho (profundidade 2) e não conta como alteração.
    IF TG_TABLE_NAME = 'tb_agendamento' AND pg_trigger_depth() > 1 THEN
        RETURN NEW;
    END IF;
    NEW.ts_criacao := OLD.ts_criacao;
    NEW.ts_movimentacao := now();
    NEW.nr_versao := OLD.nr_versao + 1;
    RETURN NEW;
END $$;

-- Fim do atendimento = início + soma das durações. O valor enviado pela aplicação é ignorado.
CREATE FUNCTION fn_agendamento_fim() RETURNS trigger
LANGUAGE plpgsql SET search_path = public, pg_temp AS $$
BEGIN
    NEW.dt_hr_fim := NEW.dt_hr_inicio + make_interval(mins => (
        SELECT COALESCE(SUM(nr_duracao_minutos), 0)::int
          FROM tb_agendamento_servico
         WHERE id_agendamento = NEW.id AND st_registro <> 'EXCLUIDO'));
    RETURN NEW;
END $$;

CREATE TRIGGER tg_agendamento_fim BEFORE INSERT OR UPDATE ON tb_agendamento
    FOR EACH ROW EXECUTE FUNCTION fn_agendamento_fim();

-- Mudou um serviço: regrava o agendamento, e o gatilho acima recalcula o fim.
CREATE FUNCTION fn_agendamento_servico_mudou() RETURNS trigger
LANGUAGE plpgsql SET search_path = public, pg_temp AS $$
BEGIN
    IF TG_OP <> 'INSERT' THEN
        UPDATE tb_agendamento SET dt_hr_fim = dt_hr_inicio WHERE id = OLD.id_agendamento;
    END IF;
    IF TG_OP <> 'DELETE' THEN
        UPDATE tb_agendamento SET dt_hr_fim = dt_hr_inicio WHERE id = NEW.id_agendamento;
    END IF;
    RETURN NULL;
END $$;

CREATE TRIGGER tg_agendamento_servico_fim AFTER INSERT OR UPDATE OR DELETE ON tb_agendamento_servico
    FOR EACH ROW EXECUTE FUNCTION fn_agendamento_servico_mudou();

CREATE TRIGGER tg_forma_pagamento_auditoria BEFORE UPDATE ON tb_forma_pagamento
    FOR EACH ROW EXECUTE FUNCTION fn_auditoria();
CREATE TRIGGER tg_cliente_auditoria BEFORE UPDATE ON tb_cliente
    FOR EACH ROW EXECUTE FUNCTION fn_auditoria();
CREATE TRIGGER tg_barbeiro_auditoria BEFORE UPDATE ON tb_barbeiro
    FOR EACH ROW EXECUTE FUNCTION fn_auditoria();
CREATE TRIGGER tg_usuario_auditoria BEFORE UPDATE ON tb_usuario
    FOR EACH ROW EXECUTE FUNCTION fn_auditoria();
CREATE TRIGGER tg_sessao_auditoria BEFORE UPDATE ON tb_sessao
    FOR EACH ROW EXECUTE FUNCTION fn_auditoria();
CREATE TRIGGER tg_servico_auditoria BEFORE UPDATE ON tb_servico
    FOR EACH ROW EXECUTE FUNCTION fn_auditoria();
CREATE TRIGGER tg_barbeiro_servico_auditoria BEFORE UPDATE ON tb_barbeiro_servico
    FOR EACH ROW EXECUTE FUNCTION fn_auditoria();
CREATE TRIGGER tg_expediente_auditoria BEFORE UPDATE ON tb_expediente
    FOR EACH ROW EXECUTE FUNCTION fn_auditoria();
CREATE TRIGGER tg_agendamento_auditoria BEFORE UPDATE ON tb_agendamento
    FOR EACH ROW EXECUTE FUNCTION fn_auditoria();
CREATE TRIGGER tg_agendamento_servico_auditoria BEFORE UPDATE ON tb_agendamento_servico
    FOR EACH ROW EXECUTE FUNCTION fn_auditoria();
CREATE TRIGGER tg_pagamento_auditoria BEFORE UPDATE ON tb_pagamento
    FOR EACH ROW EXECUTE FUNCTION fn_auditoria();
CREATE TRIGGER tg_lista_espera_auditoria BEFORE UPDATE ON tb_lista_espera
    FOR EACH ROW EXECUTE FUNCTION fn_auditoria();
CREATE TRIGGER tg_lista_espera_servico_auditoria BEFORE UPDATE ON tb_lista_espera_servico
    FOR EACH ROW EXECUTE FUNCTION fn_auditoria();

-- Supabase: com RLS e sem políticas, a API não lê nem grava nada.
ALTER TABLE tb_forma_pagamento ENABLE ROW LEVEL SECURITY;
ALTER TABLE tb_cliente ENABLE ROW LEVEL SECURITY;
ALTER TABLE tb_barbeiro ENABLE ROW LEVEL SECURITY;
ALTER TABLE tb_usuario ENABLE ROW LEVEL SECURITY;
ALTER TABLE tb_sessao ENABLE ROW LEVEL SECURITY;
ALTER TABLE tb_servico ENABLE ROW LEVEL SECURITY;
ALTER TABLE tb_barbeiro_servico ENABLE ROW LEVEL SECURITY;
ALTER TABLE tb_expediente ENABLE ROW LEVEL SECURITY;
ALTER TABLE tb_agendamento ENABLE ROW LEVEL SECURITY;
ALTER TABLE tb_agendamento_servico ENABLE ROW LEVEL SECURITY;
ALTER TABLE tb_pagamento ENABLE ROW LEVEL SECURITY;
ALTER TABLE tb_lista_espera ENABLE ROW LEVEL SECURITY;
ALTER TABLE tb_lista_espera_servico ENABLE ROW LEVEL SECURITY;


CREATE VIEW vw_pagamento WITH (security_invoker = true) AS
SELECT p.id,
       p.id_agendamento,
       p.id_forma_pagamento,
       p.dc_situacao,
       p.dt_hr_pagamento,
       b.vl_bruto,
       p.pc_taxa,
       round(b.vl_bruto * p.pc_taxa / 100, 2)             AS vl_taxa,
       b.vl_bruto - round(b.vl_bruto * p.pc_taxa / 100, 2) AS vl_liquido
  FROM tb_pagamento p
 CROSS JOIN LATERAL (
        SELECT COALESCE(SUM(s.vl_preco_cobrado), 0) AS vl_bruto
          FROM tb_agendamento_servico s
         WHERE s.id_agendamento = p.id_agendamento AND s.st_registro <> 'EXCLUIDO') b
 WHERE p.st_registro <> 'EXCLUIDO';
