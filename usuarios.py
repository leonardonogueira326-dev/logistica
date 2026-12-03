"""
Usuários do sistema: login, senha e perfil (ADMIN ou OPERADOR).

Mesmo modelo do SteelFlow (login + senha com bcrypt + perfil), para que os
usuários passem para lá quando os dois sistemas forem juntados.

- data/usuarios.json: usuários (sincroniza entre os PCs, como os outros dados).
  A senha nunca é guardada: só o hash bcrypt.
- data/local/segredo_sessao.txt: chave que assina o cookie de sessão. Fica só
  neste PC (cada PC tem a sua; não vai para o GitHub).

ADMIN: tudo, inclusive Mesa de Comando e usuários.
OPERADOR: sobe lista, confere e monta; não muda configuração nem usuários.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import armazenamento

RAIZ = Path(__file__).resolve().parent
ARQUIVO = RAIZ / "data" / "usuarios.json"
ARQUIVO_SEGREDO = RAIZ / "data" / "local" / "segredo_sessao.txt"

PERFIS = ("ADMIN", "OPERADOR")
DURACAO_SESSAO_S = 60 * 60 * 12  # um turno: 12 horas
SENHA_MINIMA = 6
_LOGIN_VALIDO = re.compile(r"^[a-z0-9._-]{2,40}$")

_trava = threading.Lock()


class ErroUsuario(ValueError):
    """Erro de regra (mostrado para quem usa)."""


# ------------------------------------------------------------------ senha
try:  # bcrypt = mesmo formato do SteelFlow
    import bcrypt as _bcrypt
except Exception:  # noqa: BLE001 — sem a biblioteca o sistema ainda abre
    _bcrypt = None


def gerar_hash(senha: str) -> str:
    dados = senha.encode("utf-8")
    if _bcrypt is not None:
        return _bcrypt.hashpw(dados[:72], _bcrypt.gensalt(rounds=12)).decode("ascii")
    sal = secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", dados, sal.encode(), 240_000).hex()
    return f"pbkdf2${sal}${h}"


def confere_senha(senha: str, hash_salvo: str) -> bool:
    if not hash_salvo:
        return False
    dados = senha.encode("utf-8")
    if hash_salvo.startswith("pbkdf2$"):
        try:
            _, sal, h = hash_salvo.split("$", 2)
        except ValueError:
            return False
        calc = hashlib.pbkdf2_hmac("sha256", dados, sal.encode(), 240_000).hex()
        return hmac.compare_digest(calc, h)
    if _bcrypt is None:
        return False
    try:
        return _bcrypt.checkpw(dados[:72], hash_salvo.encode("ascii"))
    except ValueError:
        return False


# ------------------------------------------------------------------ cadastro
def _carregar() -> dict[str, dict[str, Any]]:
    try:
        dados = armazenamento.ler(ARQUIVO)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}
    usuarios = dados.get("usuarios", {}) if isinstance(dados, dict) else {}
    return {k: v for k, v in usuarios.items() if isinstance(v, dict)}


def _salvar(usuarios: dict[str, dict[str, Any]]) -> None:
    ARQUIVO.parent.mkdir(parents=True, exist_ok=True)
    armazenamento.gravar(ARQUIVO, {"usuarios": usuarios})


def publico(u: dict[str, Any]) -> dict[str, Any]:
    """O que pode sair para a tela (nunca o hash)."""
    return {
        "login": u["login"],
        "nome": u.get("nome", ""),
        "perfil": u.get("perfil", "OPERADOR"),
        "ativo": bool(u.get("ativo", True)),
        "criado_em": u.get("criado_em", ""),
        "ultimo_acesso": u.get("ultimo_acesso", ""),
    }


def listar() -> list[dict[str, Any]]:
    return sorted((publico(u) for u in _carregar().values()), key=lambda u: u["nome"].upper())


def existe_algum() -> bool:
    return bool(_carregar())


def normalizar_login(login: str) -> str:
    return str(login or "").strip().lower()


def _validar(login: str, nome: str, perfil: str, senha: str | None) -> None:
    if not _LOGIN_VALIDO.match(login):
        raise ErroUsuario("Usuário: de 2 a 40 letras sem acento, números, ponto, traço ou _.")
    if not nome.strip():
        raise ErroUsuario("Informe o nome.")
    if perfil not in PERFIS:
        raise ErroUsuario("Perfil deve ser ADMIN ou OPERADOR.")
    if senha is not None and len(senha) < SENHA_MINIMA:
        raise ErroUsuario(f"A senha precisa ter pelo menos {SENHA_MINIMA} caracteres.")


def _admins_ativos(usuarios: dict[str, dict[str, Any]]) -> int:
    return sum(1 for u in usuarios.values() if u.get("perfil") == "ADMIN" and u.get("ativo", True))


def criar(login: str, nome: str, senha: str, perfil: str = "OPERADOR") -> dict[str, Any]:
    login = normalizar_login(login)
    perfil = str(perfil or "").upper()
    _validar(login, nome, perfil, senha)
    with _trava:
        usuarios = _carregar()
        if login in usuarios:
            raise ErroUsuario("Já existe um usuário com esse login.")
        usuarios[login] = {
            "login": login,
            "nome": nome.strip(),
            "perfil": perfil,
            "ativo": True,
            "senha_hash": gerar_hash(senha),
            "criado_em": datetime.now().isoformat(timespec="seconds"),
        }
        _salvar(usuarios)
        return publico(usuarios[login])


def alterar(
    login: str,
    *,
    nome: str | None = None,
    perfil: str | None = None,
    ativo: bool | None = None,
    senha: str | None = None,
) -> dict[str, Any]:
    login = normalizar_login(login)
    with _trava:
        usuarios = _carregar()
        if login not in usuarios:
            raise ErroUsuario("Usuário não encontrado.")
        u = dict(usuarios[login])
        if nome is not None:
            u["nome"] = nome.strip()
        if perfil is not None:
            u["perfil"] = str(perfil).upper()
        if ativo is not None:
            u["ativo"] = bool(ativo)
        _validar(login, u.get("nome", ""), u.get("perfil", ""), senha)
        if senha is not None:
            u["senha_hash"] = gerar_hash(senha)
        novo = {**usuarios, login: u}
        if _admins_ativos(novo) == 0:
            raise ErroUsuario("Precisa ficar pelo menos um administrador ativo.")
        _salvar(novo)
        return publico(u)


def autenticar(login: str, senha: str) -> dict[str, Any] | None:
    login = normalizar_login(login)
    u = _carregar().get(login)
    if not u or not u.get("ativo", True):
        # mesmo tempo de resposta com ou sem usuário (não revela quem existe)
        confere_senha(senha, _HASH_FALSO)
        return None
    if not confere_senha(senha, u.get("senha_hash", "")):
        return None
    try:
        with _trava:
            usuarios = _carregar()
            if login in usuarios:
                usuarios[login]["ultimo_acesso"] = datetime.now().isoformat(timespec="seconds")
                _salvar(usuarios)
    except Exception:  # noqa: BLE001 — registrar o acesso nunca impede a entrada
        pass
    return publico(u)


_HASH_FALSO = gerar_hash(secrets.token_hex(8))


# ------------------------------------------------------------------ sessão
def _segredo() -> bytes:
    with _trava:
        try:
            texto = ARQUIVO_SEGREDO.read_text(encoding="ascii").strip()
            if len(texto) >= 32:
                return texto.encode("ascii")
        except OSError:
            pass
        texto = secrets.token_hex(32)
        ARQUIVO_SEGREDO.parent.mkdir(parents=True, exist_ok=True)
        ARQUIVO_SEGREDO.write_text(texto, encoding="ascii")
        return texto.encode("ascii")


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode("ascii").rstrip("=")


def _selo_senha(u: dict[str, Any]) -> str:
    """Muda quando a senha muda: sessões antigas deixam de valer."""
    return hashlib.sha256(str(u.get("senha_hash", "")).encode()).hexdigest()[:12]


def criar_sessao(login: str) -> str:
    login = normalizar_login(login)
    u = _carregar().get(login)
    if not u:
        raise ErroUsuario("Usuário não encontrado.")
    corpo = json.dumps(
        {"l": login, "e": int(time.time()) + DURACAO_SESSAO_S, "s": _selo_senha(u)},
        separators=(",", ":"),
    ).encode()
    assinatura = hmac.new(_segredo(), corpo, hashlib.sha256).digest()
    return f"{_b64(corpo)}.{_b64(assinatura)}"


def usuario_da_sessao(token: str | None) -> dict[str, Any] | None:
    if not token or "." not in token:
        return None
    try:
        p1, p2 = token.split(".", 1)
        corpo = base64.urlsafe_b64decode(p1 + "=" * (-len(p1) % 4))
        assinatura = base64.urlsafe_b64decode(p2 + "=" * (-len(p2) % 4))
    except (ValueError, TypeError):
        return None
    certo = hmac.new(_segredo(), corpo, hashlib.sha256).digest()
    if not hmac.compare_digest(certo, assinatura):
        return None
    try:
        dados = json.loads(corpo)
    except json.JSONDecodeError:
        return None
    if int(dados.get("e", 0)) < time.time():
        return None
    u = _carregar().get(str(dados.get("l", "")))
    if not u or not u.get("ativo", True) or dados.get("s") != _selo_senha(u):
        return None
    return publico(u)


# ------------------------------------------------------------------ tentativas
_falhas: dict[str, list[float]] = {}
MAX_FALHAS = 5
JANELA_S = 300  # 5 falhas em 5 minutos bloqueiam aquele computador por 5 minutos


def bloqueado(origem: str) -> bool:
    agora = time.time()
    recentes = [t for t in _falhas.get(origem, []) if agora - t < JANELA_S]
    _falhas[origem] = recentes
    return len(recentes) >= MAX_FALHAS


def registrar_falha(origem: str) -> None:
    _falhas.setdefault(origem, []).append(time.time())


def limpar_falhas(origem: str) -> None:
    _falhas.pop(origem, None)


def login_desligado() -> bool:
    """Só para os testes antigos e para quem roda o servidor em modo de desenvolvimento."""
    return bool(os.environ.get("LOGISTICA_SEM_LOGIN"))
