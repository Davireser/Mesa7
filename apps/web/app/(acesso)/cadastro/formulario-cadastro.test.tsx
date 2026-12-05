import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, test, vi } from "vitest";

import { FormularioCadastro } from "./formulario-cadastro";

const roteador = vi.hoisted(() => ({ replace: vi.fn(), refresh: vi.fn() }));
vi.mock("next/navigation", () => ({ useRouter: () => roteador }));

function respostaJson(status: number, corpo: unknown) {
  return new Response(JSON.stringify(corpo), {
    status,
    headers: { "content-type": "application/json" },
  });
}

let fetchFalso: ReturnType<typeof vi.fn>;
beforeEach(() => {
  fetchFalso = vi.fn();
  vi.stubGlobal("fetch", fetchFalso);
});

async function preencher(campos: Partial<Record<string, string>>) {
  const usuario = userEvent.setup();
  render(<FormularioCadastro />);
  const valores = {
    "Nome do restaurante": "Lanchonete da Ana",
    "Seu nome": "Ana Souza",
    "E-mail": "ana@lanche.com.br",
    Senha: "senha-boa-123",
    ...campos,
  };
  for (const [rotulo, valor] of Object.entries(valores)) {
    if (valor) await usuario.type(screen.getByLabelText(rotulo), valor);
  }
  await usuario.click(screen.getByRole("button", { name: "Criar conta" }));
}

describe("FormularioCadastro", () => {
  test("senha usa autocomplete de senha nova", () => {
    render(<FormularioCadastro />);
    expect(screen.getByLabelText("Senha")).toHaveAttribute(
      "autocomplete",
      "new-password",
    );
    expect(screen.getByLabelText("Seu nome")).toHaveAttribute(
      "autocomplete",
      "name",
    );
    expect(screen.getByLabelText("Nome do restaurante")).toHaveAttribute(
      "autocomplete",
      "organization",
    );
  });

  test("valida antes de chamar a API", async () => {
    await preencher({ Senha: "curta" });

    expect(
      await screen.findByText("A senha precisa ter entre 8 e 128 caracteres."),
    ).toBeInTheDocument();
    expect(fetchFalso).not.toHaveBeenCalled();
  });

  test("cria a conta e vai para o painel", async () => {
    fetchFalso.mockResolvedValue(respostaJson(201, {}));

    await preencher({ "Seu nome": "  Ana Souza  " });

    await vi.waitFor(() =>
      expect(roteador.replace).toHaveBeenCalledWith("/painel"),
    );
    const [url, init] = fetchFalso.mock.calls[0];
    expect(url).toBe("/api/cadastro");
    expect(JSON.parse(init.body)).toEqual({
      restaurante_nome: "Lanchonete da Ana",
      nome: "Ana Souza",
      email: "ana@lanche.com.br",
      senha: "senha-boa-123",
    });
    expect(
      screen.getByRole("button", { name: "Criando conta…" }),
    ).toBeDisabled();
  });

  test("mostra conflito de e-mail vindo da API", async () => {
    fetchFalso.mockResolvedValue(
      respostaJson(409, {
        erro: { codigo: "conflito", mensagem: "Este e-mail já está em uso." },
      }),
    );

    await preencher({});

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Este e-mail já está em uso.",
    );
    expect(screen.getByRole("button", { name: "Criar conta" })).toBeEnabled();
  });
});
