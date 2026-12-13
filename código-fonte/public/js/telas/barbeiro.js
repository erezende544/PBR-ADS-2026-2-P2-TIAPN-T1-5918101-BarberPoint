// Agenda do barbeiro: números do dia, atendimentos e lista de espera.
import { S } from "../estado.js";
import { FORMAS } from "../config.js";
import {
  DIAS,
  HOJE,
  aberto,
  dataCurta,
  esc,
  nomesDosServicos,
  reais,
} from "../formato.js";
import { telefone, digitos } from "../telefone.js";
import {
  botaoDia,
  cabecalho,
  chip,
  etiqueta,
  mensagem,
  moldura,
  proximo,
} from "../componentes.js";
import { troco } from "./cliente.js";

const AGENDA_VAZIA = {
  agendamentos: [],
  espera: [],
  ocupados: 0,
  livres: 0,
  resumo: { bruto: 0, taxa: 0, liquido: 0, taxa_percentual: 0.2 },
};

const whatsapp = (numero, texto) =>
  `https://wa.me/55${digitos(numero)}?text=${encodeURIComponent(texto)}`;

const botaoAcao = (codigo, acao, texto, principal) =>
  `<button class="${principal ? "p" : "b"} s" onclick="A.act('${codigo}','${acao}')">${texto}</button>`;

const numero = (valor, rotulo, classe) =>
  `<div class="stat ${classe || ""}"><b>${valor}</b><span>${rotulo}</span></div>`;

function botoes(a) {
  let h = "";
  if (a.status == "pendente")
    h +=
      botaoAcao(a.codigo, "recusar", "Recusar") +
      botaoAcao(a.codigo, "confirmar", "Confirmar", true);
  if (a.status == "confirmado")
    h +=
      botaoAcao(a.codigo, "faltou", "Faltou") +
      botaoAcao(a.codigo, "cancelar", "Cancelar") +
      botaoAcao(a.codigo, "concluir", "Concluir e liberar pagamento", true);
  if (a.pagamento == "liberado") {
    const opcoes = FORMAS.map(
      (f) =>
        `<option ${(S.fp[a.codigo] || a.forma) == f ? "selected" : ""}>${f}</option>`,
    );
    h += `<select aria-label="Forma usada no pagamento" onchange="A.fp('${a.codigo}',this.value)">${opcoes.join("")}</select><button class="p s" onclick="A.act('${a.codigo}','pagar',S.fp['${a.codigo}'])">Registrar pagamento</button>`;
  }
  return h;
}

function linhaDoAtendimento(a) {
  const lembrete = `Olá ${a.cliente}! Lembrando do seu horário na Barber Point: ${dataCurta(a.data)} às ${a.hora}.`;
  const lembrar = ["pendente", "confirmado"].includes(a.status)
    ? `<a class="b s" href="${whatsapp(a.telefone, lembrete)}" target="_blank" rel="noopener">Lembrar no WhatsApp</a>`
    : "";
  const para = a.atendido ? ` · para ${esc(a.atendido)}` : "";
  return `<li class="row"><time>${a.hora}</time><div class="main"><b>${nomesDosServicos(a)}</b><span>${esc(a.cliente)}${para} · ${telefone(a.telefone)}</span><span>${reais(a.total)} · ${a.forma}${troco(a)} · pagamento: ${a.pagamento}</span></div>${etiqueta(a.status)}
<div class="ch">${botoes(a)}
${lembrar}</div></li>`;
}

function linhaDaEspera(w) {
  const chamada = `Olá ${w.cliente}! Vagou o horário de ${dataCurta(w.data)} às ${w.hora} na Barber Point. Quer confirmar?`;
  const reservar = w.livre
    ? `<button class="p s" onclick="A.take('${w.id}')">Reservar para ele(a)</button>`
    : "";
  return `<li class="row"><time>${w.hora}</time><div class="main"><b>${nomesDosServicos(w)}</b><span>${esc(w.cliente)} · ${telefone(w.telefone)}</span></div>${etiqueta(w.livre ? "vaga livre" : "ocupado", w.livre ? "Vaga livre" : "Ocupado")}
<div class="ch">${reservar}<a class="b s" href="${whatsapp(w.telefone, chamada)}" target="_blank" rel="noopener">Chamar no WhatsApp</a></div></li>`;
}

export function telaBarbeiro() {
  const agenda = S.agenda || AGENDA_VAZIA;
  const rs = agenda.resumo;
  const dia = new Date(S.bd + "T12:00").toLocaleDateString("pt-BR", {
    weekday: "long",
    day: "numeric",
    month: "long",
  });
  const dias = DIAS.map((d) =>
    chip(S.bd == d, `A.set('bd','${d}')`, botaoDia(d)),
  );
  const numeros = [
    numero(agenda.ocupados, "atendimentos"),
    numero(agenda.livres, "horários livres"),
    numero(reais(rs.bruto), "recebido (bruto)"),
    numero(
      reais(rs.taxa),
      `taxa da barbearia (${Math.round(rs.taxa_percentual * 100)}%)`,
    ),
    numero(reais(rs.liquido), "a receber (líquido)", "dest"),
  ];
  let h =
    cabecalho(
      dia.charAt(0).toUpperCase() + dia.slice(1),
      "Atendimentos do dia.",
    ) +
    mensagem() +
    `<div class="dt">${dias.join("")}</div>
<div class="stats">${numeros.join("")}</div>`;
  h += agenda.agendamentos.length
    ? `<ul class="list">${agenda.agendamentos.map(linhaDoAtendimento).join("")}</ul>`
    : '<p class="m">Sem agendamentos neste dia.</p>';
  if (agenda.espera.length)
    h += `<h2>Lista de espera</h2><ul class="list">${agenda.espera.map(linhaDaEspera).join("")}</ul>`;
  const destaque = proximo(
    S.bd == HOJE ? "Próximo hoje" : "Próximo no dia",
    agenda.agendamentos.filter(aberto)[0],
    (a) => `${esc(a.cliente)} · ${nomesDosServicos(a)}`,
    "Ninguém na agenda.",
  );
  return moldura("", h, destaque);
}
