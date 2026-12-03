"""FastAPI — orquestrador Superfine Logística (Fase 3)."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from api.routers.auth import router as auth_router  # noqa: E402
from api.routers.sessions import router as sessions_router  # noqa: E402
from api.routers.quadro_mapa import router as quadro_mapa_router  # noqa: E402
from api.routers.quadro_montagem import router as quadro_montagem_router  # noqa: E402
from api.routers.config import router as config_router  # noqa: E402
from api.routers.setup import router as setup_router  # noqa: E402
from api.routers.historico import router as historico_router  # noqa: E402
from api.routers.pedidos_manuais import router as pedidos_manuais_router  # noqa: E402
from api.routers.sincronizacao import router as sincronizacao_router  # noqa: E402
from api.schemas import HealthSchema  # noqa: E402
from config_operacional import carregar_configuracao  # noqa: E402

app = FastAPI(
    title="Superfine Logística API",
    version="4.0.0-fase4",
    description="Orquestra ingestão, validação, roteirização e configuração operacional.",
)

# Uma operação por vez em cada quadro do dia. Cada ação lê o quadro, muda e grava
# de novo: duas ao mesmo tempo (cards arrastados em sequência rápida, duas abas)
# faziam uma apagar a outra. Leituras simples (GET) não esperam, menos a do quadro
# montado, que pode gravar (ex.: tira do caminhão a transportadora a definir).
import re  # noqa: E402
import threading  # noqa: E402

import anyio  # noqa: E402

_ROTA_DO_QUADRO = re.compile(r"^/api/sessions/([^/]+)(/.*)?$")
# threading.Lock (e não asyncio.Lock): vale para qualquer laço de eventos e
# para os testes; a espera roda fora do laço (to_thread) para não travar o servidor.
_travas_quadro: dict[str, threading.Lock] = {}
_travas_globais = threading.Lock()  # pedidos manuais, configuração: uma escrita por vez
_criar_trava = threading.Lock()


def _trava_da_requisicao(metodo: str, caminho: str) -> threading.Lock | None:
    m = _ROTA_DO_QUADRO.match(caminho)
    if m and m.group(1) not in ("upload",):
        resto = m.group(2) or ""
        if metodo != "GET" or resto == "/roteirizacao":
            with _criar_trava:
                return _travas_quadro.setdefault(m.group(1), threading.Lock())
        return None
    if metodo in ("POST", "PUT", "PATCH", "DELETE") and caminho.startswith(("/api/config", "/api/setup", "/api/pedidos-manuais")):
        return _travas_globais
    return None


@app.middleware("http")
async def uma_operacao_por_quadro(request, call_next):
    trava = _trava_da_requisicao(request.method, request.url.path)
    if trava is None:
        return await call_next(request)
    await anyio.to_thread.run_sync(trava.acquire)
    try:
        return await call_next(request)
    finally:
        trava.release()


# Login: toda a API exige usuário logado (cookie de sessão), menos o que a
# tela de entrada e o vigia usam. Mesa de Comando e usuários: só ADMIN.
# Fica por fora da trava do quadro (registrado depois = roda antes).
import armazenamento  # noqa: E402
import usuarios  # noqa: E402
from fastapi.responses import JSONResponse  # noqa: E402

from api.routers.auth import COOKIE as _COOKIE_SESSAO, LOCAIS as _LOCAIS  # noqa: E402

_ABERTAS = {
    "/api/auth/eu", "/api/auth/login", "/api/auth/sair", "/api/auth/primeiro-admin",
    "/api/health", "/api/saude", "/api/versao",
}
_SO_DESTE_PC = {("POST", "/api/sincronizacao"), ("GET", "/api/sincronizacao")}  # o vigia


def _so_admin(metodo: str, caminho: str) -> bool:
    if caminho.startswith("/api/usuarios"):
        return True
    return metodo != "GET" and caminho.startswith(("/api/config", "/api/setup"))


@app.middleware("http")
async def exige_login(request, call_next):
    caminho = request.url.path.rstrip("/") or "/"
    if not caminho.startswith("/api/") or caminho in _ABERTAS or usuarios.login_desligado():
        return await call_next(request)
    if request.method == "OPTIONS":
        return await call_next(request)
    usuario = usuarios.usuario_da_sessao(request.cookies.get(_COOKIE_SESSAO))
    if usuario is None:
        cliente = request.client.host if request.client else ""
        if (request.method, caminho) in _SO_DESTE_PC and cliente in _LOCAIS:
            return await call_next(request)
        return JSONResponse({"detail": "Entre com seu usuário e senha."}, status_code=401)
    if _so_admin(request.method, caminho) and usuario["perfil"] != "ADMIN":
        return JSONResponse({"detail": "Só administrador pode fazer isso."}, status_code=403)
    request.state.usuario = usuario
    marca = armazenamento.USUARIO_ATUAL.set(usuario["login"])
    try:
        return await call_next(request)
    finally:
        armazenamento.USUARIO_ATUAL.reset(marca)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://localhost:8081",
        "http://127.0.0.1:8081",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(sessions_router)
app.include_router(quadro_mapa_router)
app.include_router(quadro_montagem_router)
app.include_router(config_router)
app.include_router(setup_router)
app.include_router(historico_router)
app.include_router(pedidos_manuais_router)
app.include_router(sincronizacao_router)


@app.on_event("startup")
def _init_configuracao() -> None:
    carregar_configuracao()


@app.get("/api/ia/status", tags=["health"])
def ia_status() -> dict:
    from api.llm_local import status_ia

    return status_ia()


from api import versao_codigo as _versao_codigo  # noqa: E402

_COMMIT_RODANDO = _versao_codigo.commit_no_disco(PROJECT_ROOT)


@app.get("/api/versao", tags=["health"])
def versao() -> dict:
    """Versão rodando x pasta x GitHub (a tela avisa se ficou para trás)."""
    return _versao_codigo.situacao(PROJECT_ROOT, _COMMIT_RODANDO)


@app.get("/api/saude", tags=["health"])
def saude() -> dict:
    """Página de saúde (para o hub / monitoramento): versão, banco local, backup e sincronização."""
    import armazenamento
    from api.routers.sincronizacao import ler_status

    try:
        banco = armazenamento.status()
    except Exception as exc:  # noqa: BLE001
        banco = {"ligado": True, "erro": str(exc)}
    versao_atual = _versao_codigo.situacao(PROJECT_ROOT, _COMMIT_RODANDO)
    problemas = []
    if banco.get("erro") or banco.get("integridade", "ok") != "ok":
        problemas.append("banco de dados")
    if banco.get("espelhos_pendentes"):
        problemas.append("arquivos de sincronização pendentes")
    if versao_atual.get("atras_do_github") or versao_atual.get("desatualizado"):
        problemas.append("versão antiga")
    sinc = ler_status(PROJECT_ROOT)
    if sinc.get("estado") == "ERRO":
        problemas.append("sincronização")
    return {"ok": not problemas, "problemas": problemas, "versao": versao_atual, "banco": banco, "sincronizacao": sinc}


@app.on_event("startup")
def _preparar_banco() -> None:
    """Ao ligar: traz os arquivos para o banco local e garante o backup do dia (em segundo plano)."""
    import threading

    import armazenamento

    def tarefa() -> None:
        try:
            armazenamento.importar_tudo()
            armazenamento._backup_se_virou_o_dia()
        except Exception:  # noqa: BLE001
            pass
        try:  # já deixa pronta a situação dos itens no sistema da empresa
            import dados_empresa

            dados_empresa.situacao_itens()
        except Exception:  # noqa: BLE001 — nunca impede o sistema de abrir
            pass

    threading.Thread(target=tarefa, daemon=True).start()


@app.get("/api/health", response_model=HealthSchema, tags=["health"])
def health() -> HealthSchema:
    return HealthSchema()


# --------------------------------------------------------------- modo servidor
# Se o frontend foi compilado (npm run build), o próprio FastAPI serve as telas:
# um processo, uma porta (http://SERVIDOR:8000), sem Node rodando em produção.
_FRONT = PROJECT_ROOT / "route-genius-main" / "dist" / "client"
_SHELL = _FRONT / "_shell.html"
# No Windows, o Python lê os tipos de arquivo do registro, que muitas vezes
# diz que .js é "text/plain". O navegador então recusa os scripts e a tela
# fica em branco. Fixamos os tipos aqui.
import mimetypes as _mimetypes

for _ext, _tipo in {
    ".js": "application/javascript",
    ".mjs": "application/javascript",
    ".css": "text/css",
    ".svg": "image/svg+xml",
    ".json": "application/json",
    ".woff2": "font/woff2",
    ".html": "text/html",
}.items():
    _mimetypes.add_type(_tipo, _ext)

if _SHELL.exists():
    from fastapi import HTTPException as _HTTPException
    from fastapi.responses import FileResponse
    from fastapi.staticfiles import StaticFiles

    app.mount("/assets", StaticFiles(directory=_FRONT / "assets"), name="assets")

    @app.get("/{caminho:path}", include_in_schema=False)
    def _spa(caminho: str):
        if caminho.startswith("api/"):
            raise _HTTPException(status_code=404)
        arquivo = (_FRONT / caminho).resolve()
        if caminho and arquivo.is_file() and _FRONT.resolve() in arquivo.parents:
            return FileResponse(arquivo)
        return FileResponse(_SHELL)
