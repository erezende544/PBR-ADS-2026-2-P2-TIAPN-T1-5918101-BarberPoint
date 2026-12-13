# 7. Indicadores de desempenho

Os indicadores usam só dados que o modelo relacional guarda. As metas são uma proposta e precisam ser
validadas com a barbearia.

| Indicador | Objetivo | Fonte de dados | Fórmula | Meta proposta |
|---|---|---|---|---|
| Taxa de faltas | Medir quanto a agenda perde com quem não aparece | TB_AGENDAMENTO | faltas ÷ (concluídos + faltas) | até 10% |
| Cancelamentos e recusas | Acompanhar horários que não viraram atendimento | TB_AGENDAMENTO | (cancelados + recusados) ÷ total | até 15% |
| Aproveitamento da lista de espera | Ver se as vagas liberadas são reaproveitadas | TB_LISTA_ESPERA | atendidas ÷ total de entradas | 30% ou mais |
| Ocupação da agenda | Medir o uso do expediente nos últimos 7 dias | TB_AGENDAMENTO, TB_EXPEDIENTE | minutos atendidos ÷ minutos de expediente | 60% ou mais |
| Faturamento e ticket médio | Acompanhar a receita paga | VW_PAGAMENTO | soma e média do valor bruto pago | acompanhar mês a mês |

## Consultas

Rode no editor SQL do Supabase.

Taxa de faltas (%):

```sql
SELECT round(100.0 * count(*) FILTER (WHERE dc_situacao = 'FALTOU')
       / NULLIF(count(*) FILTER (WHERE dc_situacao IN ('CONCLUIDO', 'FALTOU')), 0), 1) AS taxa_faltas
  FROM tb_agendamento
 WHERE st_registro <> 'EXCLUIDO';
```

Cancelamentos e recusas (%):

```sql
SELECT round(100.0 * count(*) FILTER (WHERE dc_situacao IN ('CANCELADO', 'RECUSADO'))
       / NULLIF(count(*), 0), 1) AS taxa_cancelamento
  FROM tb_agendamento
 WHERE st_registro <> 'EXCLUIDO';
```

Aproveitamento da lista de espera (%):

```sql
SELECT round(100.0 * count(*) FILTER (WHERE dc_situacao = 'ATENDIDA')
       / NULLIF(count(*), 0), 1) AS aproveitamento
  FROM tb_lista_espera
 WHERE st_registro <> 'EXCLUIDO';
```

Ocupação da agenda nos últimos 7 dias (%):

```sql
WITH dias AS (
    SELECT d::date AS dia FROM generate_series(current_date - 7, current_date - 1, interval '1 day') AS d
), disponivel AS (
    SELECT sum(extract(epoch FROM e.hr_fim - e.hr_inicio) / 60) AS minutos
      FROM dias JOIN tb_expediente e ON e.nr_dia_semana = extract(isodow FROM dias.dia)
     WHERE e.st_registro = 'ATIVO'
), atendido AS (
    SELECT coalesce(sum(extract(epoch FROM dt_hr_fim - dt_hr_inicio) / 60), 0) AS minutos
      FROM tb_agendamento
     WHERE dc_situacao = 'CONCLUIDO' AND st_registro <> 'EXCLUIDO'
       AND (dt_hr_inicio AT TIME ZONE 'America/Sao_Paulo')::date BETWEEN current_date - 7 AND current_date - 1
)
SELECT round((100 * atendido.minutos / NULLIF(disponivel.minutos, 0))::numeric, 1) AS ocupacao
  FROM atendido, disponivel;
```

Faturamento e ticket médio:

```sql
SELECT coalesce(sum(vl_bruto), 0) AS faturamento, round(avg(vl_bruto), 2) AS ticket_medio
  FROM vw_pagamento
 WHERE dc_situacao = 'PAGO';
```

## 7.1. Gráficos dos indicadores

O sistema ainda não foi usado pela barbearia, então não há dados reais para os gráficos. O banco tem apenas
dados de teste, fictícios.
