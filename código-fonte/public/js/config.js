// Valores fixos das telas. O que muda com o uso vem da API.
export const HORARIOS = [];
for (let h = 9; h < 18; h++) {
  const hora = String(h).padStart(2, "0");
  HORARIOS.push(hora + ":00", hora + ":30");
}

export const PIX = "pix@barberpoint.com.br";
export const FORMAS = ["Pix", "Cartão", "Dinheiro"];

export const STATUS = {
  pendente: "Aguardando confirmação",
  confirmado: "Confirmado",
  concluído: "Concluído",
  cancelado: "Cancelado",
  recusado: "Recusado",
  faltou: "Faltou",
};

// Ícone e descrição de cada serviço, pelo nome que está no banco.
export const SERVICOS = {
  "Corte de cabelo": ["tesoura", "Corte na tesoura ou máquina"],
  Barba: ["barba", "Aparar e modelar"],
  Lavagem: ["gota", "Lavar e secar"],
  Tintura: ["pincel", "Coloração de cabelo ou barba"],
};

// [nome do passo, título da tela, explicação]
export const PASSOS = [
  ["Serviços", "O que vamos fazer?", "Pode escolher mais de um serviço."],
  ["Barbeiro", "Quem vai te atender?", ""],
  ["Data e horário", "Escolha o dia e a hora", ""],
  [
    "Confirmar",
    "Confirmar agendamento",
    "Revise os dados e escolha como vai pagar.",
  ],
];
