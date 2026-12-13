-- BarberPoint: testes das regras do banco.
-- Ordem de execução: 03_ddl.sql, 04_dados.sql, 05_testes.sql.
-- Sem erro = todos passaram. Qualquer erro é uma falha: o script para com "FALHOU: ..." ou,
-- quando o banco recusa algo que deveria aceitar, com a mensagem do próprio PostgreSQL.
-- Nada fica gravado (ROLLBACK no fim).
BEGIN;

CREATE FUNCTION pg_temp.recusa(teste text, erro text, comando text) RETURNS void
LANGUAGE plpgsql AS $$
BEGIN
    BEGIN
        EXECUTE comando;
    EXCEPTION WHEN OTHERS THEN
        IF SQLSTATE = erro THEN RETURN; END IF;
        RAISE EXCEPTION 'FALHOU: % (erro inesperado: %)', teste, SQLERRM;
    END;
    RAISE EXCEPTION 'FALHOU: % (o banco aceitou)', teste;
END $$;

-- Agendamento com um serviço, gravado como a aplicação faria: tudo na mesma transação.
CREATE FUNCTION pg_temp.agendar(codigo text, barbeiro text, inicio timestamptz, servico text DEFAULT 'Corte de cabelo')
RETURNS void LANGUAGE plpgsql AS $$
DECLARE novo bigint;
BEGIN
    INSERT INTO tb_agendamento (cd_agendamento, id_cliente, id_barbeiro, id_forma_pagamento, dt_hr_inicio)
    VALUES (codigo,
            (SELECT id FROM tb_cliente WHERE nr_telefone = '31900000018'),
            (SELECT id FROM tb_barbeiro WHERE nm_nome = barbeiro),
            (SELECT id FROM tb_forma_pagamento WHERE nm_nome = 'Pix'),
            inicio)
    RETURNING id INTO novo;
    INSERT INTO tb_agendamento_servico (id_agendamento, id_servico, vl_preco_cobrado, nr_duracao_minutos)
    SELECT novo, id, vl_preco, nr_duracao_minutos FROM tb_servico WHERE nm_nome = servico;
END $$;

