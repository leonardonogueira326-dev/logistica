"""
Motorista, ajudante e placa de cada caminhão no dia (vai para o romaneio).

Todo quadro novo já vem com a equipe FIXA de cada caminhão (Mesa de Comando →
Frota: motorista e ajudante). Sem equipe fixa cadastrada, vale a última usada
naquele caminhão (data/equipe_padrao.json). A placa vem do cadastro da frota.
Trocar no dia (alguém faltou) muda só aquele quadro, não o cadastro.
"""

from __future__ import annotations

import json
import armazenamento
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parent
ARQUIVO_PADRAO = RAIZ / "data" / "equipe_padrao.json"


def frota_cadastrada() -> list[dict[str, Any]]:
    try:
        from config_operacional import carregar_configuracao

        return list(carregar_configuracao().get("frota", []))
    except Exception:  # noqa: BLE001
        return []


def carregar_padrao() -> dict[str, dict[str, str]]:
    try:
        dados = armazenamento.ler(ARQUIVO_PADRAO)
        return {k: v for k, v in dados.items() if isinstance(v, dict)}
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def lembrar(veiculo_id: str, equipe: dict[str, str]) -> None:
    dados = carregar_padrao()
    dados[veiculo_id] = {k: str(equipe.get(k, "") or "").strip() for k in ("motorista", "ajudante")}
    ARQUIVO_PADRAO.parent.mkdir(parents=True, exist_ok=True)
    armazenamento.gravar(ARQUIVO_PADRAO, dados)


def equipe_inicial() -> dict[str, dict[str, str]]:
    """Equipe de um quadro novo: a fixa do cadastro; sem ela, a última usada."""
    padrao = carregar_padrao()
    equipe: dict[str, dict[str, str]] = {}
    for v in frota_cadastrada():
        vid = str(v.get("id", ""))
        if not vid:
            continue
        ultima = padrao.get(vid, {})
        equipe[vid] = {
            campo: (str(v.get(campo, "") or "").strip().upper() or ultima.get(campo, ""))
            for campo in ("motorista", "ajudante")
        }
        equipe[vid]["placa"] = str(v.get("placa", "") or "")
    return equipe


ARQUIVO_NOMES = RAIZ / "data" / "equipe_nomes.json"


def nomes_conhecidos() -> dict[str, list[str]]:
    """Motoristas, ajudantes e placas já usados (lista para escolher na tela)."""
    try:
        dados = armazenamento.ler(ARQUIVO_NOMES)
    except (FileNotFoundError, json.JSONDecodeError):
        dados = {}
    out = {k: [str(x) for x in dados.get(k, []) if str(x).strip()] for k in ("motoristas", "ajudantes", "placas")}
    for vid, eq in carregar_padrao().items():  # equipes antigas também entram
        for campo, lista in (("motorista", "motoristas"), ("ajudante", "ajudantes")):
            nome = str(eq.get(campo, "") or "").strip().upper()
            if nome and nome not in out[lista]:
                out[lista].append(nome)
    cadastro = _equipe_cadastrada()
    for v in frota_cadastrada():
        placa = str(v.get("placa", "") or "").strip().upper()
        if placa and placa not in out["placas"]:
            out["placas"].append(placa)
        for campo, lista in (("motorista", "motoristas"), ("ajudante", "ajudantes")):
            cadastro[lista].append(str(v.get(campo, "") or ""))
    for lista, nomes in cadastro.items():  # Mesa de Comando → Motoristas e ajudantes
        for nome in nomes:
            nome = nome.strip().upper()
            if nome and nome not in out[lista]:
                out[lista].append(nome)
    return {k: sorted(v) for k, v in out.items()}


def _equipe_cadastrada() -> dict[str, list[str]]:
    try:
        from config_operacional import carregar_configuracao

        eq = carregar_configuracao().get("equipe", {}) or {}
    except Exception:  # noqa: BLE001
        eq = {}
    return {
        lista: [str(p.get("nome", "")) for p in (eq.get(lista) or []) if isinstance(p, dict)]
        for lista in ("motoristas", "ajudantes")
    }


def guardar_nomes(equipe: dict[str, str]) -> None:
    dados = nomes_conhecidos()
    mudou = False
    for campo, lista in (("motorista", "motoristas"), ("ajudante", "ajudantes"), ("placa", "placas")):
        nome = str(equipe.get(campo, "") or "").strip().upper()
        if nome and nome not in dados[lista]:
            dados[lista].append(nome)
            mudou = True
    if mudou:
        ARQUIVO_NOMES.parent.mkdir(parents=True, exist_ok=True)
        armazenamento.gravar(ARQUIVO_NOMES, {k: sorted(v) for k, v in dados.items()})
