import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { getStoredSessionId, setStoredSessionId } from "@/hooks/useLogisticaSession";
import { Link, useRouterState } from "@tanstack/react-router";
import type { ReactNode } from "react";
import {
  LayoutDashboard,
  Settings2,
  Upload,
  ClipboardCheck,
  TruckIcon,
  Radio,
  PanelLeftClose,
  PanelLeftOpen,
  Users,
  ShieldAlert,
  Menu,
  Search,
} from "lucide-react";
import { Sheet, SheetContent, SheetTitle } from "@/components/ui/sheet";
import { MenuUsuario } from "@/components/MenuUsuario";
import { useSessao } from "@/lib/auth";
import { cn } from "@/lib/utils";
import { HistoricoSearch } from "@/components/HistoricoSearch";

const navItems = [
  { to: "/", label: "Resumo Executivo", icon: LayoutDashboard, soAdmin: false },
  { to: "/setup", label: "Mesa de Comando", icon: Settings2, soAdmin: true },
  { to: "/upload", label: "Upload & Processamento", icon: Upload, soAdmin: false },
  { to: "/pendencias", label: "Conferência", icon: ClipboardCheck, soAdmin: false },
  { to: "/roteirizar", label: "Roteirizar", icon: TruckIcon, soAdmin: false },
  { to: "/usuarios", label: "Usuários", icon: Users, soAdmin: true },
] as const;

const SO_ADMIN = new Set<string>(navItems.filter((i) => i.soAdmin).map((i) => i.to));

function SoAdministrador() {
  return (
    <div className="flex h-full items-center justify-center p-10">
      <div className="max-w-sm text-center">
        <ShieldAlert className="mx-auto h-8 w-8 text-muted-foreground" />
        <h2 className="mt-3 font-semibold">Só administrador</h2>
        <p className="mt-1 text-sm text-muted-foreground">
          Esta tela muda a configuração do sistema. Peça a um administrador.
        </p>
      </div>
    </div>
  );
}

/** Status REAL da IA local (Ollama), consultado na API a cada minuto. */
function StatusIA() {
  const { data } = useQuery({
    queryKey: ["ia-status"],
    queryFn: async () => {
      const r = await fetch("/api/ia/status");
      return (await r.json()) as { online: boolean; modelo: string; mensagem: string };
    },
    refetchInterval: 60_000,
    retry: false,
  });
  const online = !!data?.online;
  return (
    <div
      title={data?.mensagem ?? "Verificando IA local…"}
      className={cn(
        "flex items-center gap-2 px-3 py-1.5 rounded-md border text-xs font-medium",
        online
          ? "bg-success/10 border-success/30 text-success"
          : "bg-muted border-border text-muted-foreground",
      )}
    >
      <span
        className={cn(
          "inline-flex rounded-full h-2 w-2",
          online ? "bg-success" : "bg-muted-foreground/50",
        )}
      />
      {data ? (online ? "IA local: ativa" : "IA local: desligada") : "IA local…"}
    </div>
  );
}

type StatusSinc = {
  ligado: boolean;
  estado: string;
  quando: string;
  mensagem: string;
  rodando: boolean;
};

function useStatusSincronizacao() {
  return useQuery({
    queryKey: ["sincronizacao"],
    queryFn: async () => {
      const r = await fetch("/api/sincronizacao");
      return (await r.json()) as StatusSinc;
    },
    refetchInterval: 60_000,
    retry: false,
  });
}

function useSincronizarAgora() {
  const qc = useQueryClient();
  const [rodando, setRodando] = useState(false);
  const [erro, setErro] = useState("");
  const sincronizar = async () => {
    setRodando(true);
    setErro("");
    try {
      const r = await fetch("/api/sincronizacao", { method: "POST" });
      const corpo = await r.json();
      if (!r.ok) setErro(corpo?.detail ?? "Não foi possível sincronizar.");
      if (corpo?.estado !== undefined) qc.setQueryData(["sincronizacao"], corpo);
      await qc.invalidateQueries(); // quadro, conferência… com o que veio do outro PC
    } catch {
      setErro("Não foi possível sincronizar.");
    } finally {
      setRodando(false);
    }
  };
  return { sincronizar, rodando, erro };
}

