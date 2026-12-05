import { describe, expect, test } from "vitest";

import { esquemaCadastro, esquemaLogin } from "./esquemas";

function mensagens(resultado: {
  success: boolean;
  error?: { issues: { path: PropertyKey[]; message: string }[] };
}) {
  return Object.fromEntries(
    (resultado.error?.issues ?? []).map((i) => [i.path.join("."), i.message]),
  );
}

describe("esquemaLogin", () => {
  test("aceita e-mail e senha preenchidos", () => {
    expect(
      esquemaLogin.safeParse({ email: "ana@lanche.com.br", senha: "x" })
        .success,
    ).toBe(true);
  });

  test("tira espaços do e-mail", () => {
    expect(
      esquemaLogin.parse({ email: "  ana@lanche.com.br ", senha: "x" }).email,
    ).toBe("ana@lanche.com.br");
  });

  test("não aplica regra de tamanho de senha no login", () => {
    expect(
      esquemaLogin.safeParse({ email: "ana@lanche.com.br", senha: "curta" })
        .success,
    ).toBe(true);
  });

  test("explica e-mail inválido e senha vazia", () => {
    const r = esquemaLogin.safeParse({ email: "ana@", senha: "" });
    expect(mensagens(r)).toEqual({
      email: "Informe um e-mail válido.",
      senha: "Informe a senha.",
    });
  });
});

describe("esquemaCadastro", () => {
  const valido = {
    restaurante_nome: "Lanchonete da Ana",
    nome: "Ana Souza",
    email: "ana@lanche.com.br",
    senha: "senha-boa-123",
  };

  test("aceita dados válidos e apara os nomes", () => {
    const r = esquemaCadastro.parse({
      ...valido,
      restaurante_nome: "  Lanchonete da Ana ",
      nome: " Ana Souza ",
    });
    expect(r).toEqual(valido);
  });

  test.each([
    ["senha", "1234567", "A senha precisa ter entre 8 e 128 caracteres."],
    ["senha", "x".repeat(129), "A senha precisa ter entre 8 e 128 caracteres."],
    ["senha", "         ", "A senha não pode ser só espaços."],
    ["nome", "A", "O nome precisa ter entre 2 e 100 caracteres."],
    [
      "restaurante_nome",
      " x ",
      "O nome do restaurante precisa ter entre 2 e 100 caracteres.",
    ],
    ["email", "sem-arroba", "Informe um e-mail válido."],
  ])("rejeita %s = %j", (campo, valor, mensagem) => {
    const r = esquemaCadastro.safeParse({ ...valido, [campo]: valor });
    expect(mensagens(r)[campo]).toBe(mensagem);
  });

  test("aceita senha nos limites exatos", () => {
    expect(
      esquemaCadastro.safeParse({ ...valido, senha: "x".repeat(8) }).success,
    ).toBe(true);
    expect(
      esquemaCadastro.safeParse({ ...valido, senha: "x".repeat(128) }).success,
    ).toBe(true);
  });
});
