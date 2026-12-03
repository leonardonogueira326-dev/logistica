import { createFileRoute } from "@tanstack/react-router";
import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { KeyRound, Loader2, UserPlus, Users } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { NOME_PERFIL } from "@/components/MenuUsuario";
import {
  alterarUsuario,
  criarUsuario,
  listarUsuarios,
  useSessao,
  type Perfil,
  type Usuario,
} from "@/lib/auth";

export const Route = createFileRoute("/usuarios")({
  head: () => ({ meta: [{ title: "Usuários" }] }),
  component: UsuariosPage,
});

const CHAVE = ["usuarios"] as const;

function dataHora(iso?: string) {
  if (!iso) return "—";
  const d = new Date(iso);
  return Number.isNaN(d.getTime())
    ? iso
    : d.toLocaleString("pt-BR", {
        day: "2-digit",
        month: "2-digit",
        year: "2-digit",
        hour: "2-digit",
        minute: "2-digit",
      });
}

function SeletorPerfil({
  valor,
  mudar,
  desligado,
}: {
  valor: Perfil;
  mudar: (p: Perfil) => void;
  desligado?: boolean;
}) {
  return (
    <select
      className="h-8 rounded-md border border-input bg-background px-2 text-sm"
      value={valor}
      disabled={desligado}
      onChange={(e) => mudar(e.target.value as Perfil)}
    >
      <option value="OPERADOR">{NOME_PERFIL.OPERADOR}</option>
      <option value="ADMIN">{NOME_PERFIL.ADMIN}</option>
    </select>
  );
}

