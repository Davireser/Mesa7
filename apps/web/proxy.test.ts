// @vitest-environment node
import { NextRequest } from "next/server";
import {
  getRedirectUrl,
  unstable_doesMiddlewareMatch,
} from "next/experimental/testing/server";
import { describe, expect, test } from "vitest";

import { config, proxy } from "./proxy";

function pedido(caminho: string, cookie?: string) {
  return new NextRequest(`https://app.mesa7.test${caminho}`, {
    headers: cookie ? { cookie } : {},
  });
}

describe("matcher", () => {
  test.each(["/painel", "/painel/pedidos", "/painel/cardapio/1"])(
    "roda em %s",
    (url) => {
      expect(
        unstable_doesMiddlewareMatch({ config, nextConfig: {}, url }),
      ).toBe(true);
    },
  );

  // /entrar nunca é interceptada: um cookie vencido redirecionaria em loop.
  test.each(["/", "/entrar", "/cadastro", "/api/auth/login", "/painelzinho"])(
    "não roda em %s",
    (url) => {
      expect(
        unstable_doesMiddlewareMatch({ config, nextConfig: {}, url }),
      ).toBe(false);
    },
  );
});

describe("proxy", () => {
  test("sem cookie de sessão, manda para /entrar", () => {
    const resposta = proxy(pedido("/painel/pedidos"));
    expect(getRedirectUrl(resposta)).toBe("https://app.mesa7.test/entrar");
  });

  test("com cookie, deixa passar (a validação real fica na DAL)", () => {
    const resposta = proxy(pedido("/painel", "mesa7_sessao=qualquer"));
    expect(getRedirectUrl(resposta)).toBeNull();
  });

  test("cookie vazio conta como ausente", () => {
    const resposta = proxy(pedido("/painel", "mesa7_sessao="));
    expect(getRedirectUrl(resposta)).toBe("https://app.mesa7.test/entrar");
  });
});
