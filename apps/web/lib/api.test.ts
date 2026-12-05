import { describe, expect, test, vi } from "vitest";

import { chamarApi, ErroDaApi, interpretarResposta } from "./api";

function json(
  status: number,
  corpo: unknown,
  cabecalhos: Record<string, string> = {},
) {
  return new Response(JSON.stringify(corpo), {
    status,
    headers: { "content-type": "application/json", ...cabecalhos },
  });
}

describe("interpretarResposta", () => {
  test("devolve o JSON de uma resposta de sucesso", async () => {
    await expect(interpretarResposta(json(200, { ok: 1 }))).resolves.toEqual({
      ok: 1,
    });
  });

  test("devolve undefined em 204", async () => {
    await expect(
      interpretarResposta(new Response(null, { status: 204 })),
    ).resolves.toBeUndefined();
  });

  test("converte o erro padrão da API em ErroDaApi", async () => {
    const resposta = json(409, {
      erro: { codigo: "conflito", mensagem: "E-mail em uso." },
    });

    const erro = await interpretarResposta(resposta).catch((e: unknown) => e);

    expect(erro).toBeInstanceOf(ErroDaApi);
    expect(erro).toMatchObject({
      status: 409,
      codigo: "conflito",
      message: "E-mail em uso.",
    });
  });

  test("lê o Retry-After de um 429", async () => {
    const resposta = json(
      429,
      { erro: { codigo: "muitas_tentativas", mensagem: "Aguarde." } },
      { "retry-after": "120" },
    );

    const erro = await interpretarResposta(resposta).catch((e: unknown) => e);

    expect(erro).toMatchObject({
      codigo: "muitas_tentativas",
      segundosParaTentarDeNovo: 120,
    });
  });

  test.each([
    [
      "HTML de proxy",
      new Response("<html>Bad Gateway</html>", { status: 502 }),
    ],
    [
      "validação do FastAPI",
      json(422, { detail: [{ msg: "campo obrigatório" }] }),
    ],
    ["corpo vazio", new Response(null, { status: 500 })],
  ])("erro fora do padrão (%s) vira mensagem genérica", async (_, resposta) => {
    const erro = await interpretarResposta(resposta).catch((e: unknown) => e);

    expect(erro).toBeInstanceOf(ErroDaApi);
    expect(erro).toMatchObject({
      status: resposta.status,
      codigo: "erro_inesperado",
      message: "Algo deu errado. Tente de novo em instantes.",
    });
  });
});

describe("chamarApi", () => {
  test("envia JSON para /api com o cookie da mesma origem", async () => {
    const fetchFalso = vi.fn().mockResolvedValue(json(200, { ok: true }));
    vi.stubGlobal("fetch", fetchFalso);

    await chamarApi("/auth/login", {
      metodo: "POST",
      corpo: { email: "a@b.com" },
    });

    expect(fetchFalso).toHaveBeenCalledWith("/api/auth/login", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ email: "a@b.com" }),
      credentials: "same-origin",
    });
  });

  test("GET sem corpo não manda content-type", async () => {
    const fetchFalso = vi.fn().mockResolvedValue(json(200, {}));
    vi.stubGlobal("fetch", fetchFalso);

    await chamarApi("/auth/eu");

    expect(fetchFalso).toHaveBeenCalledWith("/api/auth/eu", {
      method: "GET",
      headers: {},
      body: undefined,
      credentials: "same-origin",
    });
  });

  test("falha de rede vira ErroDaApi sem_conexao", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockRejectedValue(new TypeError("Failed to fetch")),
    );

    const erro = await chamarApi("/auth/eu").catch((e: unknown) => e);

    expect(erro).toBeInstanceOf(ErroDaApi);
    expect(erro).toMatchObject({
      status: 0,
      codigo: "sem_conexao",
      message: "Sem conexão com o servidor. Verifique sua internet.",
    });
  });
});
