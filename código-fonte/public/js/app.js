// Barber Point - front-end (JavaScript puro). Conversa com a API em /api.
import { S, entrar } from "./estado.js";
import { api } from "./api.js";
import { A } from "./acoes.js";
import { refresh } from "./sincronizar.js";

// Os onclick escritos nas telas precisam destes nomes globais.
window.A = A;
window.S = S;

(async () => {
  S.servicos = (await api("GET", "servicos")).d || [];
  S.barbeiros = (await api("GET", "barbeiros")).d || [];
  const conta = await api("GET", "me");
  if (conta.ok && conta.d) entrar(conta.d);
  await refresh();
  setInterval(refresh, 5000);
})();
