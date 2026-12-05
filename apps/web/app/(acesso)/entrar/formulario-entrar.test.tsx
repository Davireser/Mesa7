import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, test, vi } from "vitest";

import { FormularioEntrar } from "./formulario-entrar";

const roteador = vi.hoisted(() => ({ replace: vi.fn(), refresh: vi.fn() }));
vi.mock("next/navigation", () => ({ useRouter: () => roteador }));

function respostaJson(
  status: number,
  corpo: unknown,
  cabecalhos: Record<string, string> = {},
) {
  return new Response(JSON.stringify(corpo), {
    status,
    headers: { "content-type": "application/json", ...cabecalhos },
  });
}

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
  fetchFalso = vi.fn();
  vi.stubGlobal("fetch", fetchFalso);
});

async function preencherEEnviar(email: string, senha: string) {
  const usuario = userEvent.setup();
  render(<FormularioEntrar />);
  if (email) await usuario.type(screen.getByLabelText("E-mail"), email);
  if (senha) await usuario.type(screen.getByLabelText("Senha"), senha);
  await usuario.click(screen.getByRole("button", { name: "Entrar" }));
  return usuario;
}

describe("FormularioEntrar", () => {
  test("campos têm autocomplete para o gerenciador de senhas", () => {
    render(<FormularioEntrar />);
    expect(screen.getByLabelText("E-mail")).toHaveAttribute(
      "autocomplete",
      "email",
    );
    expect(screen.getByLabelText("Senha")).toHaveAttribute(
      "autocomplete",
      "current-password",
    );
    expect(screen.getByLabelText("Senha")).toHaveAttribute("type", "password");
  });

  test("valida no navegador sem chamar a API", async () => {
    await preencherEEnviar("ana@", "");

    expect(
      await screen.findByText("Informe um e-mail válido."),
    ).toBeInTheDocument();
    expect(screen.getByText("Informe a senha.")).toBeInTheDocument();
    expect(screen.getByLabelText("E-mail")).toHaveAttribute(
      "aria-invalid",
      "true",
    );
    expect(fetchFalso).not.toHaveBeenCalled();
  });

  test("entra e vai para o painel", async () => {
    fetchFalso.mockResolvedValue(respostaJson(200, sessao));

    await preencherEEnviar(" ana@lanche.com.br ", "senha-boa-123");

    await vi.waitFor(() =>
      expect(roteador.replace).toHaveBeenCalledWith("/painel"),
    );
    const [url, init] = fetchFalso.mock.calls[0];
    expect(url).toBe("/api/auth/login");
    expect(init.method).toBe("POST");
    expect(JSON.parse(init.body)).toEqual({
      email: "ana@lanche.com.br",
      senha: "senha-boa-123",
    });
  });

  test("mostra a mensagem da API quando as credenciais estão erradas", async () => {
    fetchFalso.mockResolvedValue(
      respostaJson(401, {
        erro: {
          codigo: "nao_autenticado",
          mensagem: "E-mail ou senha incorretos.",
        },
      }),
    );

    await preencherEEnviar("ana@lanche.com.br", "errada");

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "E-mail ou senha incorretos.",
    );
    expect(screen.getByRole("button", { name: "Entrar" })).toBeEnabled();
    expect(roteador.replace).not.toHaveBeenCalled();
  });

  test("desabilita o botão enquanto envia", async () => {
    let responder!: (r: Response) => void;
    fetchFalso.mockReturnValue(new Promise<Response>((r) => (responder = r)));

    await preencherEEnviar("ana@lanche.com.br", "senha-boa-123");

    expect(
      await screen.findByRole("button", { name: "Entrando…" }),
    ).toBeDisabled();
    responder(respostaJson(200, sessao));
    await vi.waitFor(() => expect(roteador.replace).toHaveBeenCalled());
  });

  test("limpa o erro anterior ao tentar de novo", async () => {
    fetchFalso
      .mockResolvedValueOnce(
        respostaJson(401, {
          erro: { codigo: "nao_autenticado", mensagem: "Errado." },
        }),
      )
      .mockResolvedValueOnce(respostaJson(200, sessao));

    const usuario = await preencherEEnviar("ana@lanche.com.br", "errada");
    await screen.findByRole("alert");
    await usuario.click(screen.getByRole("button", { name: "Entrar" }));

    await vi.waitFor(() =>
      expect(roteador.replace).toHaveBeenCalledWith("/painel"),
    );
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });
});

test("após entrar, o botão continua desabilitado até a navegação terminar", async () => {
  fetchFalso.mockResolvedValue(respostaJson(200, sessao));

  await preencherEEnviar("ana@lanche.com.br", "senha-boa-123");

  await vi.waitFor(() => expect(roteador.replace).toHaveBeenCalled());
  expect(screen.getByRole("button", { name: "Entrando…" })).toBeDisabled();
});