/** Selo no topo: quando sincronizou + botão "Sincronizar agora". */
function StatusSincronizacao() {
  const { data } = useStatusSincronizacao();
  const { sincronizar, rodando, erro } = useSincronizarAgora();
  if (!data?.ligado) return null;
  const ok = data.estado === "OK";
  const problema = data.estado === "ERRO" || data.estado === "CONFLITO";
  return (
    <div className="flex items-center gap-1.5">
      <div
        title={erro || data.mensagem || "Sincronização dos dados entre os PCs"}
        className={cn(
          "flex items-center gap-2 px-3 py-1.5 rounded-md border text-xs font-medium",
          ok && "bg-success/10 border-success/30 text-success",
          problema && "bg-destructive/10 border-destructive/30 text-destructive",
          !ok && !problema && "bg-muted border-border text-muted-foreground",
        )}
      >
        <span
          className={cn(
            "inline-flex rounded-full h-2 w-2",
            ok ? "bg-success" : problema ? "bg-destructive" : "bg-muted-foreground/50",
          )}
        />
        {rodando || data.rodando
          ? "Sincronizando…"
          : ok
            ? `Sincronizado ${data.quando.split(" ").pop() ?? ""}`
            : problema
              ? "Sincronização com problema"
              : "Sincronização: ainda não rodou"}
      </div>
      <button
        type="button"
        disabled={rodando || data.rodando}
        onClick={() => void sincronizar()}
        title="Envia os dados deste PC e recebe os do outro"
        className="rounded-md border px-2 py-1.5 text-xs font-medium hover:bg-muted disabled:opacity-50"
      >
        {rodando ? "…" : "Sincronizar agora"}
      </button>
    </div>
  );
}

/** Faixa vermelha quando a última sincronização falhou: os dados deste PC não foram para o outro. */
function AvisoSincronizacao() {
  const { data } = useStatusSincronizacao();
  const { sincronizar, rodando } = useSincronizarAgora();
  if (!data?.ligado || (data.estado !== "ERRO" && data.estado !== "CONFLITO")) return null;
  const erro = data.estado === "ERRO";
  return (
    <div
      className={cn(
        "flex items-center gap-3 border-b px-6 py-2 text-sm",
        erro
          ? "border-destructive/40 bg-destructive/10 text-destructive"
          : "border-amber-500/40 bg-amber-500/15 text-amber-900",
      )}
    >
      <span className="flex-1">
        <b>{erro ? "A sincronização falhou" : "Sincronizou com conflito"}</b> ({data.quando}) —{" "}
        {data.mensagem} {erro && "O outro PC não está vendo o que foi feito aqui."}
      </span>
      <button
        type="button"
        disabled={rodando}
        onClick={() => void sincronizar()}
        className="shrink-0 rounded-md border border-current px-3 py-1 font-semibold disabled:opacity-50"
      >
        {rodando ? "Sincronizando…" : "Tentar de novo"}
      </button>
    </div>
  );
}

type Versao = {
  rodando: string;
  no_disco: string;
  github: string;
  desatualizado: boolean;
  /** Ligado pelo vigia: atualiza e reinicia sozinho */
  vigia?: boolean;
  atras_do_github: boolean;
  atualizacao: { estado: string; quando: string; mensagem: string };
};

function useVersao() {
  return useQuery({
    queryKey: ["versao"],
    queryFn: async () => {
      const r = await fetch("/api/versao");
      return (await r.json()) as Versao;
    },
    refetchInterval: 60_000,
    retry: false,
  });
}

