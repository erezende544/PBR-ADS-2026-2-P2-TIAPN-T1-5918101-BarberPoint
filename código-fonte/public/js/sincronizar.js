// Busca os dados da conta e trata a sessão vencida.
import { S, sair } from "./estado.js";
import { api } from "./api.js";
import { draw, flash } from "./desenho.js";

// Sessão vencida leva de volta ao login.
export const expirou = () => {
  S.quem = S.me.papel;
  sair();
  S.view = "login";
  flash("Sua sessão terminou. Entre de novo.");
};

export const falhou = (r) =>
  r.status == 401 && S.me ? expirou() : flash(r.d.erro);

export async function refresh() {
  const eu = S.me;
  // Resposta que chega depois de sair ou trocar de conta é descartada.
  const trocou = () => S.me !== eu;
  if (eu && eu.papel == "barbeiro") {
    const r = await api("GET", "agenda?data=" + S.bd);
    if (trocou()) return;
    if (r.ok) S.agenda = r.d;
    else if (r.status == 401) return expirou();
  } else if (eu) {
    // Barbeiro cadastrado com a página aberta aparece ao chegar na escolha.
    if (S.step == 2) {
      const r = await api("GET", "barbeiros");
      if (trocou()) return;
      if (r.ok) S.barbeiros = r.d;
    }
    const s = S.sel;
    if (s.b && s.d) {
      const r = await api("GET", `horarios?barbeiro=${s.b}&data=${s.d}`);
      if (trocou()) return;
      if (r.ok) {
        S.ocupados = r.d.ocupados;
        S.fora = r.d.fora;
      }
    }
    const r = await api("GET", "meus");
    if (trocou()) return;
    if (r.ok) S.meus = r.d;
    else if (r.status == 401) return expirou();
  }
  draw();
}
