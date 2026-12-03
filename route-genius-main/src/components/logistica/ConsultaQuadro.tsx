import { useMemo, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  Clock,
  Lock,
  Monitor,
  PackageX,
  RotateCcw,
  Search,
  Truck,
  X,
} from "lucide-react";

import { cn } from "@/lib/utils";
import type { ItemRota, Roteirizacao } from "@/lib/logistica-types";
import { casaBusca, checklist, corDoCaminhao, idDaCarga, paradas } from "@/lib/montagem";

type Linha = ItemRota | Record<string, string>;
const txt = (l: Linha, k: string) => String((l as Record<string, unknown>)[k] ?? "");
const kg = (n: number) => `${Math.round(n).toLocaleString("pt-BR")} kg`;

/**
 * Quadro do dia só para CONSULTA (celular): caminhões em lista, cada um com as
 * paradas na ordem de entrega. Montar e mudar o quadro continua no computador.
 */
export function ConsultaQuadro({
  data,
  onVerQuadroCompleto,
}: {
  data: Roteirizacao;
  onVerQuadroCompleto: () => void;
}) {
  const [busca, setBusca] = useState("");
  const [aberto, setAberto] = useState<string | null>(null);
  const termo = busca.trim();

  const fechados = new Set(data.veiculos_fechados ?? []);
  const naoSairam = new Set(data.veiculos_nao_sairam ?? []);
  const naoEntregues = data.nao_entregues ?? {};

  const caminhoes = useMemo(
    () =>
      data.rotas
        .map((rota, i) => {
          const itens = (data.itens_por_veiculo[rota.veiculo_id] ?? []) as Linha[];
          return { rota, i, itens };
        })
        .filter(({ itens }) => itens.length > 0),
    [data],
  );

  const aAlocar: { titulo: string; itens: Linha[] }[] = [
    { titulo: "Fila", itens: data.backlog ?? [] },
    { titulo: "Aguardando representante", itens: data.backlog_futuro ?? [] },
    { titulo: "Locais / retira", itens: data.backlog_local ?? [] },
    { titulo: "Coletas", itens: data.coletas ?? [] },
  ].filter((g) => g.itens.length > 0);

  const casa = (l: Linha) => !termo || casaBusca(l, termo);

  return (
    <div className="space-y-3">
      <div className="relative">
        <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
        <input
          value={busca}
          onChange={(e) => setBusca(e.target.value)}
          placeholder="Buscar cliente, pedido ou cidade"
          className="h-10 w-full rounded-md border border-input bg-background pl-9 pr-9 text-sm"
        />
        {busca && (
          <button
            type="button"
            onClick={() => setBusca("")}
            aria-label="Limpar busca"
            className="absolute right-2 top-1/2 -translate-y-1/2 p-1 text-muted-foreground"
          >
            <X className="h-4 w-4" />
          </button>
        )}
      </div>

      {caminhoes.length === 0 && (
        <p className="rounded-lg border bg-card p-4 text-sm text-muted-foreground">
          Nenhum caminhão com carga neste quadro.
        </p>
      )}

      {caminhoes.map(({ rota, i, itens }) => {
        const vid = rota.veiculo_id;
        const painel = data.painel_veiculos?.[vid];
        const equipe = data.equipe_por_veiculo?.[vid];
        const nome = painel?.nome ?? rota.veiculo_nome;
        const lista = paradas(itens);
        const achadas = termo ? lista.filter((p) => p.linhas.some(casa)) : lista;
        if (termo && achadas.length === 0) return null;
        const expandido = aberto === vid || !!termo;
        const peso = Number(rota.peso_alocado_kg ?? 0);
        const cap = Number(rota.capacidade_kg ?? 0);
        const pct = cap > 0 ? Math.min(100, (peso / cap) * 100) : 0;
        const check = checklist(rota, painel, equipe, itens, data.jornada_maxima_minutos);
        const agenda = painel?.agenda ?? null;
        const naoSaiu = naoSairam.has(vid);
        return (
          <section
            key={vid}
            className="overflow-hidden rounded-lg border bg-card"
            style={{ borderTop: `3px solid ${corDoCaminhao(i)}` }}
          >
            <button
              type="button"
              onClick={() => setAberto(expandido && !termo ? null : vid)}
              className="flex w-full items-start gap-3 p-3 text-left"
            >
              <Truck className="mt-0.5 h-5 w-5 shrink-0" style={{ color: corDoCaminhao(i) }} />
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
                  <span className="font-semibold">{nome}</span>
                  {naoSaiu ? (
                    <Selo cor="red" icone={PackageX}>
                      Não saiu
                    </Selo>
                  ) : check.pronto ? (
                    <Selo cor="green" icone={CheckCircle2}>
                      Pronto
                    </Selo>
                  ) : (
                    <Selo cor="amber" icone={AlertTriangle}>
                      Faltam {check.faltam}
                    </Selo>
                  )}
                  {fechados.has(vid) && (
                    <Selo cor="gray" icone={Lock}>
                      Fechado
                    </Selo>
                  )}
                </div>
                <div className="mt-1 text-xs text-muted-foreground">
                  {lista.length} {lista.length === 1 ? "parada" : "paradas"} · {kg(peso)} de{" "}
                  {kg(cap)}
                  {agenda?.saida ? ` · sai ${agenda.saida}, volta ${agenda.volta}` : ""}
                </div>
                <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-muted">
                  <div
                    className={cn(
                      "h-full rounded-full",
                      peso > cap ? "bg-destructive" : "bg-emerald-500",
                    )}
                    style={{ width: `${pct}%` }}
                  />
                </div>
                {(equipe?.motorista || equipe?.placa) && (
                  <div className="mt-1.5 text-xs">
                    {[equipe?.motorista, equipe?.ajudante, equipe?.placa]
                      .filter(Boolean)
                      .join(" · ")}
                  </div>
                )}
              </div>
              <ChevronDown
                className={cn(
                  "mt-1 h-4 w-4 shrink-0 text-muted-foreground transition-transform",
                  expandido && "rotate-180",
                )}
              />
            </button>

            {expandido && (
              <ol className="border-t">
                {achadas.map((p) => {
                  const ag = agenda?.paradas[p.chave];
                  const primeira = p.linhas[0];
                  const recebimento = txt(primeira, "obs_recebimento");
                  const pendente = txt(primeira, "pendente_desde");
                  const entregaEm = txt(primeira, "entrega_em");
                  return (
                    <li key={p.chave} className="border-b px-3 py-2.5 last:border-0">
                      <div className="flex items-start gap-2">
                        <span
                          className="mt-0.5 inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-[11px] font-bold text-white"
                          style={{ background: corDoCaminhao(i) }}
                        >
                          {p.numero}
                        </span>
                        <div className="min-w-0 flex-1">
                          <div className="text-sm font-medium leading-tight">
                            {p.apelido || p.cliente}
                          </div>
                          <div className="text-xs text-muted-foreground">
                            {p.local || "—"} · {kg(p.peso)}
                            {ag?.chegada ? ` · chega ${ag.chegada}` : ""}
                          </div>
                          {entregaEm && (
                            <div className="mt-0.5 text-xs text-violet-700">
                              Entregar em: {entregaEm}
                            </div>
                          )}
                          {(recebimento || ag?.janela) && (
                            <div className="mt-0.5 flex items-center gap-1 text-xs text-amber-700">
                              <Clock className="h-3 w-3" /> {recebimento || ag?.janela}
                            </div>
                          )}
                          {pendente && (
                            <div className="mt-0.5 flex items-center gap-1 text-xs text-amber-700">
                              <RotateCcw className="h-3 w-3" /> Pendente desde{" "}
                              {new Date(`${pendente}T12:00`).toLocaleDateString("pt-BR")}
                            </div>
                          )}
                          <ul className="mt-1 space-y-0.5">
                            {p.linhas.filter(casa).map((l) => {
                              const ne = naoEntregues[idDaCarga(l)];
                              return (
                                <li
                                  key={idDaCarga(l)}
                                  className="font-mono text-[11px] text-muted-foreground"
                                >
                                  {txt(l, "numero_pedido")}
                                  {txt(l, "of_ano") ? ` · OF ${txt(l, "of_ano")}` : ""} ·{" "}
                                  {kg(Number(txt(l, "peso_kg")) || 0)}
                                  {txt(l, "parte") ? ` · parte ${txt(l, "parte")}` : ""}
                                  {ne && (
                                    <span className="ml-1 font-sans text-destructive">
                                      · não entregue{ne.obs ? `: ${ne.obs}` : ""}
                                    </span>
                                  )}
                                </li>
                              );
                            })}
                          </ul>
                        </div>
                      </div>
                    </li>
                  );
                })}
              </ol>
            )}
          </section>
        );
      })}

      {aAlocar.map((g) => {
        const itens = g.itens.filter(casa);
        if (termo && itens.length === 0) return null;
        const chave = `alocar:${g.titulo}`;
        const expandido = aberto === chave || !!termo;
        const peso = itens.reduce((s, l) => s + (Number(txt(l, "peso_kg")) || 0), 0);
        return (
          <section key={chave} className="overflow-hidden rounded-lg border bg-card">
            <button
              type="button"
              onClick={() => setAberto(expandido && !termo ? null : chave)}
              className="flex w-full items-center gap-3 p-3 text-left"
            >
              <div className="min-w-0 flex-1">
                <div className="font-semibold">{g.titulo}</div>
                <div className="text-xs text-muted-foreground">
                  {itens.length} {itens.length === 1 ? "linha" : "linhas"} · {kg(peso)} · fora dos
                  caminhões
                </div>
              </div>
              <ChevronDown
                className={cn(
                  "h-4 w-4 shrink-0 text-muted-foreground transition-transform",
                  expandido && "rotate-180",
                )}
              />
            </button>
            {expandido && (
              <ul className="border-t">
                {itens.map((l) => (
                  <li key={idDaCarga(l)} className="border-b px-3 py-2 last:border-0">
                    <div className="text-sm leading-tight">{txt(l, "cliente")}</div>
                    <div className="font-mono text-[11px] text-muted-foreground">
                      {txt(l, "numero_pedido")} ·{" "}
                      {[txt(l, "cidade_destino"), txt(l, "representante")]
                        .filter(Boolean)
                        .join(" · ")}{" "}
                      · {kg(Number(txt(l, "peso_kg")) || 0)}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </section>
        );
      })}

      <div className="flex items-start gap-2 rounded-lg border border-dashed p-3 text-xs text-muted-foreground">
        <Monitor className="mt-0.5 h-4 w-4 shrink-0" />
        <div>
          Tela de consulta. Para montar ou mudar o quadro, use um computador.{" "}
          <button
            type="button"
            onClick={onVerQuadroCompleto}
            className="font-medium text-accent underline"
          >
            Ver o quadro completo aqui
          </button>
        </div>
      </div>
    </div>
  );
}

function Selo({
  cor,
  icone: Icone,
  children,
}: {
  cor: "green" | "amber" | "red" | "gray";
  icone: typeof Truck;
  children: React.ReactNode;
}) {
  const cores = {
    green: "bg-emerald-500/10 text-emerald-700",
    amber: "bg-amber-500/10 text-amber-800",
    red: "bg-destructive/10 text-destructive",
    gray: "bg-muted text-muted-foreground",
  } as const;
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-[11px] font-medium",
        cores[cor],
      )}
    >
      <Icone className="h-3 w-3" />
      {children}
    </span>
  );
}
