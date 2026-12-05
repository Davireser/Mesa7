/**
 * Cliente da API do Mesa 7.
 *
 * O navegador fala com `/api/*`, que o Next reescreve para a API (ver next.config.ts e ADR 0004).
 * Assim o cookie de sessão é da mesma origem: sem CORS e sem cookie de terceiros.
 */

const MENSAGEM_GENERICA = "Algo deu errado. Tente de novo em instantes.";
const MENSAGEM_SEM_CONEXAO =
  "Sem conexão com o servidor. Verifique sua internet.";

export class ErroDaApi extends Error {
  readonly status: number;
  readonly codigo: string;
  readonly segundosParaTentarDeNovo: number | undefined;

  constructor(
    status: number,
    codigo: string,
    mensagem: string,
    segundosParaTentarDeNovo?: number,
  ) {
    super(mensagem);
    this.name = "ErroDaApi";
    this.status = status;
    this.codigo = codigo;
    this.segundosParaTentarDeNovo = segundosParaTentarDeNovo;
  }
}

type ErroPadrao = { erro: { codigo: string; mensagem: string } };

function ehErroPadrao(corpo: unknown): corpo is ErroPadrao {
  if (typeof corpo !== "object" || corpo === null || !("erro" in corpo))
    return false;
  const erro = (corpo as { erro: unknown }).erro;
  return (
    typeof erro === "object" &&
    erro !== null &&
    typeof (erro as { codigo?: unknown }).codigo === "string" &&
    typeof (erro as { mensagem?: unknown }).mensagem === "string"
  );
}

function lerRetryAfter(resposta: Response): number | undefined {
  const valor = Number(resposta.headers.get("retry-after"));
  return Number.isFinite(valor) && valor > 0 ? valor : undefined;
}

/** Converte uma resposta da API no corpo (sucesso) ou em ErroDaApi (falha). */
export async function interpretarResposta<T>(resposta: Response): Promise<T> {
  if (resposta.status === 204) return undefined as T;

  const corpo: unknown = await resposta.json().catch(() => undefined);
  if (resposta.ok) return corpo as T;

  // Só mostramos a mensagem da API quando ela vem no formato padrão (feito para o usuário ler);
  // qualquer outra coisa (HTML de proxy, validação crua do FastAPI) vira mensagem genérica.
  if (ehErroPadrao(corpo)) {
    throw new ErroDaApi(
      resposta.status,
      corpo.erro.codigo,
      corpo.erro.mensagem,
      lerRetryAfter(resposta),
    );
  }
  throw new ErroDaApi(resposta.status, "erro_inesperado", MENSAGEM_GENERICA);
}

type Opcoes = {
  metodo?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  corpo?: unknown;
};

/** Chama a API a partir do navegador. */
export async function chamarApi<T>(
  caminho: string,
  { metodo = "GET", corpo }: Opcoes = {},
) {
  let resposta: Response;
  try {
    resposta = await fetch(`/api${caminho}`, {
      method: metodo,
      headers:
        corpo === undefined ? {} : { "content-type": "application/json" },
      body: corpo === undefined ? undefined : JSON.stringify(corpo),
      credentials: "same-origin",
    });
  } catch {
    throw new ErroDaApi(0, "sem_conexao", MENSAGEM_SEM_CONEXAO);
  }
  return interpretarResposta<T>(resposta);
}
