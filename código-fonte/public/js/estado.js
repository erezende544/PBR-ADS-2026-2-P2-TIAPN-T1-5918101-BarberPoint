// O que a tela está mostrando agora. Nada é guardado no navegador.
import { DIAS } from "./formato.js";

export const S = {
  me: null, // conta logada
  view: "home",
  quem: "cliente",
  step: 1,
  force: false,
  tab: "ag",
  reg: false, // tela de login em modo cadastro
  faz: null, // serviços marcados no cadastro do barbeiro; null são todos
  validar: null, // e-mail que recebeu o código de confirmação
  msg: "",
  done: null, // código do agendamento recém-feito
  servicos: [],
  barbeiros: [],
  ocupados: [],
  fora: [],
  fp: {}, // forma de pagamento escolhida pelo barbeiro, por agendamento
  meus: { agendamentos: [], espera: [] },
  agenda: null,
  bd: DIAS[0], // dia aberto na agenda do barbeiro
  sel: null,
};

// Escolhas do agendamento em andamento.
export const novaSel = () => ({
  s: [], // serviços
  b: null, // barbeiro
  d: null, // data
  t: null, // hora
  m: (S.me && S.me.forma) || "Pix",
  cash: "",
  who: "",
});
S.sel = novaSel();

// Zera tudo o que é da conta, para o próximo a entrar neste aparelho não ver nada.
export const sair = () => {
  S.me = null;
  S.agenda = null;
  S.meus = { agendamentos: [], espera: [] };
  S.sel = novaSel();
  S.done = null;
  S.step = 1;
  S.tab = "ag";
  S.fp = {};
  S.reg = false;
  S.faz = null;
  S.validar = null;
};

export const entrar = (conta) => {
  sair();
  S.me = conta;
  S.sel = novaSel();
};

export const marcados = () => S.faz || S.servicos.map((s) => s.id);

export const faz = (barbeiro, servicos) =>
  servicos.every((id) => barbeiro.servicos.includes(id));

export const total = () =>
  S.sel.s.reduce(
    (soma, id) =>
      soma + (S.servicos.find((x) => x.id == id) || { preco: 0 }).preco,
    0,
  );
