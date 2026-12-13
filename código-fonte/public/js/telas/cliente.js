// Área do cliente: agendar, "meus agendamentos" e a lista de espera.
import { S } from "../estado.js";
import { PIX } from "../config.js";
import {
  AMANHA,
  HOJE,
  aberto,
  dataCurta,
  esc,
  jaPassou,
  nomesDosServicos,
  reais,
} from "../formato.js";
import {
  aba,
  cabecalho,
  etiqueta,
  mensagem,
  moldura,
  proximo,
} from "../componentes.js";
import { telaAgendar } from "./agendar.js";

export const troco = (a) =>
  a.forma == "Dinheiro" && a.troco_para
    ? ` · troco para ${reais(a.troco_para)} (troco ${reais(a.troco_para - a.total)})`
    : "";

function linhaDoAgendamento(a) {
  const para = a.atendido ? ` · para ${esc(a.atendido)}` : "";
  const pix =
    a.pagamento == "liberado" && a.forma == "Pix"
      ? `<span class="pix">Pague via Pix: <b>${PIX}</b></span>`
      : "";
  const cancelar = ["pendente", "confirmado"].includes(a.status)
    ? `<div class="ch"><button class="b s" onclick="A.cancel('${a.codigo}')">Cancelar</button></div>`
    : "";
  return `<li class="row"><div class="main"><b>${nomesDosServicos(a)}</b><span>${dataCurta(a.data)} · ${a.hora} · ${esc(a.barbeiro)}${para}</span><span>${reais(a.total)} · ${a.forma}${troco(a)} · pagamento: ${a.pagamento} · código ${a.codigo}</span>
${pix}</div>${etiqueta(a.status)}${cancelar}</li>`;
}

// Lembretes de hoje e amanhã e vagas que abriram na lista de espera.
function avisos() {
  let h = "";
  S.meus.agendamentos
    .filter(
      (a) =>
        ["pendente", "confirmado"].includes(a.status) &&
        (a.data == HOJE || a.data == AMANHA),
    )
    .forEach((a) => {
      h += `<div class="al">Lembrete: ${a.data == HOJE ? "hoje" : "amanhã"} às ${a.hora} com ${esc(a.barbeiro)} (${nomesDosServicos(a)}).</div>`;
    });
  S.meus.espera
    .filter((w) => w.livre && !jaPassou(w.data, w.hora))
    .forEach((w) => {
      h += `<div class="al"><span>Vaga liberada: ${dataCurta(w.data)} às ${w.hora}.</span><button class="p s" onclick="A.take('${w.id}')">Reservar agora</button></div>`;
    });
  return h;
}

function agendamentoEnviado() {
  return `<div class="box done"><svg class="visto" viewBox="0 0 52 52" aria-hidden="true"><circle cx="26" cy="26" r="23"/><path d="M15 27l8 8 15-17"/></svg>${cabecalho("Agendamento enviado", "O barbeiro vai confirmar em breve.")}${mensagem()}<p class="code">${S.done}</p><p class="m">Acompanhe o status em Meus agendamentos.</p><button class="p" onclick="A.aba('me')">Ver meus agendamentos</button></div>`;
}

function meusAgendamentos() {
  const { agendamentos, espera } = S.meus;
  const novo = `<button class="p" onclick="A.set('tab','ag')">Novo agendamento</button>`;
  let h =
    cabecalho(
      "Meus agendamentos",
      "O status muda conforme o barbeiro avança.",
      novo,
    ) + mensagem();
  const recentes = [...agendamentos].sort((a, b) =>
    (b.data + b.hora).localeCompare(a.data + a.hora),
  );
  h += recentes.length
    ? `<ul class="list">${recentes.map(linhaDoAgendamento).join("")}</ul>`
    : '<p class="m">Você ainda não tem agendamentos.</p>';
  if (espera.length) {
    const linhas = espera.map(
      (w) =>
        `<li class="row"><div class="main"><b>${dataCurta(w.data)} · ${w.hora}</b></div><button class="b s" onclick="A.rw('${w.id}')">Remover</button></li>`,
    );
    h += `<h2>Lista de espera</h2><ul class="list">${linhas.join("")}</ul>`;
  }
  return h;
}

export function telaCliente() {
  const conteudo = S.done
    ? agendamentoEnviado()
    : S.tab == "ag"
      ? telaAgendar()
      : meusAgendamentos();
  const ativa = (k) => !S.done && S.tab == k;
  const abertos = S.meus.agendamentos
    .filter(aberto)
    .sort((a, b) => (a.data + a.hora).localeCompare(b.data + b.hora));
  const abas =
    aba(ativa("ag"), "A.aba('ag')", "agenda", "Agendar") +
    aba(
      ativa("me"),
      "A.aba('me')",
      "lista",
      "Meus agendamentos",
      abertos.length,
    );
  const destaque = proximo(
    "Próximo horário",
    abertos[0],
    (a) => `${esc(a.barbeiro)} · ${nomesDosServicos(a)}`,
    "Nenhum horário marcado.",
  );
  return moldura(abas, avisos() + conteudo, destaque);
}
