"""
Dados do sistema da empresa (VLC), exportados sozinhos na pasta
"banco de informação" da Área de Trabalho (cópia de Z:\\Vendas\\CONTROLE\\relatorios
a cada minuto). Nada aqui grava na pasta da empresa: só lê.

1. Bases (clientes, representantes, transportadoras): quando a da pasta é mais
   nova, vira a base do sistema (copiada para a pasta do sistema; a
   sincronização leva para o outro PC).
2. Situação de cada linha da lista no sistema da empresa (itens do pedido com
   saldo a faturar): já entregue/faturada, cancelada, data de produção que
   mudou, observação do item. Lido em segundo plano e guardado em
   data/local/situacao_empresa.json (só pedidos dos 2 últimos anos).

Fora da empresa (PC de casa) a pasta não existe: tudo continua como antes,
com as bases sincronizadas.
"""

from __future__ import annotations

import json
import os
import shutil
import threading
import time
from datetime import date, datetime
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parent
NOME_PASTA = "banco de informação"
BASES = ("base-de-clientes.xlsx", "base-representantes.xlsx", "base-transportadoras.xlsx")
ARQ_SALDO = "itens-do-pedido-saldo-faturar-sfs.xlsx"
ARQ_ITENS = "itens-do-pedido-sfs.xlsx"
ARQ_CACHE = RAIZ / "data" / "local" / "situacao_empresa.json"
REFAZER_APOS_S = 300  # releitura no máximo a cada 5 min

_trava = threading.Lock()
_estado: dict[str, Any] = {"lendo": False, "conferido_em": 0.0, "dados": None, "erro": ""}


# --------------------------------------------------------------------- pasta
def pasta() -> Path | None:
    """Pasta 'banco de informação' (variável LOGISTICA_PASTA_EMPRESA muda o lugar)."""
    escolhida = os.environ.get("LOGISTICA_PASTA_EMPRESA")
    candidatas = [Path(escolhida)] if escolhida else []
    perfil = Path(os.environ.get("USERPROFILE") or Path.home())
    candidatas += [perfil / "Desktop" / NOME_PASTA, perfil / "OneDrive" / "Desktop" / NOME_PASTA,
                   perfil / "Área de Trabalho" / NOME_PASTA]
    for p in candidatas:
        if p.is_dir():
            return p
    return None


def _ler_planilha(caminho: Path) -> list[list[Any]]:
    """Linhas da 1ª aba (calamine é ~8x mais rápido; openpyxl se não tiver)."""
    try:
        from python_calamine import CalamineWorkbook

        return CalamineWorkbook.from_path(str(caminho)).get_sheet_by_index(0).to_python()
    except ImportError:
        import openpyxl

        wb = openpyxl.load_workbook(caminho, read_only=True, data_only=True)
        try:
            return [list(r) for r in wb.worksheets[0].iter_rows(values_only=True)]
        finally:
            wb.close()