function UsuariosPage() {
  const queryClient = useQueryClient();
  const eu = useSessao().data?.usuario;
  const lista = useQuery({ queryKey: CHAVE, queryFn: listarUsuarios });
  const [novaSenhaDe, setNovaSenhaDe] = useState<Usuario | null>(null);

  const alterar = useMutation({
    mutationFn: ({
      login,
      dados,
    }: {
      login: string;
      dados: Parameters<typeof alterarUsuario>[1];
    }) => alterarUsuario(login, dados),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: CHAVE }),
    onError: (e: Error) => toast.error(e.message),
  });

  return (
    <div className="mx-auto max-w-5xl space-y-6 p-6">
      <div>
        <h1 className="flex items-center gap-2 text-xl font-semibold">
          <Users className="h-5 w-5" /> Usuários
        </h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Administrador faz tudo, inclusive a Mesa de Comando e esta tela. Operador sobe listas,
          confere e monta os quadros, mas não muda frota, rotas, horários nem usuários.
        </p>
      </div>

      <NovoUsuario />

      <div className="overflow-x-auto rounded-lg border border-border bg-card">
        <table className="w-full text-sm">
          <thead className="border-b border-border text-left text-xs uppercase tracking-wide text-muted-foreground">
            <tr>
              <th className="px-4 py-2">Nome</th>
              <th className="px-4 py-2">Usuário</th>
              <th className="px-4 py-2">Perfil</th>
              <th className="px-4 py-2">Último acesso</th>
              <th className="px-4 py-2">Ativo</th>
              <th className="px-4 py-2" />
            </tr>
          </thead>
          <tbody>
            {lista.isLoading && (
              <tr>
                <td colSpan={6} className="px-4 py-6 text-center text-muted-foreground">
                  <Loader2 className="mx-auto h-4 w-4 animate-spin" />
                </td>
              </tr>
            )}
            {lista.data?.usuarios.map((u) => {
              const souEu = u.login === eu?.login;
              return (
                <tr
                  key={u.login}
                  className={
                    u.ativo
                      ? "border-b border-border last:border-0"
                      : "border-b border-border text-muted-foreground last:border-0"
                  }
                >
                  <td className="px-4 py-2 font-medium">
                    {u.nome}{" "}
                    {souEu && <span className="text-xs text-muted-foreground">(você)</span>}
                  </td>
                  <td className="px-4 py-2 font-mono text-xs">{u.login}</td>
                  <td className="px-4 py-2">
                    <SeletorPerfil
                      valor={u.perfil}
                      desligado={alterar.isPending}
                      mudar={(perfil) => alterar.mutate({ login: u.login, dados: { perfil } })}
                    />
                  </td>
                  <td className="px-4 py-2 text-xs">{dataHora(u.ultimo_acesso)}</td>
                  <td className="px-4 py-2">
                    <Switch
                      checked={u.ativo}
                      disabled={alterar.isPending || souEu}
                      title={souEu ? "Você não pode desativar o próprio usuário" : undefined}
                      onCheckedChange={(ativo) =>
                        alterar.mutate({ login: u.login, dados: { ativo } })
                      }
                    />
                  </td>
                  <td className="px-4 py-2 text-right">
                    <Button variant="outline" size="sm" onClick={() => setNovaSenhaDe(u)}>
                      <KeyRound className="h-3.5 w-3.5" /> Nova senha
                    </Button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <NovaSenha usuario={novaSenhaDe} fechar={() => setNovaSenhaDe(null)} />
    </div>
  );
}

function NovoUsuario() {
  const queryClient = useQueryClient();
  const [nome, setNome] = useState("");
  const [login, setLogin] = useState("");
  const [senha, setSenha] = useState("");
  const [perfil, setPerfil] = useState<Perfil>("OPERADOR");
  const criar = useMutation({
    mutationFn: () => criarUsuario({ nome, login, senha, perfil }),
    onSuccess: ({ usuario }) => {
      toast.success(
        `${usuario.nome} cadastrado. Passe o usuário "${usuario.login}" e a senha para a pessoa.`,
      );
      setNome("");
      setLogin("");
      setSenha("");
      setPerfil("OPERADOR");
      void queryClient.invalidateQueries({ queryKey: CHAVE });
    },
    onError: (e: Error) => toast.error(e.message),
  });

  function enviar(e: FormEvent) {
    e.preventDefault();
    criar.mutate();
  }

  return (
    <form
      onSubmit={enviar}
      className="grid gap-3 rounded-lg border border-border bg-card p-4 md:grid-cols-[1.4fr_1fr_1fr_auto_auto] md:items-end"
    >
      <div className="space-y-1">
        <Label htmlFor="n-nome">Nome</Label>
        <Input id="n-nome" value={nome} onChange={(e) => setNome(e.target.value)} required />
      </div>
      <div className="space-y-1">
        <Label htmlFor="n-login">Usuário</Label>
        <Input
          id="n-login"
          value={login}
          onChange={(e) => setLogin(e.target.value.toLowerCase())}
          placeholder="ex.: maria.silva"
          autoCapitalize="none"
          required
        />
      </div>
      <div className="space-y-1">
        <Label htmlFor="n-senha">Senha inicial (mín. 6)</Label>
        <Input
          id="n-senha"
          type="text"
          value={senha}
          onChange={(e) => setSenha(e.target.value)}
          autoComplete="off"
          required
        />
      </div>
      <div className="space-y-1">
        <Label>Perfil</Label>
        <div>
          <SeletorPerfil valor={perfil} mudar={setPerfil} />
        </div>
      </div>
      <Button type="submit" disabled={criar.isPending}>
        {criar.isPending ? (
          <Loader2 className="h-4 w-4 animate-spin" />
        ) : (
          <UserPlus className="h-4 w-4" />
        )}
        Cadastrar
      </Button>
    </form>
  );
}

function NovaSenha({ usuario, fechar }: { usuario: Usuario | null; fechar: () => void }) {
  const [senha, setSenha] = useState("");
  const salvar = useMutation({
    mutationFn: () => alterarUsuario(usuario!.login, { senha }),
    onSuccess: () => {
      toast.success(`Senha de ${usuario?.nome} trocada. Ele precisa entrar de novo.`);
      setSenha("");
      fechar();
    },
    onError: (e: Error) => toast.error(e.message),
  });
  return (
    <Dialog open={!!usuario} onOpenChange={(v) => !v && (setSenha(""), fechar())}>
      <DialogContent className="max-w-sm">
        <DialogHeader>
          <DialogTitle>Nova senha para {usuario?.nome}</DialogTitle>
        </DialogHeader>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            salvar.mutate();
          }}
          className="space-y-3"
        >
          <div className="space-y-1">
            <Label htmlFor="ns">Senha nova (mín. 6)</Label>
            <Input
              id="ns"
              type="text"
              value={senha}
              onChange={(e) => setSenha(e.target.value)}
              autoComplete="off"
              required
              autoFocus
            />
          </div>
          <DialogFooter>
            <Button type="submit" disabled={salvar.isPending}>
              Salvar
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
