import { marca } from "../componentes.js";

export function telaCapa() {
  // Cada palavra num span para o título entrar uma a uma.
  const titulo = "Agende seu corte sem trocar mensagens"
    .split(" ")
    .map((palavra, i) => `<span style="--i:${i}">${palavra}</span>`)
    .join(" ");
  return `<div class="land"><header>${marca}<button class="b" onclick="A.acesso('barbeiro')">Entrar como barbeiro</button></header><main class="hero">
<h1 class="words">${titulo}</h1><p>Escolha serviço, barbeiro, dia e hora. Uma agenda só para clientes e barbeiros, sem dois clientes no mesmo horário.</p>
<div class="ch"><button class="p" onclick="A.acesso('cliente')">Sou cliente</button><button class="b" onclick="A.acesso('barbeiro')">Sou barbeiro</button></div></main></div>`;
}
