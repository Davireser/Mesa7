import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, test, vi } from "vitest";

import { BotaoSair } from "./botao-sair";

const roteador = vi.hoisted(() => ({ replace: vi.fn(), refresh: vi.fn() }));
vi.mock("next/navigation", () => ({ useRouter: () => roteador }));

let fetchFalso: ReturnType<typeof vi.fn>;
beforeEach(() => {
  fetchFalso = vi.fn();
  vi.stubGlobal("fetch", fetchFalso);
});

test("encerra a sessão na API e volta para /entrar", async () => {
  fetchFalso.mockResolvedValue(new Response(null, { status: 204 }));
  render(<BotaoSair />);

  await userEvent.click(screen.getByRole("button", { name: "Sair" }));

  await vi.waitFor(() =>
    expect(roteador.replace).toHaveBeenCalledWith("/entrar"),
  );
  expect(roteador.refresh).toHaveBeenCalled();
  expect(fetchFalso).toHaveBeenCalledWith(
    "/api/auth/sair",
    expect.objectContaining({ method: "POST" }),
  );
});

test("se não conseguir sair, avisa e continua na página", async () => {
  fetchFalso.mockRejectedValue(new TypeError("Failed to fetch"));
  render(<BotaoSair />);

  await userEvent.click(screen.getByRole("button", { name: "Sair" }));

  expect(await screen.findByRole("alert")).toHaveTextContent(
    "Não foi possível sair",
  );
  expect(roteador.replace).not.toHaveBeenCalled();
  expect(screen.getByRole("button", { name: "Sair" })).toBeEnabled();
});
