"""Duas ações no mesmo quadro ao mesmo tempo: nenhuma pode apagar a outra."""
from __future__ import annotations

import threading

from fastapi.testclient import TestClient

from api.main import app
from api.servicos.quadro import _motor_from_roteirizacao
from api.session_store import store


def test_acoes_simultaneas_nao_se_perdem(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "base_dir", tmp_path, raising=False)
    sid = store.create_session()
    itens = [{"id_carga": f"P{i}#1", "id_item": f"P{i}#1", "numero_pedido": f"P{i}", "cliente": f"C{i}",
              "peso_kg": 10, "cidade_destino": "SAO PAULO"} for i in range(8)]
    rotas = [dict(veiculo_id=v, veiculo_nome=v, capacidade_kg=5000, peso_alocado_kg=0,
                  segunda_viagem_elegivel=False, alerta_elastico=False) for v in ("A", "B")]
    store.save_roteirizacao(sid, _motor_from_roteirizacao(
        {"rotas": rotas, "itens_por_veiculo": {"A": itens, "B": []}}
    ).para_dict(), desfazivel=False)
    client = TestClient(app, raise_server_exceptions=False)
    respostas: list[int] = []

    def acoes(i):
        respostas.append(client.post(f"/api/sessions/{sid}/veiculos/A/equipe", json={"motorista": f"M{i}"}).status_code)
        respostas.append(client.post(f"/api/sessions/{sid}/mover",
                                     json={"numero_pedido": f"P{i}#1", "destino": "B", "forcar": True}).status_code)

    ts = [threading.Thread(target=acoes, args=(i,)) for i in range(8)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert set(respostas) == {200}
    data = store.load_roteirizacao(sid)
    assert len(data["itens_por_veiculo"]["B"]) == 8 and not data["itens_por_veiculo"]["A"]