/** Selo no topo: este PC está com o mesmo código do GitHub? */
function SeloVersao() {
  const { data } = useVersao();
  if (!data?.rodando) return null;
  const igual = !!data.github && !data.atras_do_github && !data.desatualizado;
  const velho = data.atras_do_github || data.desatualizado || data.atualizacao.estado === "ERRO";
  return (
    <div
      title={
        igual
          ? `Este PC está com a mesma versão do GitHub (${data.rodando}).`
          : velho
            ? `Este PC roda ${data.rodando}; o GitHub tem ${data.github || "?"}.`
            : "Ainda não consegui conferir com o GitHub."
      }
      className={cn(
        "flex items-center gap-2 px-3 py-1.5 rounded-md border text-xs font-medium",
        igual && "bg-success/10 border-success/30 text-success",
        velho && "bg-destructive/10 border-destructive/30 text-destructive",
        !igual && !velho && "bg-muted border-border text-muted-foreground",
      )}
    >
      <span
        className={cn(
          "inline-flex rounded-full h-2 w-2",
          igual ? "bg-success" : velho ? "bg-destructive" : "bg-muted-foreground/50",
        )}
      />
      {igual ? "Versão em dia" : velho ? "Versão antiga" : "Versão: conferindo…"}
    </div>
  );
}

/** Faixa de aviso quando o código deste PC ficou para trás. */
function AvisoVersao() {
  const { data } = useVersao();
  // O servidor reiniciou com outra versão (atualização automática): recarrega a tela sozinho
  const primeira = useRef("");
  useEffect(() => {
    if (!data?.rodando) return;
    if (!primeira.current) primeira.current = data.rodando;
    else if (primeira.current !== data.rodando) window.location.reload();
  }, [data?.rodando]);
  if (!data) return null;
  const erro = data.atualizacao?.estado === "ERRO";
  if (!erro && !data.desatualizado && !data.atras_do_github) return null;
  return (
    <div className="border-b border-destructive/40 bg-destructive/10 px-6 py-2 text-sm text-destructive">
      {erro ? (
        <>
          <b>Não consegui atualizar o código deste PC</b> ({data.atualizacao.quando}) — você está
          usando uma versão antiga. Feche a janela preta e abra o <b>iniciar.bat</b> de novo; se
          continuar, chame o Claude (detalhes em logs\codigo.log).
        </>
      ) : data.vigia ? (
        <>
          <b>Tem uma versão nova do sistema.</b> Ele vai se atualizar sozinho em instantes, assim
          que você parar de mexer por uns minutos — a tela recarrega sozinha.
        </>
      ) : (
        <>
          <b>Tem uma versão nova do sistema.</b> Feche a janela preta e abra o <b>iniciar.bat</b> de
          novo (depois Ctrl+F5) — até lá você está usando a versão antiga.
        </>
      )}
    </div>
  );
}

type Quadro = {
  session_id: string;
  data_referencia: string;
  solicitacoes: string[];
  linhas: number;
  conferido: boolean;
  quadro_montado: boolean;
};

function dataBR(iso: string) {
  const m = iso.match(/^(\d{4})-(\d{2})-(\d{2})/);
  return m ? `${m[3]}/${m[2]}/${m[1]}` : iso || "sem data";
}

/**
 * Quadro do dia aberto neste PC. Os quadros ficam no SERVIDOR: qualquer PC
 * escolhe aqui e vê o mesmo quadro. Sem quadro escolhido, abre o mais recente.
 */
