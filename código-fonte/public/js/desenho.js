// Escolhe a tela, troca o HTML e cuida das animações.
import { S } from "./estado.js";
import { reais } from "./formato.js";
import { telaCapa } from "./telas/capa.js";
import { telaLogin } from "./telas/login.js";
import { telaCliente } from "./telas/cliente.js";
import { telaBarbeiro } from "./telas/barbeiro.js";

// Só troca o HTML quando muda: a atualização de 5 s não tira o foco nem repete as animações.
let ultimo = "";
let tela = "";
let numeros = [];
let fimDaEntrada;
const calmo = matchMedia("(prefers-reduced-motion: reduce)");

// Conta do valor anterior até o novo, só nos números do barbeiro que mudaram.
function contar(el, de, texto) {
  const num = (t) =>
    parseFloat(
      String(t)
        .replace(/[^\d,]/g, "")
        .replace(",", "."),
    ) || 0;
  const a = num(de);
  const b = num(texto);
  const inicio = performance.now();
  if (a == b || calmo.matches) return;
  const passo = (agora) => {
    const p = Math.max(0, Math.min(1, (agora - inicio) / 600));
    const v = a + (b - a) * (1 - (1 - p) ** 3);
    el.textContent =
      p == 1 ? texto : texto.startsWith("R$") ? reais(v) : Math.round(v);
    if (p < 1) requestAnimationFrame(passo);
  };
  requestAnimationFrame(passo);
}

export function draw() {
  const app = document.getElementById("app");
  const comFoco = document.activeElement;
  // Não redesenha por baixo de quem está digitando.
  if (/INPUT|SELECT/.test(comFoco.tagName) && !S.force) return;
  S.force = false;
  const h = S.me
    ? S.me.papel == "barbeiro"
      ? telaBarbeiro()
      : telaCliente()
    : S.view == "login"
      ? telaLogin()
      : telaCapa();
  if (h == ultimo) return;
  ultimo = h;

  const foco = comFoco.getAttribute("onclick");
  const campos = [...app.querySelectorAll("input[id],select[id]")].map((i) => [
    i.id,
    i.value,
  ]);
  const chave = [
    S.me && S.me.papel,
    S.quem,
    S.view,
    S.tab,
    S.step,
    !!S.done,
    S.reg,
  ].join();
  app.innerHTML = h;
  app
    .querySelectorAll(".cards,.gr")
    .forEach((g) =>
      [...g.children].forEach((e, i) => e.style.setProperty("--i", i)),
    );
  const novos = [...app.querySelectorAll(".stat b")];
  const finais = novos.map((e) => e.textContent);
  novos.forEach((e, i) => contar(e, numeros[i] || "0", finais[i]));
  numeros = finais;
  for (const [id, v] of campos) {
    const i = document.getElementById(id);
    if (i && !i.hasAttribute("value")) i.value = v;
  }
  if (foco) {
    const el = [...app.querySelectorAll("[onclick]")].find(
      (e) => e.getAttribute("onclick") == foco,
    );
    if (el) el.focus({ preventScroll: true });
  }
  if (chave != tela) {
    tela = chave;
    app.classList.remove("in");
    void app.offsetWidth; // reinicia a animação
    app.classList.add("in");
    clearTimeout(fimDaEntrada);
    fimDaEntrada = setTimeout(() => app.classList.remove("in"), 900);
  }
}

export const flash = (texto, deuCerto) => {
  S.ok = deuCerto;
  S.msg = texto;
  S.force = true;
  draw();
  document.querySelector(".al[role]")?.scrollIntoView({ block: "center" });
};

// Um toque encerra a entrada, para o redesenho seguinte não animar de novo.
addEventListener(
  "click",
  () => document.getElementById("app").classList.remove("in"),
  true,
);

// Brilho que acompanha o ponteiro nos cartões.
addEventListener("pointermove", (e) => {
  const c = e.target.closest && e.target.closest(".card");
  if (!c) return;
  const r = c.getBoundingClientRect();
  c.style.setProperty("--mx", e.clientX - r.left + "px");
  c.style.setProperty("--my", e.clientY - r.top + "px");
});
