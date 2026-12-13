// Entrar e criar conta, para cliente e barbeiro.
import { S, marcados } from "../estado.js";
import { FORMAS } from "../config.js";
import { esc } from "../formato.js";
import { chip, icone, marca, mensagem } from "../componentes.js";

function campo(id, rotulo, tipo, preenchimento, dica) {
  let extra = "";
  if (tipo == "tel") extra = 'inputmode="tel" placeholder="(31) 99999-9999"';
  if (id == "codigo") extra = 'inputmode="numeric" maxlength="6"';
  let entrada = `<input id="${id}" type="${tipo}" autocomplete="${preenchimento}" ${extra}>`;
  if (tipo == "password")
    entrada = `<div class="senha">${entrada}<button type="button" class="olho" aria-label="Mostrar senha" aria-pressed="false" onclick="A.olho(this)">${icone("olho")}</button></div>`;
  return `<label for="${id}">${rotulo}</label>${entrada}${dica ? `<p class="dica">${dica}</p>` : ""}`;
}

function servicosDoBarbeiro() {
  const botoes = S.servicos.map((s) =>
    chip(marcados().includes(s.id), `A.faz(${s.id})`, esc(s.nome), false, "s"),
  );
  return `<p class="rotulo">Serviços que você faz</p><div class="ch">${botoes.join("")}</div>`;
}

export function telaLogin() {
  const barbeiro = S.quem == "barbeiro";
  let campos = "";
  if (S.reg) {
    if (barbeiro) campos += campo("sid", "ID da barbearia", "text", "off");
    campos +=
      campo("n", "Nome", "text", "name") +
      campo("tel", "Telefone com DDD", "tel", "tel");
  }
  campos +=
    campo("e", "E-mail", "email", "email") +
    campo(
      "w",
      "Senha",
      "password",
      S.reg ? "new-password" : "current-password",
      S.reg ? "Mínimo de 6 caracteres." : "",
    );
  if (S.reg) {
    campos += campo("w2", "Confirmar senha", "password", "new-password");
    if (barbeiro) campos += servicosDoBarbeiro();
    else {
      const opcoes = FORMAS.map((f) => `<option>${f}</option>`).join("");
      campos += `<label for="fp">Como prefere pagar</label><select id="fp">${opcoes}</select>`;
    }
    if (S.validar)
      campos += campo(
        "codigo",
        "Código recebido por e-mail",
        "text",
        "one-time-code",
        "São 6 números. Confira também a caixa de spam.",
      );
  }
  const titulo = S.reg
    ? barbeiro
      ? "Criar conta de barbeiro"
      : "Criar conta"
    : barbeiro
      ? "Área do barbeiro"
      : "Entrar para agendar";
  return `<div class="land"><header>${marca}<button class="b" onclick="A.set('view','home')">Voltar</button></header><main class="auth"><div class="box">
<h1>${titulo}</h1>${mensagem()}${campos}
<button class="p wide" onclick="${S.reg ? "A.regis()" : "A.login()"}">${S.reg ? (S.validar ? "Confirmar código" : "Cadastrar") : "Entrar"}</button>${S.reg && S.validar ? '<button class="b wide" onclick="A.reenviar()">Reenviar código</button>' : ""}<button class="b g wide" onclick="A.set('reg',${!S.reg})">${S.reg ? "Já tenho conta" : "Criar conta"}</button></div></main></div>`;
}
