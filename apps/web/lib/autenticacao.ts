import { chamarApi } from "./api";
import type { DadosCadastro, DadosLogin } from "./esquemas";

export type Papel = "dono" | "gerente" | "atendente" | "entregador";

/** Espelha SessaoSaida da API (apps/api/.../autenticacao/schemas.py). */
export type Sessao = {
  usuario: { id: string; nome: string; email: string; papel: Papel };
  restaurante: { id: string; nome: string; slug: string };
};

export function entrar(dados: DadosLogin) {
  return chamarApi<Sessao>("/auth/login", { metodo: "POST", corpo: dados });
}

export function cadastrar(dados: DadosCadastro) {
  return chamarApi<Sessao>("/cadastro", { metodo: "POST", corpo: dados });
}

export function sair() {
  return chamarApi<void>("/auth/sair", { metodo: "POST" });
}
