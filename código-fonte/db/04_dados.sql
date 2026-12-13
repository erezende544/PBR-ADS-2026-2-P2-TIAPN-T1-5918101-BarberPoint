-- BarberPoint: dados de teste. TODOS SÃO FICTÍCIOS.
-- Ordem de execução: 03_ddl.sql, 04_dados.sql, 05_testes.sql.
-- Rodar uma vez. As senhas são texto de exemplo: nenhum login funciona.

INSERT INTO tb_forma_pagamento (nm_nome, cd_login_movimentacao) VALUES
  ('Pix', 'carga_inicial'), ('Cartão', 'carga_inicial'), ('Dinheiro', 'carga_inicial');

INSERT INTO tb_barbeiro (nm_nome, nr_telefone, cd_login_movimentacao) VALUES
  ('Carlos', '31900000001', 'carga_inicial'),
  ('Rafael', '31900000002', 'carga_inicial'),
  ('Diego',  '31900000003', 'carga_inicial');

INSERT INTO tb_cliente (nm_nome, nr_telefone, id_forma_pagamento, cd_login_movimentacao)
SELECT v.nome, v.tel, f.id, 'carga_inicial'
  FROM (VALUES
    ('Marcos Lima',    '31900000011', 'Pix'),
    ('João Pereira',   '31900000012', 'Dinheiro'),
    ('Pedro Alves',    '31900000013', 'Cartão'),
    ('Bruno Costa',    '31900000014', NULL),
    ('Ana Ribeiro',    '31900000015', 'Pix'),
    ('Tiago Nunes',    '31900000016', NULL),
    ('Léo Martins',    '31900000017', 'Dinheiro'),
    ('Rafaela Torres', '31900000018', 'Pix')
  ) AS v(nome, tel, forma)
  LEFT JOIN tb_forma_pagamento f ON f.nm_nome = v.forma;

INSERT INTO tb_usuario (ds_email, ds_senha_hash, ds_salt, dt_hr_validacao, id_barbeiro, cd_login_movimentacao)
SELECT lower(nm_nome) || '@example.com', 'hash_ficticio', 'salt_ficticio', '2026-11-02 10:00-03', id, 'carga_inicial'
  FROM tb_barbeiro;

INSERT INTO tb_usuario (ds_email, ds_senha_hash, ds_salt, dt_hr_validacao, id_cliente, cd_login_movimentacao)
SELECT v.email, 'hash_ficticio', 'salt_ficticio', v.validado::timestamptz, c.id, 'carga_inicial'
  FROM (VALUES
    ('marcos.lima@example.com', '31900000011', '2026-11-03 09:00-03'),
    ('ana.ribeiro@example.com', '31900000015', NULL)
  ) AS v(email, tel, validado)
  JOIN tb_cliente c ON c.nr_telefone = v.tel;

INSERT INTO tb_sessao (id_usuario, cd_token, dt_hr_expiracao, cd_login_movimentacao)
SELECT id, 'token-ficticio-carlos', now() + interval '8 hours', 'carga_inicial'
  FROM tb_usuario WHERE ds_email = 'carlos@example.com';

INSERT INTO tb_servico (nm_nome, vl_preco, nr_duracao_minutos, cd_login_movimentacao) VALUES
  ('Corte de cabelo', 40.00, 30, 'carga_inicial'),
  ('Barba',           30.00, 30, 'carga_inicial'),
  ('Lavagem',         20.00, 15, 'carga_inicial'),
  ('Tintura',         80.00, 60, 'carga_inicial');

INSERT INTO tb_barbeiro_servico (id_barbeiro, id_servico, cd_login_movimentacao)
SELECT b.id, s.id, 'carga_inicial'
  FROM tb_barbeiro b CROSS JOIN tb_servico s
 WHERE NOT (b.nm_nome = 'Diego' AND s.nm_nome = 'Tintura');

INSERT INTO tb_expediente (id_barbeiro, nr_dia_semana, hr_inicio, hr_fim, cd_login_movimentacao)
SELECT b.id, d, p.inicio, p.fim, 'carga_inicial'
  FROM tb_barbeiro b
 CROSS JOIN generate_series(1, 6) AS d
 CROSS JOIN (VALUES (time '09:00', time '12:00'), (time '13:00', time '18:00')) AS p(inicio, fim);

-- O fim é calculado pelo gatilho quando os serviços entram.
INSERT INTO tb_agendamento (cd_agendamento, id_cliente, id_barbeiro, id_forma_pagamento, dt_hr_inicio,
                            dc_situacao, nm_atendido, vl_troco_para, cd_login_movimentacao)
