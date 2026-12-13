// Os quatro passos do agendamento e a barra de resumo.
import { S, faz, total } from "../estado.js";
import { FORMAS, HORARIOS, PASSOS, SERVICOS } from "../config.js";
import {
  DATA_MAXIMA,
  DIAS,
  HOJE,
  dataCurta,
  esc,
  jaPassou,
  reais,
} from "../formato.js";
import { botaoDia, cabecalho, chip, icone, mensagem } from "../componentes.js";

const nomeDoBarbeiro = () =>
  (S.barbeiros.find((b) => b.id == S.sel.b) || {}).nome || "";

const nomesEscolhidos = () =>
  S.servicos
    .filter((x) => S.sel.s.includes(x.id))
    .map((x) => esc(x.nome))
    .join(", ");

const horarioOcupado = () => S.sel.t && S.ocupados.includes(S.sel.t);

// No campo de data, digitar não vale: a escolha é pelo calendário.
const TECLAS_DA_DATA =
  "if(event.key.length==1||['Backspace','Delete','Enter','ArrowUp','ArrowDown'].includes(event.key)){if(event.ctrlKey||event.metaKey||event.altKey)return;event.preventDefault();if([' ','Enter'].includes(event.key))this.showPicker?.()}";

function passoServicos() {
  const cartoes = S.servicos.map((v) => {
    const [ic, descricao] = SERVICOS[v.nome] || ["tesoura", ""];
    return chip(
      S.sel.s.includes(v.id),
      `A.tg('s',${v.id})`,
      `<span class="art a-${ic}">${icone(ic)}</span><i class="check"></i><strong>${esc(v.nome)}</strong><small>${descricao}</small><em>${reais(v.preco)}</em>`,
      false,
      "card",
    );
  });
  return `<div class="cards">${cartoes.join("")}</div>`;
}

function passoBarbeiro() {
  const aptos = S.barbeiros.filter((b) => faz(b, S.sel.s));
  if (!aptos.length)
    return '<p class="m">Nenhum barbeiro faz todos esses serviços. Volte e escolha menos.</p>';
  const cartoes = aptos.map((b) =>
    chip(
      S.sel.b == b.id,
      `A.tg('b',${b.id})`,
      `<span class="ava" aria-hidden="true">${esc([...b.nome][0])}</span><strong>${esc(b.nome)}</strong>`,
      false,
      "card person",
    ),
  );
  return `<div class="cards">${cartoes.join("")}</div>`;
}

function botaoHorario(t) {
  const s = S.sel;
  if (jaPassou(s.d, t) || S.fora.includes(t))
    return `<button class="b off" disabled>${t}</button>`;
  const ocupado = S.ocupados.includes(t);
  return chip(
    s.t == t,
    `A.tg('t','${t}')`,
    t + (ocupado ? '<span class="sr"> ocupado</span>' : ""),
    ocupado,
  );
}

function passoHorario() {
  const s = S.sel;
  const outra = s.d && !DIAS.includes(s.d);
  const fechado = s.d && HORARIOS.every((t) => S.fora.includes(t));
  const dias = DIAS.map((d) => chip(s.d == d, `A.tg('d','${d}')`, botaoDia(d)));
  let h = `<div class="dt">${dias.join("")}<label class="outra ${outra ? "on" : ""}"><span>Outra data</span><input type="date" id="dia" min="${HOJE}" max="${DATA_MAXIMA}" value="${outra ? s.d : ""}" onclick="this.showPicker?.()" onkeydown="${TECLAS_DA_DATA}" onchange="this.blur();A.data(this.value)"></label></div>`;
  if (!s.d) return h + '<p class="m">Escolha um dia para ver os horários.</p>';
  h += `<div class="gr">${HORARIOS.map(botaoHorario).join("")}</div>
<ul class="legenda"><li><i class="b"></i>Livre</li><li><i class="b on"></i>Escolhido</li><li><i class="b x">00</i>Ocupado (toque para a lista de espera)</li><li><i class="b off"></i>Indisponível</li></ul>`;
  return h + (fechado ? '<p class="m">Sem expediente neste dia.</p>' : "");
}

