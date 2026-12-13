// Única porta de saída para o servidor.
import { S } from "./estado.js";

export async function api(method, url, body) {
  try {
    const r = await fetch("/api/" + url, {
      method,
      headers: {
        "Content-Type": "application/json",
        // Diz de quem é esta aba, caso outra aba tenha trocado de conta.
        ...(S.me ? { "X-Conta": S.me.papel + ":" + S.me.id } : {}),
      },
      body: body ? JSON.stringify(body) : undefined,
    });
    let d = null;
    try {
      d = await r.json();
    } catch (e) {}
    return { ok: r.ok, status: r.status, d };
  } catch (e) {
    return { ok: false, status: 0, d: { erro: "Sem conexão com o servidor." } };
  }
}
