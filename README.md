# Barber Point

`Sistemas de Informação/Análise e Desenvolvimento de Sistemas`

`Trabalho Interdisciplinar: Aplicações para Processos de Negócios`

`2026/2`

O projeto BarberPoint tem como foco a análise e a otimização dos processos de negócio de uma barbearia do setor de cuidados pessoais masculinos (serviços de corte, barba, lavagem e tintura). A partir do mapeamento da operação atual (modelo AS-IS), foram identificados gargalos críticos, como a gestão manual de horários via telefone ou WhatsApp, a descentralização na comunicação de disponibilidade e a falta de controle financeiro integrado. Para solucionar esses entraves, propõe-se a transição para um fluxo automatizado (modelo TO-BE em notação BPMN), materializado em um sistema web desenvolvido com front-end em HTML, CSS e JavaScript, back-end em Python e banco de dados relacional PostgreSQL (Supabase).

Na prática, a plataforma centraliza a operação ao permitir que o cliente crie sua conta e agende escolhendo serviços, barbeiro, data, horário e forma de pagamento (com cálculo automático de total e troco), com código do agendamento, acompanhamento do status, cancelamento e lista de espera para horários ocupados. Na área restrita, os barbeiros autenticados gerenciam a agenda do dia, confirmam e concluem atendimentos, enviam lembretes pelo WhatsApp e reaproveitam vagas canceladas. O sistema também calcula o resumo financeiro diário (valor bruto, taxa de 20% do estabelecimento e saldo líquido do profissional).

## Integrantes

* Eduardo Rezende Machado
* Gabriel Silva Cardoso
* Heberth Augusto de Sousa
* Marcos Filipe Dutra de Oliveira
* Ramon Alves Teixeira

## Orientador

* Gleisson Albergaria Amaral

## Instruções de utilização

Requisitos: Python 3.9 ou mais novo e um banco PostgreSQL 15 ou mais novo (o projeto usa o Supabase).

1. No editor SQL do Supabase, rode os scripts de `código-fonte/db/`, na ordem numérica.
2. Em `código-fonte/`, copie `.env.example` para `.env` e preencha a conexão (**Session pooler**).
3. Ainda em `código-fonte/`:
   ```bash
   pip install -r requirements.txt
   python server.py
   ```
4. Abra http://localhost:8000.

Os detalhes estão no [README do código](código-fonte/README.md).

# Documentação

<ol>
<li><a href="documentação/1-Contexto.md">Documentação de Contexto</a></li>
<li><a href="documentação/2-Especificação.md">Especificação do Projeto</a></li>
<li><a href="documentação/3-Modelagem-Processos-Negócio.md">Modelagem dos Processos de Negócio</a></li>
<li><a href="documentação/4-Projeto-Solucao.md">Projeto da Solução</a></li>
<li><a href="documentação/5-Planejamento-Projeto.md">Planejamento do Projeto</a></li>
<li><a href="documentação/6-Interface-Sistema.md">Interface do Sistema</a></li>
<li><a href="documentação/7-Indicadores.md">Indicadores de desempenho</a></li>
<li><a href="documentação/8-Conclusão.md">Conclusão</a></li>
<li><a href="documentação/9-Referências.md">Referências</a></li>
</ol>

# Código

<ul><li><a href="código-fonte/README.md">Código Fonte</a></li></ul>

# Apresentação

<ul><li><a href="documentação/apresentação/README.md">Apresentação da solução</a></li></ul>


## Histórico de versões

* 0.2.0
    * Aplicação em PostgreSQL, com conta de cliente, novo visual e código separado em módulos.
* 0.1.1
    * CHANGE: Atualização das documentações. Código permaneceu inalterado.
* 0.1.0
    * Implementação da funcionalidade X pertencente ao processo P.
* 0.0.1
    * Trabalhando na modelagem do processo de negócio.
