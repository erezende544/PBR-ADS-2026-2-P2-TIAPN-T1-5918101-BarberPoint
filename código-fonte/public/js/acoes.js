// Tudo o que um clique faz. Fica em window.A para os onclick do HTML.
import { S, entrar, faz, marcados, novaSel, sair } from "./estado.js";
import { api } from "./api.js";
import { DATA_MAXIMA, HOJE } from "./formato.js";
import { digitos } from "./telefone.js";
import { draw, flash } from "./desenho.js";
import { falhou, refresh } from "./sincronizar.js";

const valor = (id) => document.getElementById(id).value.trim();

const redesenhar = () => {
  S.force = true;
  draw();
};

const atualizar = async () => {
  await refresh();
  draw();
};

const valorDoTroco = () => {
  const v = parseFloat(String(S.sel.cash || "").replace(",", "."));
  return S.sel.m == "Dinheiro" && v > 0 ? v : null;
};

const pedido = () => {
  const s = S.sel;
  return {
    barbeiro_id: s.b,
    data: s.d,
    hora: s.t,
    servicos: s.s,
    forma: s.m,
    troco_para: valorDoTroco(),
    atendido: s.who.trim(),
  };
};

// Navegação e escolhas: não falam com o servidor para gravar.
export const A = {
  set(campo, v) {
    if (campo == "view" || campo == "reg") S.validar = null;
    S[campo] = v;
    S.msg = "";
    redesenhar();
    scrollTo(0, 0);
    refresh();
  },
  aba(qual) {
    S.done = null;
    A.set("tab", qual);
  },
  step(n) {
    A.set("step", n);
  },
  acesso(quem) {
    S.quem = quem;
    S.reg = false;
    S.faz = null;
    S.validar = null;
    A.set("view", "login");
  },
  cash(v) {
    S.sel.cash = v;
  },
  who(v) {
    S.sel.who = v;
  },
  fp(codigo, v) {
    S.fp[codigo] = v;
  },
  // Enquanto se digita o ano o campo passa por 0002, 0020...: esses são ignorados.
  data(v) {
    if (!v || v < "2000" || v == S.sel.d) return;
    if (!/^\d{4}-/.test(v) || v < HOJE || v > DATA_MAXIMA)
      return flash("Escolha uma data entre hoje e um ano à frente.");
    A.tg("d", v);
  },
  olho(botao) {
    const campo = botao.previousElementSibling;
    const ver = campo.type == "password";
    campo.type = ver ? "text" : "password";
    botao.setAttribute("aria-pressed", ver);
    botao.setAttribute("aria-label", ver ? "Ocultar senha" : "Mostrar senha");
  },
  faz(id) {
    const atual = marcados();
    S.faz = atual.includes(id)
      ? atual.filter((x) => x != id)
      : [...atual, id];
    redesenhar();
  },
  // Liga ou desliga um serviço; nos demais campos, escolhe um valor.
  tg(campo, v) {
    const s = S.sel;
    if (campo == "s") {
      s.s = s.s.includes(v) ? s.s.filter((x) => x != v) : [...s.s, v];
      // O barbeiro escolhido antes pode não fazer o serviço novo.
      const escolhido = S.barbeiros.find((b) => b.id == s.b);
      if (escolhido && !faz(escolhido, s.s)) s.b = s.t = null;
    } else {
      s[campo] = v;
      if (campo == "b" || campo == "d") s.t = null;
    }
    S.msg = "";
    redesenhar();
    if (campo == "b" || campo == "d") refresh();
  },
};

// Ações que gravam. Cada uma limpa a mensagem anterior antes de começar.
const gravacoes = {
  async book() {
    const s = S.sel;
    if (!s.s.length || !s.b || !s.d || !s.t)
      return flash("Complete todas as etapas.");
    const r = await api("POST", "agendamentos", pedido());
    if (!r.ok) return falhou(r);
    S.done = r.d.codigo;
    S.step = 1;
    S.sel = novaSel();
    await atualizar();
  },
  async wait() {
    if (!S.sel.s.length) return flash("Escolha os serviços antes.");
    const r = await api("POST", "espera", pedido());
    if (!r.ok) return falhou(r);
    S.tab = "me";
    S.step = 1;
    S.sel = novaSel();
    await refresh();
    flash(
      "Você entrou na lista de espera. Se o horário liberar, avisamos aqui e o barbeiro também pode te chamar.",
      true,
    );
  },
  async rw(id) {
    const r = await api("DELETE", "espera/" + id);
    if (!r.ok) return falhou(r);
    await atualizar();
  },
  async take(id) {
    const r = await api("POST", `espera/${id}/reservar`);
    if (!r.ok) return falhou(r);
    if (S.me.papel == "barbeiro") {
      await refresh();
      return flash("Reservado. Código: " + r.d.codigo, true);
    }
    S.done = r.d.codigo;
    await atualizar();
  },
  async cancel(codigo) {
    const r = await api("POST", `agendamentos/${codigo}/cancelar`);
    if (!r.ok) return falhou(r);
    await atualizar();
  },
  async act(codigo, acao, forma) {
    const r = await api("POST", `agendamentos/${codigo}/acao`, { acao, forma });
    if (!r.ok) return falhou(r);
    await atualizar();
  },
  async login() {
    const r = await api("POST", "login", {
      email: valor("e"),
      senha: valor("w"),
      papel: S.quem,
    });
    if (!r.ok) return flash(r.d.erro);
    entrar(r.d);
    await atualizar();
  },
  async regis() {
    if (valor("w") != valor("w2")) return flash("As senhas não conferem.");
    const dados = {
      nome: valor("n"),
      telefone: digitos(valor("tel")),
      email: valor("e"),
      senha: valor("w"),
    };
    // O código só vale para o e-mail que o recebeu: mudou o e-mail, pede outro.
    if (S.validar == valor("e").toLowerCase())
      dados.codigo = valor("codigo") || undefined;
    const r =
      S.quem == "barbeiro"
        ? await api("POST", "cadastro", {
            ...dados,
            shop: valor("sid"),
            servicos: marcados(),
          })
        : await api("POST", "cliente", { ...dados, forma: valor("fp") });
    if (!r.ok) return flash(r.d.erro);
    if (r.d.validar) {
      S.validar = r.d.validar;
      return flash("Enviamos um código para " + r.d.validar + ".", true);
    }
    entrar(r.d);
    await atualizar();
  },
  async reenviar() {
    document.getElementById("codigo").value = "";
    await gravacoes.regis();
  },
  async out() {
    const r = await api("POST", "logout");
    if (!r.ok) return flash("Não foi possível sair. Tente de novo.");
    sair();
    S.view = "home";
    redesenhar();
  },
};

for (const [nome, acao] of Object.entries(gravacoes))
  A[nome] = (...args) => {
    S.msg = "";
    return acao(...args);
  };
