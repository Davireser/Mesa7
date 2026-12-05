"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { ErroDaApi } from "./api";

/**
 * Envia um formulário de acesso: mostra o erro da API ou navega ao destino.
 * `concluido` segura o botão desabilitado entre o sucesso e o fim da navegação (sem envio duplo).
 */
export function useEnvio<T>(
  acao: (dados: T) => Promise<unknown>,
  destino: string,
) {
  const roteador = useRouter();
  const [erroGeral, setErroGeral] = useState<string | null>(null);
  const [concluido, setConcluido] = useState(false);

  async function enviar(dados: T) {
    setErroGeral(null);
    try {
      await acao(dados);
    } catch (erro) {
      setErroGeral(
        erro instanceof ErroDaApi ? erro.message : "Algo deu errado.",
      );
      return;
    }
    setConcluido(true);
    roteador.replace(destino);
  }

  return { enviar, erroGeral, concluido };
}
