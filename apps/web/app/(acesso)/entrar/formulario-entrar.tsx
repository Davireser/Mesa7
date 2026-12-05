"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";

import { AvisoErro } from "@/components/aviso-erro";
import { Botao } from "@/components/botao";
import { Campo } from "@/components/campo";
import { entrar } from "@/lib/autenticacao";
import { esquemaLogin, type DadosLogin } from "@/lib/esquemas";
import { useEnvio } from "@/lib/use-envio";

export function FormularioEntrar() {
  const { enviar, erroGeral, concluido } = useEnvio(entrar, "/painel");
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<DadosLogin>({ resolver: zodResolver(esquemaLogin) });
  const ocupado = isSubmitting || concluido;

  return (
    <form
      onSubmit={handleSubmit(enviar)}
      noValidate
      className="flex flex-col gap-4"
    >
      <AvisoErro mensagem={erroGeral} />
      <Campo
        rotulo="E-mail"
        type="email"
        autoComplete="email"
        inputMode="email"
        erro={errors.email?.message}
        {...register("email")}
      />
      <Campo
        rotulo="Senha"
        type="password"
        autoComplete="current-password"
        erro={errors.senha?.message}
        {...register("senha")}
      />
      <Botao type="submit" disabled={ocupado}>
        {ocupado ? "Entrando…" : "Entrar"}
      </Botao>
    </form>
  );
}
