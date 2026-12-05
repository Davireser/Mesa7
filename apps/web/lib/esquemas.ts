/**
 * Validação dos formulários de acesso.
 *
 * Espelha as regras do domínio (apps/api/.../usuarios/regras.py e restaurantes/regras.py) só para
 * dar retorno imediato: quem decide é sempre a API.
 */
import { z } from "zod";

const SENHA_MIN = 8;
const SENHA_MAX = 128;
const NOME_MIN = 2;
const NOME_MAX = 100;

const email = z
  .string()
  .trim()
  .pipe(z.email({ error: "Informe um e-mail válido." }));

function nome(mensagem: string) {
  return z
    .string()
    .trim()
    .min(NOME_MIN, { error: mensagem })
    .max(NOME_MAX, { error: mensagem });
}

const mensagemSenha = `A senha precisa ter entre ${SENHA_MIN} e ${SENHA_MAX} caracteres.`;

export const esquemaLogin = z.object({
  email,
  // Sem regra de tamanho: se a regra mudar, contas antigas continuam entrando.
  senha: z.string().min(1, { error: "Informe a senha." }),
});

export const esquemaCadastro = z.object({
  restaurante_nome: nome(
    `O nome do restaurante precisa ter entre ${NOME_MIN} e ${NOME_MAX} caracteres.`,
  ),
  nome: nome(`O nome precisa ter entre ${NOME_MIN} e ${NOME_MAX} caracteres.`),
  email,
  senha: z
    .string()
    .min(SENHA_MIN, { error: mensagemSenha })
    .max(SENHA_MAX, { error: mensagemSenha })
    .refine((s) => s.trim().length > 0, {
      error: "A senha não pode ser só espaços.",
    }),
});

export type DadosLogin = z.infer<typeof esquemaLogin>;
export type DadosCadastro = z.infer<typeof esquemaCadastro>;
