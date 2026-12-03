"""Entrada no sistema (login), saída e cadastro de usuários."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field

import usuarios

router = APIRouter(tags=["auth"])

COOKIE = "logistica_sessao"
LOCAIS = {"127.0.0.1", "::1", "localhost"}


def origem(request: Request) -> str:
    return request.client.host if request.client else "?"


def deste_pc(request: Request) -> bool:
    return origem(request) in LOCAIS


def _gravar_cookie(response: Response, login: str) -> None:
    response.set_cookie(
        COOKIE,
        usuarios.criar_sessao(login),
        max_age=usuarios.DURACAO_SESSAO_S,
        httponly=True,
        samesite="lax",
        path="/",
    )


class LoginBody(BaseModel):
    login: str = Field(min_length=1, max_length=60)
    senha: str = Field(min_length=1, max_length=200)


class NovoUsuarioBody(BaseModel):
    login: str = Field(min_length=1, max_length=60)
    nome: str = Field(min_length=1, max_length=120)
    senha: str = Field(min_length=1, max_length=200)
    perfil: str = "OPERADOR"


class AlterarUsuarioBody(BaseModel):
    nome: str | None = Field(default=None, max_length=120)
    perfil: str | None = None
    ativo: bool | None = None
    senha: str | None = Field(default=None, max_length=200)


class TrocarSenhaBody(BaseModel):
    senha_atual: str = Field(min_length=1, max_length=200)
    senha_nova: str = Field(min_length=1, max_length=200)


@router.get("/api/auth/eu")
def eu(request: Request) -> dict:
    """Quem está logado. Sem ninguém cadastrado, diz se este PC pode criar o primeiro admin."""
    if usuarios.login_desligado():
        return {"usuario": {"login": "dev", "nome": "Desenvolvimento", "perfil": "ADMIN", "ativo": True},
                "primeiro_acesso": False, "pode_criar_primeiro": False}
    usuario = usuarios.usuario_da_sessao(request.cookies.get(COOKIE))
    primeiro = not usuarios.existe_algum()
    return {
        "usuario": usuario,
        "primeiro_acesso": primeiro,
        "pode_criar_primeiro": primeiro and deste_pc(request),
    }


@router.post("/api/auth/login")
def entrar(body: LoginBody, request: Request, response: Response) -> dict:
    quem = origem(request)
    if usuarios.bloqueado(quem):
        raise HTTPException(429, "Muitas tentativas erradas. Espere 5 minutos e tente de novo.")
    usuario = usuarios.autenticar(body.login, body.senha)
    if not usuario:
        usuarios.registrar_falha(quem)
        raise HTTPException(401, "Usuário ou senha inválidos.")
    usuarios.limpar_falhas(quem)
    _gravar_cookie(response, usuario["login"])
    return {"usuario": usuario}


@router.post("/api/auth/sair")
def sair(response: Response) -> dict:
    response.delete_cookie(COOKIE, path="/")
    return {"ok": True}


@router.post("/api/auth/primeiro-admin")
def primeiro_admin(body: NovoUsuarioBody, request: Request, response: Response) -> dict:
    """Só quando não há nenhum usuário, e só a partir deste PC (nunca pela rede)."""
    if usuarios.existe_algum():
        raise HTTPException(409, "Já existe usuário cadastrado. Entre com login e senha.")
    if not deste_pc(request):
        raise HTTPException(403, "O primeiro administrador só pode ser criado no PC onde o sistema roda.")
    try:
        usuario = usuarios.criar(body.login, body.nome, body.senha, "ADMIN")
    except usuarios.ErroUsuario as e:
        raise HTTPException(400, str(e)) from e
    _gravar_cookie(response, usuario["login"])
    return {"usuario": usuario}


@router.post("/api/auth/senha")
def trocar_minha_senha(body: TrocarSenhaBody, request: Request, response: Response) -> dict:
    atual = request.state.usuario
    if not usuarios.autenticar(atual["login"], body.senha_atual):
        raise HTTPException(400, "Senha atual errada.")
    try:
        usuario = usuarios.alterar(atual["login"], senha=body.senha_nova)
    except usuarios.ErroUsuario as e:
        raise HTTPException(400, str(e)) from e
    _gravar_cookie(response, usuario["login"])  # a sessão antiga deixa de valer
    return {"usuario": usuario}


# --------------------------------------------------------------- só ADMIN
@router.get("/api/usuarios")
def listar_usuarios() -> dict:
    return {"usuarios": usuarios.listar()}


@router.post("/api/usuarios")
def criar_usuario(body: NovoUsuarioBody) -> dict:
    try:
        return {"usuario": usuarios.criar(body.login, body.nome, body.senha, body.perfil)}
    except usuarios.ErroUsuario as e:
        raise HTTPException(400, str(e)) from e


@router.patch("/api/usuarios/{login}")
def alterar_usuario(login: str, body: AlterarUsuarioBody) -> dict:
    try:
        return {"usuario": usuarios.alterar(
            login, nome=body.nome, perfil=body.perfil, ativo=body.ativo,
            senha=body.senha or None,
        )}
    except usuarios.ErroUsuario as e:
        raise HTTPException(400, str(e)) from e
