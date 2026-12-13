// Pedaços de HTML usados por mais de uma tela. Os onclick chamam as ações em window.A.
import { S } from "./estado.js";
import { esc, dataCurta } from "./formato.js";
import { STATUS } from "./config.js";

const ICONES = {
  tesoura:
    '<circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M20 4 8.1 15.9M14.5 14.5 20 20M8.1 8.1 12 12"/>',
  barba:
    '<path d="M5 10c0-4 3-6 7-6s7 2 7 6c0 6-3 10-7 10s-7-4-7-10Z"/><path d="M9 14c2 1.3 4 1.3 6 0"/>',
  gota: '<path d="M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11Z"/>',
  pincel:
    '<path d="m15 4 5 5-9 9H8l-1 2-3 1 1-3 2-1v-3l8-10Z"/>',
  olho: '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/>',
  agenda:
    '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
  lista: '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
};

export const icone = (nome) =>
  `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">${ICONES[nome]}</svg>`;

export const chip = (on, acao, texto, ocupado, classe) =>
  `<button class="b ${classe || ""} ${on ? "on" : ""} ${ocupado ? "x" : ""}" aria-pressed="${!!on}" onclick="${acao}">${texto}</button>`;

export const botaoDia = (i) => {
  const semana = new Date(i + "T12:00")
    .toLocaleDateString("pt-BR", { weekday: "short" })
    .replace(".", "");
  return `<small>${semana}</small><b>${i.slice(8)}</b>`;
};

export const mensagem = () =>
  S.msg
    ? `<div class="al ${S.ok ? "" : "erro"}" role="${S.ok ? "status" : "alert"}">${esc(S.msg)}</div>`
    : "";

export const etiqueta = (chave, texto = STATUS[chave]) =>
  `<span class="tag" data-s="${chave}">${texto}</span>`;

export const marca = `<button class="brand" onclick="A.set('view','home')"><img src="logo.svg" alt="" width="52" height="38"><span>Barber Point</span></button>`;

export const cabecalho = (titulo, texto, extra) =>
  `<div class="head"><div><h1>${titulo}</h1>${texto ? `<p>${texto}</p>` : ""}</div>${extra || ""}</div>`;

export const aba = (on, acao, nomeDoIcone, texto, quantidade) =>
  `<button class="nav ${on ? "on" : ""}" ${on ? 'aria-current="page"' : ""} onclick="${acao}">${icone(nomeDoIcone)}<span>${texto}</span>${quantidade ? `<em>${quantidade}</em>` : ""}</button>`;

export const proximo = (titulo, a, linha, vazio) =>
  `<div class="prox"><span>${titulo}</span>${a ? `<strong>${dataCurta(a.data)} · ${a.hora}</strong><small>${linha(a)}</small>` : `<small>${vazio}</small>`}</div>`;

// Moldura da área logada: topo com a conta e, para o cliente, as abas embaixo.
export const moldura = (abas, conteudo, destaque) =>
  `<div class="shell"><header class="topo">${marca}${destaque}<div class="who"><i aria-hidden="true">${esc([...S.me.nome][0])}</i><b>${esc(S.me.nome)}</b><button class="b s g" onclick="A.out()">Sair</button></div></header><main>${conteudo}</main>${abas ? `<nav class="tabs" aria-label="Principal">${abas}</nav>` : ""}</div>`;