function passoConfirmar() {
  const s = S.sel;
  const formas = FORMAS.map((f) =>
    chip(s.m == f, `A.tg('m','${f}')`, f, false, "radio"),
  );
  const troco =
    s.m == "Dinheiro"
      ? `<label for="troco">Troco para quanto? (deixe em branco se não precisar)</label><input id="troco" type="number" min="0" step="0.01" placeholder="Ex.: 50" value="${esc(s.cash)}" oninput="A.cash(this.value)">`
      : "";
  return `<div class="two"><dl class="box"><div><dt>Serviços</dt><dd>${nomesEscolhidos()}</dd></div><div><dt>Barbeiro</dt><dd>${esc(nomeDoBarbeiro())}</dd></div><div><dt>Quando</dt><dd>${s.d ? dataCurta(s.d) : ""} · ${s.t || ""}</dd></div><div><dt>Total</dt><dd>${reais(total())}</dd></div></dl>
<div><h2>Forma de pagamento</h2><div class="pay">${formas.join("")}</div>${troco}
<h2>Para quem é</h2><label for="ca">Quem será atendido, se não for você</label><input id="ca" maxlength="60" value="${esc(s.who)}" oninput="A.who(this.value)"></div></div>`;
}

// Resumo do que já foi escolhido e o botão que leva adiante.
function barra() {
  const s = S.sel;
  const n = S.step;
  const falta = [!s.s.length, !s.b, !s.d || !s.t, false][n - 1];
  const resumo = s.s.length
    ? `${s.s.length} ${s.s.length > 1 ? "serviços" : "serviço"} · ${reais(total())}`
    : "Nenhum serviço escolhido";
  const detalhe = [
    () => nomesEscolhidos() || "Escolha ao menos um.",
    () => esc(nomeDoBarbeiro()) || "Escolha um barbeiro.",
    () =>
      s.t
        ? `${dataCurta(s.d)} · ${s.t}${horarioOcupado() ? " (ocupado: lista de espera)" : ""}`
        : "Escolha dia e hora.",
    () => "O pagamento é feito depois do atendimento.",
  ][n - 1]();

  let avancar;
  if (n < 4) {
    const texto = ["Escolher barbeiro", "Escolher horário", "Continuar"][n - 1];
    avancar = `<button class="p" ${falta ? "disabled" : ""} onclick="A.step(${n + 1})">${texto}</button>`;
  } else if (horarioOcupado()) {
    avancar = `<button class="p" onclick="A.wait()">Entrar na lista de espera</button>`;
  } else {
    avancar = `<button class="p" onclick="A.book()">Confirmar agendamento</button>`;
  }
  const voltar =
    n > 1 ? `<button class="b" onclick="A.step(${n - 1})">Voltar</button>` : "";
  return `<div class="bar"><div><b>${resumo}</b><span>${detalhe}</span></div><div class="ch">${voltar}${avancar}</div></div>`;
}

function trilha() {
  const n = S.step;
  const itens = PASSOS.map(([nome], i) => {
    const classe = i + 1 < n ? "ok" : i + 1 == n ? "on" : "";
    const atual = i + 1 == n ? 'aria-current="step"' : "";
    const conteudo =
      i + 1 < n
        ? `<button onclick="A.step(${i + 1})">${nome}</button>`
        : `<span>${nome}</span>`;
    return `<li class="${classe}" ${atual}>${conteudo}</li>`;
  });
  return `<ol class="steps">${itens.join("")}</ol>`;
}

export function telaAgendar() {
  const n = S.step;
  const [, titulo, explicacao] = PASSOS[n - 1];
  const texto = n == 3 ? `Barbeiro: ${esc(nomeDoBarbeiro())}.` : explicacao;
  const passo = [passoServicos, passoBarbeiro, passoHorario, passoConfirmar];
  return `${cabecalho(titulo, texto)}${trilha()}${mensagem()}<div class="body">${passo[n - 1]()}</div>${barra()}`;
}