function QuadroDoDia() {
  const { data: quadros } = useQuery({
    queryKey: ["quadros"],
    queryFn: async () => {
      const r = await fetch("/api/sessions?limite=15");
      return (await r.json()) as Quadro[];
    },
    refetchInterval: 60_000,
  });
  const atual = getStoredSessionId();
  useEffect(() => {
    // Quadro guardado neste navegador não existe mais no servidor (ex.: sistema limpo)
    if (atual && quadros && !quadros.some((x) => x.session_id === atual)) {
      localStorage.removeItem("sf_logistica_session_id");
      if (quadros.length) setStoredSessionId(quadros[0].session_id);
      window.location.reload();
      return;
    }
    if (!atual && quadros && quadros.length) {
      setStoredSessionId(quadros[0].session_id);
      window.location.reload();
    }
  }, [atual, quadros]);
  const abrir = (id: string) => {
    setStoredSessionId(id);
    window.location.reload();
  };
  const q = quadros?.find((x) => x.session_id === atual);
  const rotulo = (x: Quadro) =>
    `${dataBR(x.data_referencia)}${x.solicitacoes.length ? ` · sol. ${x.solicitacoes.map((s) => s.replace(/^0+/, "")).join(", ")}` : ""}`;
  return (
    <select
      className="h-8 w-full max-w-[300px] rounded-md border border-border bg-card px-2 text-xs"
      title="Quadro do dia (fica no servidor — outro PC pode abrir o mesmo)"
      value={atual ?? ""}
      onChange={(e) => e.target.value && abrir(e.target.value)}
    >
      {!q && (
        <option value="">
          {quadros?.length ? "Escolher quadro do dia…" : "Nenhum quadro ainda"}
        </option>
      )}
      {(quadros ?? []).map((x) => (
        <option key={x.session_id} value={x.session_id}>
          Quadro {rotulo(x)} · {x.linhas} linhas{x.quadro_montado ? "" : " · não montado"}
        </option>
      ))}
    </select>
  );
}

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = useRouterState({ select: (s) => s.location.pathname });
  const admin = useSessao().data?.usuario?.perfil === "ADMIN";
  const itensVisiveis = navItems.filter((i) => admin || !i.soAdmin);
  const bloqueada = !admin && SO_ADMIN.has(pathname.replace(/\/$/, "") || "/");
  // A página-base do modo servidor é pré-gerada em "/": depois de abrir, o menu
  // é redesenhado (key) para marcar a tela certa.
  const [montado, setMontado] = useState(false);
  useEffect(() => setMontado(true), []);
  // Barra lateral: o usuário esconde/mostra; a escolha fica guardada neste navegador.
  const [menuOculto, setMenuOculto] = useState(false);
  useEffect(() => {
    try {
      setMenuOculto(localStorage.getItem("sf_menu_oculto") === "1");
    } catch {
      /* navegador sem armazenamento: começa aberta */
    }
  }, []);
  const alternarMenu = () => {
    setMenuOculto((v) => {
      try {
        localStorage.setItem("sf_menu_oculto", v ? "0" : "1");
      } catch {
        /* sem armazenamento: vale só até recarregar */
      }
      return !v;
    });
  };

  // Celular e tablet (abaixo de 1024 px): o menu vira gaveta e o topo fica compacto.
  const [gavetaAberta, setGavetaAberta] = useState(false);
  const [buscaAberta, setBuscaAberta] = useState(false);
  useEffect(() => {
    setGavetaAberta(false);
    setBuscaAberta(false);
  }, [pathname]);

  const menu = (
    <>
      <div className="px-6 py-5 border-b border-sidebar-border">
        <div className="flex items-center gap-2">
          <div className="w-9 h-9 rounded-lg bg-sidebar-primary flex items-center justify-center">
            <Radio className="w-5 h-5 text-sidebar-primary-foreground" />
          </div>
          <div>
            <div className="font-bold text-sm tracking-tight">SF LOGÍSTICA</div>
            <div className="text-[10px] uppercase tracking-widest text-sidebar-foreground/60">
              Roteirização IA
            </div>
          </div>
        </div>
      </div>
      <nav key={montado ? pathname : "pre"} className="flex-1 px-3 py-4 space-y-1">
        <div className="px-3 pb-2 text-[10px] uppercase tracking-widest text-sidebar-foreground/50">
          Operação
        </div>
        {itensVisiveis.map((item) => {
          const active = pathname === item.to;
          const Icon = item.icon;
          return (
            <Link
              key={item.to}
              to={item.to}
              className={cn(
                "flex items-center gap-3 px-3 py-2.5 rounded-md text-sm transition-colors",
                active
                  ? "bg-sidebar-primary text-sidebar-primary-foreground font-medium"
                  : "text-sidebar-foreground/80 hover:bg-sidebar-accent hover:text-sidebar-accent-foreground",
              )}
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span>{item.label}</span>
            </Link>
          );
        })}
      </nav>
      <div className="px-4 py-4 border-t border-sidebar-border text-xs">
        <div className="font-semibold">Superfine Steel</div>
        <div className="text-sidebar-foreground/60">Logística · expedição</div>
      </div>
    </>
  );

  return (
    <div className="flex min-h-screen w-full bg-background text-foreground">
      <aside
        className={cn(
          "hidden w-64 shrink-0 flex-col bg-sidebar text-sidebar-foreground border-r border-sidebar-border",
          !menuOculto && "lg:flex",
        )}
      >
        {menu}
      </aside>

      <Sheet open={gavetaAberta} onOpenChange={setGavetaAberta}>
        <SheetContent
          side="left"
          className="flex w-72 max-w-[85vw] flex-col gap-0 border-sidebar-border bg-sidebar p-0 text-sidebar-foreground lg:hidden"
        >
          <SheetTitle className="sr-only">Menu</SheetTitle>
          {menu}
          <div className="flex flex-wrap gap-2 border-t border-sidebar-border bg-card p-3 text-foreground lg:hidden">
            <StatusIA />
            <SeloVersao />
            <StatusSincronizacao />
          </div>
        </SheetContent>
      </Sheet>

      <div className="flex-1 flex flex-col min-w-0">
        <AvisoVersao />
        <AvisoSincronizacao />
        <header className="border-b border-border bg-card">
          <div className="flex h-14 items-center justify-between gap-2 px-3 md:h-16 md:px-6">
            <div className="flex min-w-0 flex-1 items-center gap-2 md:gap-3">
              <button
                type="button"
                onClick={() => setGavetaAberta(true)}
                title="Menu"
                aria-label="Abrir o menu"
                className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-md border border-border bg-card text-muted-foreground hover:bg-muted hover:text-foreground lg:hidden"
              >
                <Menu className="h-5 w-5" />
              </button>
              <button
                type="button"
                onClick={alternarMenu}
                title={menuOculto ? "Mostrar o menu lateral" : "Esconder o menu lateral"}
                aria-label={menuOculto ? "Mostrar o menu lateral" : "Esconder o menu lateral"}
                className="hidden h-8 w-8 shrink-0 items-center justify-center rounded-md border border-border bg-card text-muted-foreground hover:bg-muted hover:text-foreground lg:inline-flex"
              >
                {menuOculto ? (
                  <PanelLeftOpen className="h-4 w-4" />
                ) : (
                  <PanelLeftClose className="h-4 w-4" />
                )}
              </button>
              <div className="hidden shrink-0 items-center gap-3 lg:flex">
                <StatusIA />
                <SeloVersao />
                <StatusSincronizacao />
              </div>
              <div className="min-w-0 flex-1 lg:flex-none">
                <QuadroDoDia />
              </div>
              <div className="hidden whitespace-nowrap text-xs text-muted-foreground 2xl:block">
                Operação ·{" "}
                {new Date().toLocaleDateString("pt-BR", {
                  weekday: "long",
                  day: "2-digit",
                  month: "long",
                })}
              </div>
            </div>
            <div className="flex shrink-0 items-center gap-2 md:gap-3">
              <button
                type="button"
                onClick={() => setBuscaAberta((v) => !v)}
                title="Buscar pedido ou cliente no histórico"
                aria-label="Buscar no histórico"
                className="inline-flex h-9 w-9 items-center justify-center rounded-md border border-border bg-card text-muted-foreground hover:bg-muted xl:hidden"
              >
                <Search className="h-4 w-4" />
              </button>
              <HistoricoSearch />
              <MenuUsuario />
            </div>
          </div>
          {buscaAberta && (
            <div className="border-t border-border px-3 py-2 xl:hidden">
              <HistoricoSearch cheia autoFocus />
            </div>
          )}
        </header>
        <main className="flex-1 overflow-auto">{bloqueada ? <SoAdministrador /> : children}</main>
      </div>
    </div>
  );
}
