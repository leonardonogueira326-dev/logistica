"""Login: usuários, senha, perfis e proteção da API."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import armazenamento
import usuarios


@pytest.fixture()
def sem_usuarios(tmp_path, monkeypatch):
    monkeypatch.delenv("LOGISTICA_SEM_LOGIN", raising=False)
    monkeypatch.setattr(usuarios, "ARQUIVO", tmp_path / "usuarios.json")
    monkeypatch.setattr(usuarios, "ARQUIVO_SEGREDO", tmp_path / "local" / "segredo.txt")
    usuarios._falhas.clear()
    yield
    usuarios._falhas.clear()


def _cliente(host="127.0.0.1"):
    from api.main import app

    return TestClient(app, client=(host, 50000))


@pytest.fixture()
def com_usuarios(sem_usuarios):
    usuarios.criar("leonardo", "Leonardo", "senha-admin", "ADMIN")
    usuarios.criar("analista", "Analista", "senha-oper", "OPERADOR")


def _entrar(c, login, senha):
    r = c.post("/api/auth/login", json={"login": login, "senha": senha})
    assert r.status_code == 200, r.text
    return r.json()["usuario"]


def test_senha_nao_fica_guardada(com_usuarios):
    texto = usuarios.ARQUIVO.read_text(encoding="utf-8")
    assert "senha-admin" not in texto and "senha-oper" not in texto
    assert "$2" in texto  # bcrypt, mesmo formato do SteelFlow


def test_hash_reserva_sem_bcrypt():
    h = usuarios.gerar_hash("abc123")
    assert usuarios.confere_senha("abc123", h)
    assert not usuarios.confere_senha("abc124", h)
    salvo = usuarios._bcrypt
    try:
        usuarios._bcrypt = None
        h2 = usuarios.gerar_hash("abc123")
        assert h2.startswith("pbkdf2$")
        assert usuarios.confere_senha("abc123", h2)
        assert not usuarios.confere_senha("x", h2)
    finally:
        usuarios._bcrypt = salvo


def test_api_fechada_sem_login(com_usuarios):
    c = _cliente()
    assert c.get("/api/sessions").status_code == 401
    assert c.get("/api/config").status_code == 401
    assert c.get("/api/health").status_code == 200
    r = c.get("/api/auth/eu").json()
    assert r["usuario"] is None and r["primeiro_acesso"] is False


def test_login_certo_e_errado(com_usuarios):
    c = _cliente()
    assert c.post("/api/auth/login", json={"login": "leonardo", "senha": "errada"}).status_code == 401
    assert c.post("/api/auth/login", json={"login": "ninguem", "senha": "x"}).status_code == 401
    u = _entrar(c, "  LEONARDO ", "senha-admin")
    assert u["perfil"] == "ADMIN" and "senha_hash" not in u
    assert c.get("/api/auth/eu").json()["usuario"]["login"] == "leonardo"
    assert c.get("/api/sessions").status_code == 200
    c.post("/api/auth/sair")
    assert c.get("/api/sessions").status_code == 401


def test_bloqueia_depois_de_5_erros(com_usuarios):
    c = _cliente("10.0.0.9")
    for _ in range(5):
        assert c.post("/api/auth/login", json={"login": "leonardo", "senha": "x"}).status_code == 401
    r = c.post("/api/auth/login", json={"login": "leonardo", "senha": "senha-admin"})
    assert r.status_code == 429
    # outro computador não é afetado
    _entrar(_cliente("10.0.0.10"), "leonardo", "senha-admin")


def test_operador_nao_mexe_em_configuracao_nem_usuarios(com_usuarios):
    c = _cliente()
    _entrar(c, "analista", "senha-oper")
    assert c.get("/api/config").status_code == 200  # ler pode (as telas usam)
    cfg = c.get("/api/config").json()["config"]
    assert c.post("/api/config", json=cfg).status_code == 403
    assert c.put("/api/setup", json=cfg).status_code == 403
    assert c.get("/api/usuarios").status_code == 403
    assert c.post("/api/usuarios", json={"login": "x1", "nome": "X", "senha": "123456"}).status_code == 403


def test_admin_cadastra_e_desativa(com_usuarios):
    c = _cliente()
    _entrar(c, "leonardo", "senha-admin")
    r = c.post("/api/usuarios", json={"login": "maria", "nome": "Maria", "senha": "123456", "perfil": "OPERADOR"})
    assert r.status_code == 200, r.text
    assert c.post("/api/usuarios", json={"login": "maria", "nome": "M", "senha": "123456"}).status_code == 400
    assert c.post("/api/usuarios", json={"login": "jo", "nome": "J", "senha": "123"}).status_code == 400
    logins = [u["login"] for u in c.get("/api/usuarios").json()["usuarios"]]
    assert logins == ["analista", "leonardo", "maria"]

    m = _cliente("10.0.0.20")
    _entrar(m, "maria", "123456")
    assert m.get("/api/sessions").status_code == 200
    assert c.patch("/api/usuarios/maria", json={"ativo": False}).status_code == 200
    assert m.get("/api/sessions").status_code == 401  # desativado sai na hora


def test_trocar_senha_derruba_sessao_antiga(com_usuarios):
    a = _cliente("10.0.0.30")
    b = _cliente("10.0.0.31")
    _entrar(a, "analista", "senha-oper")
    _entrar(b, "analista", "senha-oper")
    assert a.post("/api/auth/senha", json={"senha_atual": "errada", "senha_nova": "nova-senha"}).status_code == 400
    assert a.post("/api/auth/senha", json={"senha_atual": "senha-oper", "senha_nova": "nova-senha"}).status_code == 200
    assert a.get("/api/sessions").status_code == 200  # quem trocou continua
    assert b.get("/api/sessions").status_code == 401  # a outra sessão cai
    _entrar(b, "analista", "nova-senha")


def test_sempre_fica_um_admin(com_usuarios):
    with pytest.raises(usuarios.ErroUsuario):
        usuarios.alterar("leonardo", ativo=False)
    with pytest.raises(usuarios.ErroUsuario):
        usuarios.alterar("leonardo", perfil="OPERADOR")
    usuarios.alterar("analista", perfil="ADMIN")
    usuarios.alterar("leonardo", perfil="OPERADOR")  # agora pode: sobra a analista


def test_primeiro_admin_so_neste_pc(sem_usuarios):
    rede = _cliente("192.168.0.50")
    r = rede.get("/api/auth/eu").json()
    assert r["primeiro_acesso"] is True and r["pode_criar_primeiro"] is False
    corpo = {"login": "leonardo", "nome": "Leonardo", "senha": "senha-admin"}
    assert rede.post("/api/auth/primeiro-admin", json=corpo).status_code == 403

    local = _cliente("127.0.0.1")
    assert local.get("/api/auth/eu").json()["pode_criar_primeiro"] is True
    r = local.post("/api/auth/primeiro-admin", json=corpo)
    assert r.status_code == 200 and r.json()["usuario"]["perfil"] == "ADMIN"
    assert local.get("/api/sessions").status_code == 200  # já entra logado
    # segunda vez não pode (nem deste PC)
    assert local.post("/api/auth/primeiro-admin", json={**corpo, "login": "outro"}).status_code == 409


def test_vigia_sincroniza_sem_login_so_deste_pc(com_usuarios):

    assert _cliente("192.168.0.50").post("/api/sincronizacao").status_code == 401
    assert _cliente("127.0.0.1").post("/api/sincronizacao").status_code != 401


def test_sessao_falsificada_ou_vencida(com_usuarios, monkeypatch):
    token = usuarios.criar_sessao("leonardo")
    assert usuarios.usuario_da_sessao(token)["login"] == "leonardo"
    corpo, assinatura = token.split(".")
    assert usuarios.usuario_da_sessao(corpo + "." + assinatura[::-1]) is None
    assert usuarios.usuario_da_sessao("lixo") is None
    monkeypatch.setattr(usuarios, "DURACAO_SESSAO_S", -10)
    assert usuarios.usuario_da_sessao(usuarios.criar_sessao("leonardo")) is None


def test_registro_de_alteracoes_guarda_quem_fez(tmp_path, monkeypatch):
    monkeypatch.delenv("LOGISTICA_SEM_BANCO", raising=False)
    monkeypatch.setattr(armazenamento, "RAIZ", tmp_path)
    monkeypatch.setattr(armazenamento, "ARQUIVO_DB", tmp_path / "data" / "local" / "t.db")
    marca = armazenamento.USUARIO_ATUAL.set("analista")
    try:
        armazenamento.gravar(tmp_path / "data" / "x.json", {"a": 1})
    finally:
        armazenamento.USUARIO_ATUAL.reset(marca)
    assert armazenamento.status()["ultima_alteracao"]["usuario"] == "analista"
