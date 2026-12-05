import { NextResponse, type NextRequest } from "next/server";

import { NOME_DO_COOKIE } from "@/lib/nome-do-cookie";

/**
 * Checagem otimista: sem cookie de sessão, nem renderiza o painel.
 * Não valida o token (isso é da DAL, em lib/sessao.ts); só evita trabalho e piscar de tela.
 */
export function proxy(request: NextRequest) {
  if (!request.cookies.get(NOME_DO_COOKIE)?.value) {
    return NextResponse.redirect(new URL("/entrar", request.url));
  }
  return NextResponse.next();
}

export const config = {
  matcher: "/painel/:path*",
};
