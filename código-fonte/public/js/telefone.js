// Máscara de telefone em todo campo type="tel".

export const digitos = (s) => String(s).replace(/\D/g, "");

// (31) 99999-9999 ou (31) 9999-9999. O 55 só sai quando sobra dígito: é o que o preenchimento automático manda.
export const telefone = (v) => {
  let d = digitos(v);
  if (d.length > 11 && d.startsWith("55")) d = d.slice(2);
  d = d.slice(0, 11);
  if (d.length < 3) return d ? "(" + d : "";
  const resto = d.slice(2);
  const corte = d.length > 10 ? 5 : 4;
  const numero =
    resto.length > corte
      ? resto.slice(0, corte) + "-" + resto.slice(corte)
      : resto;
  return `(${d.slice(0, 2)}) ${numero}`;
};

addEventListener("beforeinput", (e) => {
  if (e.target.type == "tel") e.target.dataset.antes = digitos(e.target.value);
});

addEventListener("input", (e) => {
  const campo = e.target;
  if (campo.type != "tel") return;
  let v = campo.value;
  // Quantos dígitos há antes do cursor, para devolvê-lo ao mesmo lugar.
  let n = digitos(v.slice(0, campo.selectionStart)).length;
  // Digitar além do 11º número não muda nada; colar com +55 passa direto para o formatador.
  if (
    e.inputType == "insertText" &&
    e.data.length == 1 &&
    digitos(v).length > 11
  ) {
    v = campo.dataset.antes;
    n = Math.min(n, 11);
  }
  // Apagar só a pontuação não faria nada: apaga também o dígito anterior a ela.
  if (
    e.inputType == "deleteContentBackward" &&
    n &&
    digitos(v) == campo.dataset.antes
  ) {
    const d = digitos(v);
    v = d.slice(0, n - 1) + d.slice(n);
    n--;
  }
  if (
    e.inputType == "deleteContentForward" &&
    digitos(v) == campo.dataset.antes
  ) {
    const d = digitos(v);
    v = d.slice(0, n) + d.slice(n + 1);
  }
  campo.value = telefone(v);
  let p = 0;
  for (let k = 0; p < campo.value.length && k < n; p++)
    if (/\d/.test(campo.value[p])) k++;
  campo.setSelectionRange(p, p);
});