DO $$
DECLARE minutos int; versao int; n int;
BEGIN
    SELECT extract(epoch FROM dt_hr_fim - dt_hr_inicio) / 60 INTO minutos
      FROM tb_agendamento WHERE cd_agendamento = 'BP000008';
    IF minutos <> 75 THEN RAISE EXCEPTION 'FALHOU: fim calculado (% min)', minutos; END IF;

    -- BP000008 vai das 09:00 às 10:15.
    PERFORM pg_temp.recusa('início dentro de outro atendimento', '23P01',
        $c$SELECT pg_temp.agendar('T0000001', 'Carlos', '2026-12-14 10:00-03')$c$);
    PERFORM pg_temp.recusa('serviço longo que invade o próximo', '23P01',
        $c$SELECT pg_temp.agendar('T0000002', 'Carlos', '2026-12-14 08:30-03', 'Tintura')$c$);
    PERFORM pg_temp.recusa('serviço acrescentado que invade o próximo', '23P01',
        $c$INSERT INTO tb_agendamento_servico (id_agendamento, id_servico, vl_preco_cobrado, nr_duracao_minutos)
           SELECT a.id, s.id, s.vl_preco, s.nr_duracao_minutos FROM tb_agendamento a, tb_servico s
            WHERE a.cd_agendamento = 'BP000008' AND s.nm_nome = 'Tintura'$c$);
    -- Encostar não é sobrepor; outro barbeiro pode no mesmo horário.
    PERFORM pg_temp.agendar('T0000003', 'Carlos', '2026-12-14 10:15-03', 'Lavagem');
    PERFORM pg_temp.agendar('T0000004', 'Diego',  '2026-12-14 09:00-03');

    PERFORM pg_temp.agendar('T0000005', 'Rafael', '2026-12-11 09:00-03');
    PERFORM pg_temp.recusa('reativar cancelado sobre horário já reocupado', '23P01',
        $c$UPDATE tb_agendamento SET dc_situacao = 'PENDENTE' WHERE cd_agendamento = 'BP000006'$c$);
    PERFORM pg_temp.agendar('T0000006', 'Diego',  '2026-12-11 10:00-03');
    PERFORM pg_temp.agendar('T0000007', 'Carlos', '2026-12-10 16:00-03');
    UPDATE tb_agendamento SET st_registro = 'EXCLUIDO' WHERE cd_agendamento = 'BP000009';
    PERFORM pg_temp.agendar('T0000008', 'Carlos', '2026-12-14 10:30-03');

    PERFORM pg_temp.recusa('telefone repetido', '23505',
        $c$INSERT INTO tb_cliente (nm_nome, nr_telefone) VALUES ('Outro', '31900000014')$c$);
    UPDATE tb_cliente SET st_registro = 'EXCLUIDO' WHERE nr_telefone = '31900000014';
    INSERT INTO tb_cliente (nm_nome, nr_telefone) VALUES ('Bruno de volta', '31900000014');
    SELECT count(*) INTO n FROM tb_cliente WHERE nr_telefone = '31900000014';
    IF n <> 2 THEN RAISE EXCEPTION 'FALHOU: recadastro de telefone'; END IF;

    PERFORM pg_temp.recusa('e-mail repetido com outra caixa', '23505',
        $c$INSERT INTO tb_usuario (ds_email, ds_senha_hash, ds_salt, id_cliente)
           VALUES ('Marcos.Lima@Example.com', 'x', 'x', (SELECT id FROM tb_cliente WHERE nr_telefone = '31900000012'))$c$);

    PERFORM pg_temp.recusa('usuário de cliente e barbeiro', '23514',
        $c$INSERT INTO tb_usuario (ds_email, ds_senha_hash, ds_salt, id_cliente, id_barbeiro)
           VALUES ('a@example.com', 'x', 'x', (SELECT min(id) FROM tb_cliente), (SELECT min(id) FROM tb_barbeiro))$c$);
    PERFORM pg_temp.recusa('usuário sem dono', '23514',
        $c$INSERT INTO tb_usuario (ds_email, ds_senha_hash, ds_salt) VALUES ('b@example.com', 'x', 'x')$c$);

    PERFORM pg_temp.recusa('pago sem forma de pagamento', '23514',
        $c$UPDATE tb_pagamento SET dc_situacao = 'PAGO', dt_hr_pagamento = now() WHERE dc_situacao = 'LIBERADO'$c$);
    PERFORM pg_temp.recusa('lista atendida sem agendamento', '23514',
        $c$UPDATE tb_lista_espera SET dc_situacao = 'ATENDIDA' WHERE dc_situacao = 'AGUARDANDO'$c$);
    PERFORM pg_temp.recusa('troco zero', '23514',
        $c$UPDATE tb_agendamento SET vl_troco_para = 0 WHERE cd_agendamento = 'BP000001'$c$);

    PERFORM pg_temp.agendar('T0000009', 'Rafael', '2026-12-16 09:00-03');
    INSERT INTO tb_agendamento_servico (id_agendamento, id_servico, vl_preco_cobrado, nr_duracao_minutos)
    SELECT a.id, s.id, s.vl_preco, s.nr_duracao_minutos FROM tb_agendamento a, tb_servico s
     WHERE a.cd_agendamento = 'T0000009' AND s.nm_nome IN ('Barba', 'Lavagem');
    SELECT count(*) INTO n FROM tb_agendamento
     WHERE cd_agendamento = 'T0000009' AND nr_versao = 0 AND dt_hr_fim = dt_hr_inicio + interval '75 minutes';
    IF n <> 1 THEN RAISE EXCEPTION 'FALHOU: agendamento novo com versão 0 e fim calculado'; END IF;
    UPDATE tb_agendamento SET dc_situacao = 'CONFIRMADO' WHERE cd_agendamento = 'T0000009';
    SELECT nr_versao INTO n FROM tb_agendamento WHERE cd_agendamento = 'T0000009';
    IF n <> 1 THEN RAISE EXCEPTION 'FALHOU: versão depois de confirmar'; END IF;

    SELECT nr_versao INTO versao FROM tb_servico WHERE nm_nome = 'Barba';
    UPDATE tb_servico SET vl_preco = 35 WHERE nm_nome = 'Barba';
    SELECT nr_versao INTO n FROM tb_servico WHERE nm_nome = 'Barba';
    IF n <> versao + 1 THEN RAISE EXCEPTION 'FALHOU: versão da auditoria'; END IF;

    -- A mudança de preço não altera o que já foi cobrado: BP000001 = 70, taxa 14, líquido 56.
    SELECT count(*) INTO n FROM vw_pagamento p JOIN tb_agendamento a ON a.id = p.id_agendamento
     WHERE a.cd_agendamento = 'BP000001' AND p.vl_bruto = 70 AND p.vl_taxa = 14 AND p.vl_liquido = 56;
    IF n <> 1 THEN RAISE EXCEPTION 'FALHOU: valores da VW_PAGAMENTO'; END IF;
END $$;

ROLLBACK;
