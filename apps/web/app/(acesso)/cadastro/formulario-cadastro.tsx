"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";

import { AvisoErro } from "@/components/aviso-erro";
import { Botao } from "@/components/botao";
import { Campo } from "@/components/campo";
import { cadastrar } from "@/lib/autenticacao";
import { esquemaCadastro, type DadosCadastro } from "@/lib/esquemas";
import { useEnvio } from "@/lib/use-envio";

export function FormularioCadastro() {
  const { enviar, erroGeral, concluido } = useEnvio(cadastrar, "/painel");
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<DadosCadastro>({ resolver: zodResolver(esquemaCadastro) });
  const ocupado = isSubmitting || concluido;

  return (
    <form
      onSubmit={handleSubmit(enviar)}
      noValidate
      className="flex flex-col gap-4"
    >
      <AvisoErro mensagem={erroGeral} />
      <Campo
        rotulo="Nome do restaurante"
        autoComplete="organization"
        erro={errors.restaurante_nome?.message}
        {...register("restaurante_nome")}
      />
      <Campo
        rotulo="Seu nome"
        autoComplete="name"
        erro={errors.nome?.message}
        {...register("nome")}
      />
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
        autoComplete="new-password"
        erro={errors.senha?.message}
        {...register("senha")}
      />
      <Botao type="submit" disabled={ocupado}>
        {ocupado ? "Criando conta…" : "Criar conta"}
      </Botao>
    </form>
  );
}
