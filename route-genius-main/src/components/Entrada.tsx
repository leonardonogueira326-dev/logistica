import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { Loader2, LockKeyhole, Radio } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  CHAVE_SESSAO,
  EVENTO_SEM_SESSAO,
  criarPrimeiroAdmin,
  entrar,
  useSessao,
  vigiarSessao,
  type EstadoSessao,
} from "@/lib/auth";

/** Só mostra o sistema para quem entrou com usuário e senha. */
export function PortaoDeEntrada({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const sessao = useSessao();

  useEffect(() => {
    vigiarSessao();
    const venceu = () => void queryClient.invalidateQueries({ queryKey: CHAVE_SESSAO });
    window.addEventListener(EVENTO_SEM_SESSAO, venceu);
    return () => window.removeEventListener(EVENTO_SEM_SESSAO, venceu);
  }, [queryClient]);

  if (sessao.isLoading) {
    return (
      <Moldura>
        <div className="flex items-center justify-center gap-2 py-6 text-sm text-muted-foreground">
          <Loader2 className="h-4 w-4 animate-spin" /> Abrindo…
        </div>
      </Moldura>
    );
  }
  if (sessao.isError || !sessao.data) {
    return (
      <Moldura>
        <p className="text-sm text-muted-foreground">
          Não consegui falar com o sistema. Confira se ele está ligado e tente de novo.
        </p>
        <Button className="mt-4 w-full" onClick={() => void sessao.refetch()}>
          Tentar de novo
        </Button>
      </Moldura>
    );
  }
  if (sessao.data.usuario) return <>{children}</>;
  return <TelaDeEntrada estado={sessao.data} />;
}

function Moldura({ children, titulo }: { children: ReactNode; titulo?: string }) {
  return (
    <div className="flex min-h-screen items-center justify-center bg-sidebar px-4">
      <div className="w-full max-w-sm rounded-xl border border-border bg-card p-6 shadow-lg">
        <div className="mb-5 flex items-center gap-2">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-sidebar-primary">
            <Radio className="h-5 w-5 text-sidebar-primary-foreground" />
          </div>
          <div>
            <div className="text-sm font-bold tracking-tight">SF LOGÍSTICA</div>
            <div className="text-[10px] uppercase tracking-widest text-muted-foreground">
              {titulo ?? "Superfine Steel · expedição"}
            </div>
          </div>
        </div>
        {children}
      </div>
    </div>
  );
}

function TelaDeEntrada({ estado }: { estado: EstadoSessao }) {
  const queryClient = useQueryClient();
  const primeiro = estado.primeiro_acesso;
  const [login, setLogin] = useState("");
  const [nome, setNome] = useState("");
  const [senha, setSenha] = useState("");
  const [confirma, setConfirma] = useState("");
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState(false);

  async function enviar(e: FormEvent) {
    e.preventDefault();
    setErro("");
    if (primeiro && senha !== confirma) {
      setErro("As duas senhas não são iguais.");
      return;
    }
    setEnviando(true);
    try {
      if (primeiro) await criarPrimeiroAdmin({ login, nome, senha });
      else await entrar(login, senha);
      await queryClient.invalidateQueries();
    } catch (err) {
      setErro(err instanceof Error ? err.message : "Não consegui entrar.");
      setSenha("");
      setConfirma("");
    } finally {
      setEnviando(false);
    }
  }

  if (primeiro && !estado.pode_criar_primeiro) {
    return (
      <Moldura titulo="Primeiro acesso">
        <p className="text-sm text-muted-foreground">
          Ainda não há nenhum usuário. O primeiro administrador precisa ser criado no PC onde o
          sistema roda (abrindo <span className="font-mono">localhost:8000</span> lá).
        </p>
      </Moldura>
    );
  }

  return (
    <Moldura titulo={primeiro ? "Primeiro acesso" : "Entrar"}>
      {primeiro && (
        <p className="mb-4 rounded-md bg-muted p-3 text-xs text-muted-foreground">
          Nenhum usuário cadastrado. Crie o administrador: ele cadastra os outros usuários depois,
          na tela Usuários.
        </p>
      )}
      <form onSubmit={enviar} className="space-y-3">
        {primeiro && (
          <div className="space-y-1">
            <Label htmlFor="nome">Nome</Label>
            <Input
              id="nome"
              value={nome}
              onChange={(e) => setNome(e.target.value)}
              required
              autoFocus
            />
          </div>
        )}
        <div className="space-y-1">
          <Label htmlFor="login">Usuário</Label>
          <Input
            id="login"
            value={login}
            onChange={(e) => setLogin(e.target.value)}
            autoComplete="username"
            autoCapitalize="none"
            required
            autoFocus={!primeiro}
          />
        </div>
        <div className="space-y-1">
          <Label htmlFor="senha">Senha</Label>
          <Input
            id="senha"
            type="password"
            value={senha}
            onChange={(e) => setSenha(e.target.value)}
            autoComplete={primeiro ? "new-password" : "current-password"}
            required
          />
        </div>
        {primeiro && (
          <div className="space-y-1">
            <Label htmlFor="confirma">Repita a senha</Label>
            <Input
              id="confirma"
              type="password"
              value={confirma}
              onChange={(e) => setConfirma(e.target.value)}
              autoComplete="new-password"
              required
            />
            <p className="text-[11px] text-muted-foreground">Pelo menos 6 caracteres.</p>
          </div>
        )}
        {erro && <p className="text-sm text-destructive">{erro}</p>}
        <Button type="submit" className="w-full" disabled={enviando}>
          {enviando ? (
            <Loader2 className="h-4 w-4 animate-spin" />
          ) : (
            <LockKeyhole className="h-4 w-4" />
          )}
          {primeiro ? "Criar administrador e entrar" : "Entrar"}
        </Button>
      </form>
    </Moldura>
  );
}
