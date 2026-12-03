"""Carga estava num caminhão que saiu e voltou sem entregar."""
from __future__ import annotations

from api.servicos.quadro import _motor_from_roteirizacao


def _motor():
    data = {
        "rotas": [{"veiculo_id": "BAU_1", "veiculo_nome": "BAÚ 1"}, {"veiculo_id": "BAU_2", "veiculo_nome": "BAÚ 2"}],
        "itens_por_veiculo": {
            "BAU_1": [{"id_carga": "A#1", "id_item": "A#1", "numero_pedido": "A", "cliente": "ALFA", "peso_kg": 100}],
            "BAU_2": [{"id_carga": "C#1", "id_item": "C#1", "numero_pedido": "C", "cliente": "GAMA", "peso_kg": 50}],
        },
        "backlog": [{"id_carga": "B#1", "numero_pedido": "B", "cliente": "BETA", "peso_kg": 10}],
        "veiculos_nao_sairam": ["BAU_2"],
    }
    return _motor_from_roteirizacao(data)


def test_marcar_e_desfazer():
    m = _motor()
    ok, msg = m.marcar_nao_entregue("A#1", "")
    assert not ok and "Escreva" in msg
    ok, _ = m.marcar_nao_entregue("A#1", "  cliente   fechado ")
    assert ok and m.nao_entregues["A#1"]["obs"] == "cliente fechado"
    assert m.nao_entregues["A#1"]["veiculo_nome"] == "BAÚ 1" and m.nao_entregues["A#1"]["peso_kg"] == 100
    assert _motor_from_roteirizacao(m.para_dict()).nao_entregues["A#1"]["obs"] == "cliente fechado"
    ok, _ = m.marcar_nao_entregue("A#1", "", nao_entregue=False)
    assert ok and "A#1" not in m.nao_entregues


def test_so_carga_de_caminhao_que_saiu():
    m = _motor()
    assert not m.marcar_nao_entregue("B#1", "x")[0]          # está fora dos caminhões
    assert not m.marcar_nao_entregue("C#1", "x")[0]          # caminhão não saiu
    assert not m.marcar_nao_entregue("Z#9", "x")[0]          # não existe
