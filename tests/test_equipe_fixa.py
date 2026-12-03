"""Motorista e ajudante fixos de cada caminhão (Mesa de Comando → Frota)."""

from __future__ import annotations

import equipe

FROTA = [
    {"id": "BAU_1", "nome": "BAÚ 1", "placa": "ABC1D23", "motorista": "leonardo", "ajudante": "Israel"},
    {"id": "BAU_2", "nome": "BAÚ 2", "placa": "", "motorista": "", "ajudante": ""},
    {"id": "SYDER", "nome": "SYDER", "placa": "XYZ9K87"},
]


def _preparar(monkeypatch, tmp_path, padrao=None):
    monkeypatch.setattr(equipe, "frota_cadastrada", lambda: FROTA)
    monkeypatch.setattr(equipe, "ARQUIVO_PADRAO", tmp_path / "equipe_padrao.json")
    monkeypatch.setattr(equipe, "ARQUIVO_NOMES", tmp_path / "equipe_nomes.json")
    monkeypatch.setattr(equipe, "_equipe_cadastrada", lambda: {"motoristas": ["Carlos"], "ajudantes": ["Pedro"]})
    for vid, eq in (padrao or {}).items():
        equipe.lembrar(vid, eq)


def test_quadro_novo_vem_com_equipe_fixa(monkeypatch, tmp_path):
    _preparar(monkeypatch, tmp_path, {"BAU_1": {"motorista": "OUTRO", "ajudante": "OUTRO2"},
                                      "BAU_2": {"motorista": "CARLOS", "ajudante": "PEDRO"}})
    eq = equipe.equipe_inicial()
    # fixo ganha da última usada (a troca de um dia não muda o cadastro)
    assert eq["BAU_1"] == {"motorista": "LEONARDO", "ajudante": "ISRAEL", "placa": "ABC1D23"}
    # sem fixo: a última equipe usada naquele caminhão
    assert eq["BAU_2"] == {"motorista": "CARLOS", "ajudante": "PEDRO", "placa": ""}
    assert eq["SYDER"] == {"motorista": "", "ajudante": "", "placa": "XYZ9K87"}


def test_lista_para_escolher_tem_os_cadastrados(monkeypatch, tmp_path):
    _preparar(monkeypatch, tmp_path)
    nomes = equipe.nomes_conhecidos()
    assert {"CARLOS", "LEONARDO"} <= set(nomes["motoristas"])
    assert {"PEDRO", "ISRAEL"} <= set(nomes["ajudantes"])
    assert nomes["placas"] == ["ABC1D23", "XYZ9K87"]
