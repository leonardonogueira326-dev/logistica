import { useState, type FormEvent } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { KeyRound, LogOut, UserCircle2 } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { sair, trocarMinhaSenha, useSessao } from "@/lib/auth";

export const NOME_PERFIL = { ADMIN: "Administrador", OPERADOR: "Operador" } as const;

/** Quem está logado, trocar a própria senha e sair. */
export function MenuUsuario() {
  const queryClient = useQueryClient();
  const usuario = useSessao().data?.usuario;
  const [trocando, setTrocando] = useState(false);
  if (!usuario) return null;

  async function fazerSair() {
    try {
      await sair();
    } finally {
      queryClient.clear();
      window.location.href = "/";
    }
  }

  return (
    <>
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <button
            type="button"
            className="inline-flex h-9 items-center gap-2 rounded-md border border-border bg-card px-2.5 text-xs hover:bg-muted"
            title="Usuário logado"
          >
            <UserCircle2 className="h-4 w-4 text-muted-foreground" />
            <span className="hidden max-w-[10rem] truncate font-medium sm:inline">
              {usuario.nome}
            </span>
          </button>
        </DropdownMenuTrigger>
        <DropdownMenuContent align="end" className="w-56">
          <DropdownMenuLabel>
            <div className="text-sm">{usuario.nome}</div>
            <div className="text-xs font-normal text-muted-foreground">
              {usuario.login} · {NOME_PERFIL[usuario.perfil] ?? usuario.perfil}
            </div>
          </DropdownMenuLabel>
          <DropdownMenuSeparator />
          <DropdownMenuItem onSelect={() => setTrocando(true)}>
            <KeyRound className="h-4 w-4" /> Trocar minha senha
          </DropdownMenuItem>
          <DropdownMenuItem onSelect={() => void fazerSair()}>
            <LogOut className="h-4 w-4" /> Sair
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
      <TrocarSenha aberto={trocando} fechar={() => setTrocando(false)} />
    </>
  );
}

function TrocarSenha({ aberto, fechar }: { aberto: boolean; fechar: () => void }) {
  const [atual, setAtual] = useState("");
  const [nova, setNova] = useState("");
  const [confirma, setConfirma] = useState("");
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState(false);

  function limpar() {
    setAtual("");
    setNova("");
    setConfirma("");
    setErro("");
  }

  async function enviar(e: FormEvent) {
    e.preventDefault();
    setErro("");
    if (nova !== confirma) {
      setErro("As duas senhas novas não são iguais.");
      return;
    }
    setEnviando(true);
    try {
      await trocarMinhaSenha(atual, nova);
      toast.success(
        "Senha trocada. Outros computadores onde você estava logado vão pedir a senha de novo.",
      );
      limpar();
      fechar();
    } catch (err) {
      setErro(err instanceof Error ? err.message : "Não consegui trocar a senha.");
    } finally {
      setEnviando(false);
    }
  }

  return (
    <Dialog
      open={aberto}
      onOpenChange={(v) => {
        if (!v) {
          limpar();
          fechar();
        }
      }}
    >
      <DialogContent className="max-w-sm">
        <DialogHeader>
          <DialogTitle>Trocar minha senha</DialogTitle>
        </DialogHeader>
        <form onSubmit={enviar} className="space-y-3">
          <div className="space-y-1">
            <Label htmlFor="senha-atual">Senha atual</Label>
            <Input
              id="senha-atual"
              type="password"
              value={atual}
              onChange={(e) => setAtual(e.target.value)}
              autoComplete="current-password"
              required
            />
          </div>
          <div className="space-y-1">
            <Label htmlFor="senha-nova">Senha nova (mínimo 6)</Label>
            <Input
              id="senha-nova"
              type="password"
              value={nova}
              onChange={(e) => setNova(e.target.value)}
              autoComplete="new-password"
              required
            />
          </div>
          <div className="space-y-1">
            <Label htmlFor="senha-confirma">Repita a senha nova</Label>
            <Input
              id="senha-confirma"
              type="password"
              value={confirma}
              onChange={(e) => setConfirma(e.target.value)}
              autoComplete="new-password"
              required
            />
          </div>
          {erro && <p className="text-sm text-destructive">{erro}</p>}
          <DialogFooter>
            <Button type="submit" disabled={enviando}>
              Trocar senha
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
