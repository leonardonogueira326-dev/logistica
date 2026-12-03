"""Vigia: decide quando é seguro reiniciar e religa o servidor que caiu."""
from __future__ import annotations

import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import vigia  # noqa: E402


def _saude(segundos_atras: float) -> dict:
    quando = (datetime.now() - timedelta(seconds=segundos_atras)).isoformat(timespec="seconds")
    return {"banco": {"ultima_alteracao": {"quando": quando}}}


def test_so_reinicia_quando_ninguem_esta_gravando():
    assert not vigia.ocioso(_saude(10))
    assert vigia.ocioso(_saude(vigia.OCIOSO_S + 5))
    assert vigia.ocioso(None) and vigia.ocioso({}) and vigia.ocioso({"banco": {"ultima_alteracao": None}})


def test_telas_so_sao_refeitas_quando_o_codigo_muda(tmp_path, monkeypatch):
    monkeypatch.setattr(vigia, "RAIZ", tmp_path)
    assert not vigia.telas_prontas("abc")
    client = tmp_path / "route-genius-main" / "dist" / "client"
    client.mkdir(parents=True)
    (client / "_shell.html").write_text("x")
    assert not vigia.telas_prontas("abc")
    (client.parent / ".commit").write_text("abc\n")
    assert vigia.telas_prontas("abc") and not vigia.telas_prontas("def")


def test_so_gravacao_do_sistema_dispara_o_envio():
    agora = datetime.now().isoformat(timespec="seconds")
    assert vigia.ultima_gravacao({"banco": {"ultima_alteracao": {"quando": agora, "origem": "sistema"}}})
    assert vigia.ultima_gravacao({"banco": {"ultima_alteracao": {"quando": agora, "origem": "sincronizacao"}}}) is None
    assert vigia.ultima_gravacao(None) is None and vigia.ultima_gravacao({"banco": {"ultima_alteracao": None}}) is None


def test_desligar_sem_vigia_rodando(monkeypatch):
    monkeypatch.setattr(vigia, "PORTA_TRAVA", 18999)
    assert vigia.pedir_desligar() is False


def test_trava_um_por_vez_e_desligar(monkeypatch):
    import threading

    monkeypatch.setattr(vigia, "PORTA_TRAVA", 18998)
    t = vigia._pegar_trava()
    assert t is not None and vigia._pegar_trava() is None
    threading.Thread(target=vigia._ouvir_pedidos, args=(t,), daemon=True).start()
    vigia._desligar.clear()
    assert vigia.pedir_desligar() is True and vigia._desligar.wait(2)
    t.close()
    vigia._desligar.clear()


def test_esperar_sem_sistema_desiste(monkeypatch):
    monkeypatch.setattr(vigia, "saude", lambda timeout=3: None)
    monkeypatch.setattr(vigia.time, "sleep", lambda s: None)
    monkeypatch.setattr(vigia.sys, "argv", ["vigia.py", "--esperar"])
    assert vigia.rodar() == 1
    monkeypatch.setattr(vigia, "saude", lambda timeout=3: {"ok": True})
    assert vigia.rodar() == 0
