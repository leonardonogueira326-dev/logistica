"""Pasta 'banco de informação' (sistema da empresa): bases e situação dos itens."""
from __future__ import annotations

import os
import time
from pathlib import Path

import openpyxl
import pytest

import dados_empresa as de


def _xlsx(caminho: Path, cab, linhas) -> Path:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Dados"
    ws.append(cab)
    for l in linhas:
        ws.append(l)
    wb.save(caminho)
    return caminho


@pytest.fixture()
def pasta(tmp_path, monkeypatch):
    origem = tmp_path / "banco de informação"
    origem.mkdir()
    sistema = tmp_path / "logistica"
    sistema.mkdir()
    monkeypatch.setenv("LOGISTICA_PASTA_EMPRESA", str(origem))
    monkeypatch.setattr(de, "ARQ_CACHE", tmp_path / "situacao.json")
    monkeypatch.setattr(de, "_estado", {"lendo": False, "conferido_em": 0.0, "dados": None, "erro": ""})
    return origem, sistema


def test_sem_pasta_nao_faz_nada(tmp_path, monkeypatch):
    monkeypatch.setenv("LOGISTICA_PASTA_EMPRESA", str(tmp_path / "nao-existe"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    assert de.pasta() is None and de.atualizar_bases(tmp_path) == []


def test_base_mais_nova_vira_a_do_sistema(pasta):
    origem, sistema = pasta
    linhas = [(i, f"CLIENTE {i}") for i in range(1, 20)]
    _xlsx(sistema / "base-de-clientes.xlsx", ("CODIGO", "RAZAO_SOCIAL"), linhas[:15])
    time.sleep(0.01)
    novo = _xlsx(origem / "base-de-clientes.xlsx", ("CODIGO", "RAZAO_SOCIAL"), linhas)
    os.utime(novo, (time.time() + 10, time.time() + 10))
    assert de.atualizar_bases(sistema) == ["base-de-clientes.xlsx"]
    assert de.atualizar_bases(sistema) == []  # já igual
    # planilha pela metade (cópia da rede no meio) não entra
    (origem / "base-representantes.xlsx").write_bytes(b"PK\x03\x04quebrado")
    assert "base-representantes.xlsx" not in de.atualizar_bases(sistema)
    assert not (sistema / "base-representantes.xlsx").exists()


def test_situacao_dos_itens(pasta):
    origem, _ = pasta
    ano = time.strftime("%y")
    _xlsx(origem / de.ARQ_ITENS,
          ("NUMERO_PEDIDO", "ANO_PEDIDO", "SEQUENCIA", "CODIGO_ITEM", "QUANTIDADE", "BITOLA", "ACABAMENTO"),
          [(5345, ano, 1, "304.06090", 40, "0,600mm", 1), (5345, ano, 2, "304.07010", 40, "0,700mm", 1),
           (5345, ano, 3, "304.06090", 40, "0,600mm", 1), (12, "10", 1, "X", 1, None, None)])
    cab = ("ITEM_CODIGO", "ITEM_DESCRICAO", "QUANTIDADE", "NUMERO_PEDIDO", "ANO_PEDIDO", "STATUS_ITEM",
           "STATUS_PEDIDO", "SALDO_FATURAR", "DATA_PRODUCAO", "DATA_ENTREGA_PREVISTA", "BITOLA",
           "CODIGO_ACABAMENTO", "UNIDADE", "PVITENS_OBS")
    _xlsx(origem / de.ARQ_SALDO, cab, [
        ("IT304.07010", "ARAME 0,7", 40, 5345, ano, "Cancelado   ", "Aberto", 40, "20/11/2026", "", "0,700mm", 1, "PÇS",
         "APLICAÇÃO: CERCA  OBS: CLIENTE   RETIRA"),
        ("IT304.06090", "ARAME 0,6", 40, 5345, ano, "Entregue", "Fechado", 0, "19/11/2026", "", "0,600mm", 1, "PÇS", ""),
        ("IT304.06090", "ARAME 0,6", 40, 5345, ano, "Aberto", "Aberto", 40, "21/11/2026", "", "0,600mm", 1, "PÇS", ""),
    ])
    dados = de.situacao_itens(esperar=True)
    assert de._estado["erro"] == ""
    s2 = de.situacao_da_linha(f"005345/{ano}/002", dados)
    assert s2["status_item"] == "Cancelado" and s2["obs"] == "APLICAÇÃO: CERCA OBS: CLIENTE RETIRA"
    s1, s3 = de.situacao_da_linha(f"005345/{ano}/001", dados), de.situacao_da_linha(f"005345/{ano}/003", dados)
    assert (s1["status_item"], s3["status_item"]) == ("Entregue", "Aberto") and s3["saldo"] == 40
    assert de.situacao_da_linha("000012/10/001", dados) is None  # pedidos antigos ficam de fora
    assert de.ARQ_CACHE.exists()
    # sem mudança na pasta: não relê
    de._estado["conferido_em"] = 0
    assert de.situacao_itens() is dados and not de._estado["lendo"]


def test_chave_da_linha():
    assert de.chave_da_linha("005345/26/002") == "5345/26/2"
    assert de.chave_da_linha("lixo") == ""
