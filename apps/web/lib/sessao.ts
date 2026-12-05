import "server-only";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { cache } from "react";

import { interpretarResposta, ErroDaApi } from "./api";
import type { Sessao } from "./autenticacao";
import { urlDaApi } from "./config-servidor";
import { NOME_DO_COOKIE } from "./nome-do-cookie";

/**
 * Data Access Layer: a checagem de verdade. Pergunta à API quem é o dono do cookie.
 * `cache` evita repetir a chamada quando vários componentes da mesma requisição pedem a sessão.
 * Sem `use cache: private` de propósito: depois de sair, nada da sessão antiga pode sobrar.
 */
export const obterSessao = cache(async (): Promise<Sessao> => {
  const token = (await cookies()).get(NOME_DO_COOKIE)?.value;
  if (!token) redirect("/entrar");

  const resposta = await fetch(`${urlDaApi()}/auth/eu`, {
    headers: { cookie: `${NOME_DO_COOKIE}=${token}` },
    cache: "no-store",
  });
  try {
    return await interpretarResposta<Sessao>(resposta);
  } catch (erro) {
    // Só 401 significa "sessão inválida". API fora do ar não pode deslogar ninguém.
    if (erro instanceof ErroDaApi && erro.status === 401) redirect("/entrar");
    throw erro;
  }
});
