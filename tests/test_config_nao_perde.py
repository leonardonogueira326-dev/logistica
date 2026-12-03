"""Configuração que não deu para ler agora nunca vira a padrão (não perde a frota)."""
from __future__ import annotations

import pytest

import config_operacional as co


def test_erro_de_leitura_nao_troca_pela_padrao(tmp_path, monkeypatch):
    arq = tmp_path / "configuracao_operacional.json"
    arq.write_text('{"frota": [{"id": "MEU_BAU"}]}', encoding="utf-8")
    monkeypatch.setattr(co, "ARQUIVO_CONFIG", arq)
    monkeypatch.setattr(co, "_cache_config", None)
    assert co.carregar_configuracao(recarregar=True)["frota"][0]["id"] == "MEU_BAU"
    monkeypatch.setattr(co.armazenamento, "ler", lambda p: (_ for _ in ()).throw(OSError("preso")))
    assert co.carregar_configuracao(recarregar=True)["frota"][0]["id"] == "MEU_BAU"  # usa a da memória
    monkeypatch.setattr(co, "_cache_config", None)
    with pytest.raises(OSError):
        co.carregar_configuracao(recarregar=True)
    assert "MEU_BAU" in arq.read_text(encoding="utf-8")  # o arquivo continua o do usuário
