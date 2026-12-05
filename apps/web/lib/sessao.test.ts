// @vitest-environment node
import { beforeEach, describe, expect, test, vi } from "vitest";

const cookiesFalsos = vi.hoisted(() => ({
  valor: undefined as string | undefined,
}));

vi.mock("server-only", () => ({}));
vi.mock("next/headers", () => ({
  cookies: async () => ({
    get: (nome: string) =>
      nome === "mesa7_sessao" && cookiesFalsos.valor !== undefined
        ? { name: nome, value: cookiesFalsos.valor }
        : undefined,
  }),
}));
vi.mock("next/navigation", () => ({
  // Igual ao Next: redirect interrompe a renderização lançando.
  redirect: (destino: string) => {
    throw new Error(`REDIRECT:${destino}`);
  },
}));

const { obterSessao } = await import("./sessao");
const { ErroDaApi } = await import("./api");

const sessao = {
  usuario: { id: "u1", nome: "Ana", email: "ana@lanche.com.br", papel: "dono" },
  restaurante: {
    id: "r1",
    nome: "Lanchonete da Ana",
    slug: "lanchonete-da-ana",
  },
};

let fetchFalso: ReturnType<typeof vi.fn>;
beforeEach(() => {
  cookiesFalsos.valor = undefined;
  fetchFalso = vi.fn();
  vi.stubGlobal("fetch", fetchFalso);
  vi.stubEnv("API_URL", "http://api.interna:8000");
});

describe("obterSessao", () => {
  test("sem cookie, redireciona sem chamar a API", async () => {
    await expect(obterSessao()).rejects.toThrow("REDIRECT:/entrar");
    expect(fetchFalso).not.toHaveBeenCalled();
  });

  test("valida o cookie na API e devolve a sessão", async () => {
    cookiesFalsos.valor = "token-abc";
    fetchFalso.mockResolvedValue(Response.json(sessao));

    await expect(obterSessao()).resolves.toEqual(sessao);

    expect(fetchFalso).toHaveBeenCalledWith("http://api.interna:8000/auth/eu", {
      headers: { cookie: "mesa7_sessao=token-abc" },
      cache: "no-store",
    });
  });

  test("sessão recusada pela API (vencida, revogada) redireciona", async () => {
    cookiesFalsos.valor = "token-velho";
    fetchFalso.mockResolvedValue(
      Response.json(
        { erro: { codigo: "nao_autenticado", mensagem: "x" } },
        { status: 401 },
      ),
    );

    await expect(obterSessao()).rejects.toThrow("REDIRECT:/entrar");
  });

  test("falha da API não vira logout: propaga o erro", async () => {
    cookiesFalsos.valor = "token-abc";
    fetchFalso.mockResolvedValue(new Response("Bad Gateway", { status: 502 }));

    await expect(obterSessao()).rejects.toBeInstanceOf(ErroDaApi);
  });
});