SELECT v.codigo, c.id, b.id, f.id, v.inicio::timestamptz, v.situacao, v.atendido, v.troco, 'carga_inicial'
  FROM (VALUES
    ('BP000001', '31900000011', 'Carlos', 'Dinheiro', '2026-12-07 09:00-03', 'CONCLUIDO',  NULL,            100.00),
    ('BP000002', '31900000012', 'Carlos', 'Pix',      '2026-12-07 10:30-03', 'CONCLUIDO',  NULL,            NULL),
    ('BP000003', '31900000013', 'Rafael', 'Cartão',   '2026-12-08 14:00-03', 'CONCLUIDO',  'Lucas Alves',   NULL),
    ('BP000004', '31900000014', 'Diego',  'Pix',      '2026-12-09 15:00-03', 'CONCLUIDO',  NULL,            NULL),
    ('BP000005', '31900000015', 'Carlos', 'Pix',      '2026-12-10 16:00-03', 'FALTOU',     NULL,            NULL),
    ('BP000006', '31900000016', 'Rafael', 'Cartão',   '2026-12-11 09:00-03', 'CANCELADO',  NULL,            NULL),
    ('BP000007', '31900000017', 'Diego',  'Dinheiro', '2026-12-11 10:00-03', 'RECUSADO',   NULL,            50.00),
    ('BP000008', '31900000018', 'Carlos', 'Pix',      '2026-12-14 09:00-03', 'CONFIRMADO', NULL,            NULL),
    ('BP000009', '31900000011', 'Carlos', 'Cartão',   '2026-12-14 10:30-03', 'PENDENTE',   'Davi Lima',     NULL),
    ('BP000010', '31900000012', 'Rafael', 'Dinheiro', '2026-12-15 13:00-03', 'PENDENTE',   NULL,            150.00)
  ) AS v(codigo, tel, barbeiro, forma, inicio, situacao, atendido, troco)
  JOIN tb_cliente c ON c.nr_telefone = v.tel
  JOIN tb_barbeiro b ON b.nm_nome = v.barbeiro
  JOIN tb_forma_pagamento f ON f.nm_nome = v.forma;

INSERT INTO tb_agendamento_servico (id_agendamento, id_servico, vl_preco_cobrado, nr_duracao_minutos, cd_login_movimentacao)
SELECT a.id, s.id, s.vl_preco, s.nr_duracao_minutos, 'carga_inicial'
  FROM (VALUES
    ('BP000001','Corte de cabelo'), ('BP000001','Barba'),
    ('BP000002','Corte de cabelo'),
    ('BP000003','Tintura'), ('BP000003','Lavagem'),
    ('BP000004','Barba'),
    ('BP000005','Corte de cabelo'),
    ('BP000006','Corte de cabelo'), ('BP000006','Lavagem'),
    ('BP000007','Lavagem'),
    ('BP000008','Corte de cabelo'), ('BP000008','Barba'), ('BP000008','Lavagem'),
    ('BP000009','Corte de cabelo'),
    ('BP000010','Tintura'), ('BP000010','Barba')
  ) AS v(codigo, servico)
  JOIN tb_agendamento a ON a.cd_agendamento = v.codigo
  JOIN tb_servico s ON s.nm_nome = v.servico;

-- O BP000002 foi marcado com Pix e pago com cartão; o BP000004 está só liberado.
INSERT INTO tb_pagamento (id_agendamento, id_forma_pagamento, dc_situacao, pc_taxa, dt_hr_pagamento, cd_login_movimentacao)
SELECT a.id, f.id, v.situacao, 20.00, v.pago::timestamptz, 'carga_inicial'
  FROM (VALUES
    ('BP000001', 'Dinheiro', 'PAGO',     '2026-12-07 10:05-03'),
    ('BP000002', 'Cartão',   'PAGO',     '2026-12-07 11:05-03'),
    ('BP000003', 'Cartão',   'PAGO',     '2026-12-08 15:20-03'),
    ('BP000004', NULL,       'LIBERADO', NULL)
  ) AS v(codigo, forma, situacao, pago)
  JOIN tb_agendamento a ON a.cd_agendamento = v.codigo
  LEFT JOIN tb_forma_pagamento f ON f.nm_nome = v.forma;

INSERT INTO tb_lista_espera (id_cliente, id_barbeiro, id_forma_pagamento, id_agendamento, dt_hr_desejada,
                             dc_situacao, nm_atendido, cd_login_movimentacao)
SELECT c.id, b.id, f.id, a.id, v.desejada::timestamptz, v.situacao, v.atendido, 'carga_inicial'
  FROM (VALUES
    ('31900000013', 'Carlos', 'Pix',    NULL,       '2026-12-14 09:00-03', 'AGUARDANDO', NULL),
    ('31900000011', 'Carlos', 'Cartão', 'BP000009', '2026-12-14 10:30-03', 'ATENDIDA',   'Davi Lima'),
    ('31900000016', 'Rafael', 'Pix',    NULL,       '2026-12-15 13:00-03', 'DESISTIU',   NULL)
  ) AS v(tel, barbeiro, forma, codigo, desejada, situacao, atendido)
  JOIN tb_cliente c ON c.nr_telefone = v.tel
  JOIN tb_barbeiro b ON b.nm_nome = v.barbeiro
  JOIN tb_forma_pagamento f ON f.nm_nome = v.forma
  LEFT JOIN tb_agendamento a ON a.cd_agendamento = v.codigo;

INSERT INTO tb_lista_espera_servico (id_lista_espera, id_servico, cd_login_movimentacao)
SELECT l.id, s.id, 'carga_inicial'
  FROM tb_lista_espera l CROSS JOIN tb_servico s
 WHERE s.nm_nome = 'Corte de cabelo';
