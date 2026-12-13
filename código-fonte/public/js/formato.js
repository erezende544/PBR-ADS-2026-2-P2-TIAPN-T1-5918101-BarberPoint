// Datas, dinheiro e texto para a tela.

// Todo texto digitado por alguém passa por aqui antes de entrar no HTML.
export const esc = (s) =>
  String(s ?? "").replace(
    /[&<>"]/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c],
  );

export const iso = (d) =>
  d.getFullYear() +
  "-" +
  String(d.getMonth() + 1).padStart(2, "0") +
  "-" +
  String(d.getDate()).padStart(2, "0");

export const dataCurta = (i) =>
  new Date(i + "T12:00").toLocaleDateString("pt-BR", {
    weekday: "short",
    day: "2-digit",
    month: "2-digit",
  });

export const reais = (v) => "R$ " + Number(v).toFixed(2).replace(".", ",");

// Os próximos sete dias de funcionamento (domingo fica de fora).
export const DIAS = [];
for (let i = 0; DIAS.length < 7; i++) {
  const d = new Date();
  d.setDate(d.getDate() + i);
  if (d.getDay()) DIAS.push(iso(d));
}

export const HOJE = iso(new Date());
export const AMANHA = iso(new Date(Date.now() + 864e5));
export const DATA_MAXIMA = iso(new Date(Date.now() + 365 * 864e5));

export const jaPassou = (d, t) => {
  const agora = new Date();
  const hora =
    String(agora.getHours()).padStart(2, "0") +
    ":" +
    String(agora.getMinutes()).padStart(2, "0");
  return d < HOJE || (d == HOJE && t <= hora);
};

export const nomesDosServicos = (a) =>
  a.servicos.map((s) => s.nome).join(" + ");

export const aberto = (a) =>
  ["pendente", "confirmado"].includes(a.status) && !jaPassou(a.data, a.hora);