def _texto(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    if isinstance(v, (datetime, date)):
        return v.strftime("%d/%m/%Y")
    return str(v).strip()


def _num(v: Any) -> float:
    try:
        return float(str(v).replace(",", ".")) if v not in (None, "") else 0.0
    except ValueError:
        return 0.0


# --------------------------------------------------------------------- bases
def _base_valida(caminho: Path) -> bool:
    """Planilha inteira (a cópia da rede pode estar no meio): cabeçalho com CODIGO e linhas."""
    try:
        linhas = _ler_planilha(caminho)
    except Exception:  # noqa: BLE001
        return False
    return len(linhas) > 10 and any(_texto(c).upper() == "CODIGO" for c in linhas[0])


def atualizar_bases(raiz: Path | None = None) -> list[str]:
    """Copia para a pasta do sistema as bases que estão mais novas na pasta da empresa."""
    origem = pasta()
    destino = Path(raiz or RAIZ)
    if origem is None:
        return []
    copiadas: list[str] = []
    for nome in BASES:
        src, dst = origem / nome, destino / nome
        try:
            if not src.is_file():
                continue
            if dst.is_file() and src.stat().st_mtime <= dst.stat().st_mtime + 1:
                continue
            tmp = dst.with_name(dst.name + ".copiando")
            shutil.copy2(src, tmp)
            if not _base_valida(tmp):
                tmp.unlink(missing_ok=True)
                continue
            os.replace(tmp, dst)
            copiadas.append(nome)
        except OSError:
            continue
    return copiadas


# ------------------------------------------------------------ situação itens
def _chave(numero: Any, ano: Any, seq: Any) -> str:
    """'5345/26/2' — o mesmo formato sai de '005345/26/002' (lista em PDF)."""
    try:
        return f"{int(float(numero))}/{int(float(str(ano)))%100:02d}/{int(float(seq))}"
    except (TypeError, ValueError):
        return ""


def chave_da_linha(numero_pedido: str) -> str:
    partes = str(numero_pedido or "").split("/")
    return _chave(*partes[:3]) if len(partes) >= 3 else ""


def _montar(origem: Path) -> dict[str, Any]:
    """
    O arquivo de saldo não tem a sequência do item; o de itens tem. Liga os dois
    por (pedido, ano, item, quantidade, bitola, acabamento), na ordem.
    """
    ano_min = (date.today().year - 1) % 100
    rec = lambda a: _texto(a).isdigit() and int(_texto(a)) >= ano_min  # noqa: E731

    itens = _ler_planilha(origem / ARQ_ITENS)
    hi = [_texto(c).upper() for c in itens[0]]
    seqs: dict[tuple, list[int]] = {}
    for linha in itens[1:]:
        d = dict(zip(hi, linha))
        if not rec(d.get("ANO_PEDIDO")):
            continue
        k = (_texto(d.get("NUMERO_PEDIDO")), _texto(d.get("ANO_PEDIDO")), _texto(d.get("CODIGO_ITEM")),
             round(_num(d.get("QUANTIDADE")), 3), _texto(d.get("BITOLA")), _texto(d.get("ACABAMENTO")))
        seqs.setdefault(k, []).append(int(_num(d.get("SEQUENCIA"))))
    for v in seqs.values():
        v.sort(reverse=True)  # pop() devolve a menor sequência primeiro

    saldo = _ler_planilha(origem / ARQ_SALDO)
    hs = [_texto(c).upper() for c in saldo[0]]
    situacao: dict[str, dict[str, Any]] = {}
    for linha in saldo[1:]:
        d = dict(zip(hs, linha))
        if not rec(d.get("ANO_PEDIDO")):
            continue
        item = _texto(d.get("ITEM_CODIGO"))
        item = item[2:] if item.upper().startswith("IT") else item
        k = (_texto(d.get("NUMERO_PEDIDO")), _texto(d.get("ANO_PEDIDO")), item,
             round(_num(d.get("QUANTIDADE")), 3), _texto(d.get("BITOLA")), _texto(d.get("CODIGO_ACABAMENTO")))
        lista = seqs.get(k)
        if not lista:
            continue
        chave = _chave(d.get("NUMERO_PEDIDO"), d.get("ANO_PEDIDO"), lista.pop())
        situacao[chave] = {
            "status_item": _texto(d.get("STATUS_ITEM")),
            "status_pedido": _texto(d.get("STATUS_PEDIDO")),
            "saldo": round(_num(d.get("SALDO_FATURAR")), 3),
            "quantidade": round(_num(d.get("QUANTIDADE")), 3),
            "unidade": _texto(d.get("UNIDADE")),
            "data_producao": _texto(d.get("DATA_PRODUCAO")),
            "data_entrega": _texto(d.get("DATA_ENTREGA_PREVISTA")),
            "obs": " ".join(_texto(d.get("PVITENS_OBS")).split()),
            "item": item,
            "descricao": _texto(d.get("ITEM_DESCRICAO")),
        }
    return situacao


def _marca(origem: Path) -> str:
    return "|".join(str((origem / n).stat().st_mtime_ns) for n in (ARQ_SALDO, ARQ_ITENS))


def _ler_cache() -> dict[str, Any] | None:
    try:
        return json.loads(ARQ_CACHE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _refazer(origem: Path, marca: str) -> None:
    try:
        dados = {"marca": marca, "lido_em": datetime.now().strftime("%d/%m/%Y %H:%M"), "itens": _montar(origem)}
        ARQ_CACHE.parent.mkdir(parents=True, exist_ok=True)
        tmp = ARQ_CACHE.with_name(ARQ_CACHE.name + ".gravando")
        tmp.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, ARQ_CACHE)
        with _trava:
            _estado.update(dados=dados, erro="")
    except Exception as exc:  # noqa: BLE001 — planilha no meio da cópia etc.: tenta na próxima
        with _trava:
            _estado["erro"] = str(exc)
    finally:
        with _trava:
            _estado["lendo"] = False


def situacao_itens(esperar: bool = False) -> dict[str, Any] | None:
    """
    {"lido_em", "itens": {"5345/26/2": {...}}} — o último lido. Se a pasta tem
    versão mais nova, relê em segundo plano (no máximo a cada 5 min).
    """
    origem = pasta()
    with _trava:
        if _estado["dados"] is None:
            _estado["dados"] = _ler_cache()
        dados = _estado["dados"]
        if origem is None or not (origem / ARQ_SALDO).is_file() or not (origem / ARQ_ITENS).is_file():
            return dados
        try:
            marca = _marca(origem)
        except OSError:
            return dados
        velho = dados is None or dados.get("marca") != marca
        pode = not _estado["lendo"] and time.time() - _estado["conferido_em"] >= (0 if dados is None else REFAZER_APOS_S)
        if not (velho and pode):
            return dados
        _estado.update(lendo=True, conferido_em=time.time())
    t = threading.Thread(target=_refazer, args=(origem, marca), daemon=True)
    t.start()
    if esperar:
        t.join(120)
        with _trava:
            return _estado["dados"]
    return dados


def situacao_da_linha(numero_pedido: str, dados: dict[str, Any] | None) -> dict[str, Any] | None:
    if not dados:
        return None
    return (dados.get("itens") or {}).get(chave_da_linha(numero_pedido))
