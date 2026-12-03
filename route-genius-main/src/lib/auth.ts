import { useQuery } from "@tanstack/react-query";

/** Usuário logado (nunca traz a senha). Mesmo modelo do SteelFlow. */
export type Perfil = "ADMIN" | "OPERADOR";

export interface Usuario {
  login: string;
  nome: string;
  perfil: Perfil;
  ativo: boolean;
  criado_em?: string;
  ultimo_acesso?: string;
}

export interface EstadoSessao {
  usuario: Usuario | null;
  /** Nenhum usuário cadastrado ainda. */
  primeiro_acesso: boolean;
  /** Este navegador está no PC do sistema e pode criar o primeiro administrador. */
  pode_criar_primeiro: boolean;
}

/** Disparado quando a API responde 401 (sessão venceu): a tela de entrada volta. */
export const EVENTO_SEM_SESSAO = "logistica:sem-sessao";

async function chamar<T>(caminho: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`/api${caminho}`, {
    ...init,
    headers: init?.body ? { "Content-Type": "application/json", ...init?.headers } : init?.headers,
  });
  if (!res.ok) {
    let detalhe = res.statusText;
    try {
      const corpo = await res.json();
      detalhe =
        typeof corpo.detail === "string" ? corpo.detail : JSON.stringify(corpo.detail ?? corpo);
    } catch {
      /* resposta sem JSON */
    }
    throw new Error(detalhe);
  }
  return res.json() as Promise<T>;
}

export const CHAVE_SESSAO = ["auth-eu"] as const;

export function useSessao() {
  return useQuery({
    queryKey: CHAVE_SESSAO,
    queryFn: () => chamar<EstadoSessao>("/auth/eu"),
    staleTime: 60_000,
    refetchInterval: 5 * 60_000,
    retry: 1,
  });
}

export function entrar(login: string, senha: string) {
  return chamar<{ usuario: Usuario }>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ login, senha }),
  });
}

export function sair() {
  return chamar<{ ok: boolean }>("/auth/sair", { method: "POST" });
}

export function criarPrimeiroAdmin(dados: { login: string; nome: string; senha: string }) {
  return chamar<{ usuario: Usuario }>("/auth/primeiro-admin", {
    method: "POST",
    body: JSON.stringify(dados),
  });
}

export function trocarMinhaSenha(senha_atual: string, senha_nova: string) {
  return chamar<{ usuario: Usuario }>("/auth/senha", {
    method: "POST",
    body: JSON.stringify({ senha_atual, senha_nova }),
  });
}

export function listarUsuarios() {
  return chamar<{ usuarios: Usuario[] }>("/usuarios");
}

export function criarUsuario(dados: {
  login: string;
  nome: string;
  senha: string;
  perfil: Perfil;
}) {
  return chamar<{ usuario: Usuario }>("/usuarios", { method: "POST", body: JSON.stringify(dados) });
}

export function alterarUsuario(
  login: string,
  dados: Partial<{ nome: string; perfil: Perfil; ativo: boolean; senha: string }>,
) {
  return chamar<{ usuario: Usuario }>(`/usuarios/${encodeURIComponent(login)}`, {
    method: "PATCH",
    body: JSON.stringify(dados),
  });
}

/** Toda chamada da API que voltar 401 avisa a tela (fetch global, um lugar só). */
export function vigiarSessao() {
  if (typeof window === "undefined") return;
  const w = window as unknown as { __vigiaSessao?: boolean };
  if (w.__vigiaSessao) return;
  w.__vigiaSessao = true;
  const original = window.fetch.bind(window);
  window.fetch = async (...args: Parameters<typeof fetch>) => {
    const res = await original(...args);
    if (res.status === 401) {
      const alvo =
        typeof args[0] === "string" ? args[0] : args[0] instanceof URL ? args[0].href : args[0].url;
      if (alvo.includes("/api/") && !alvo.includes("/api/auth/")) {
        window.dispatchEvent(new Event(EVENTO_SEM_SESSAO));
      }
    }
    return res;
  };
}
