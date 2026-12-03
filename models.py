"""
Modelos de dados — Fase 1 + Fase 2.
Todos os campos são tipos simples (str/float), sem listas.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class PedidoFaturamento:
    """Pedido extraído do PDF de Solicitação de Faturamento."""

    numero_pedido: str = ""
    numero_pedido_norm: str = ""
    sequencia: str = ""
    numero_solicitacao: str = ""
    data_faturamento: str = ""
    id_item: str = ""
    cliente_codigo: str = ""
    cliente_nome: str = ""
    peso_kg: float = 0.0
    peso_raw: str = ""
    valor_tt: float = 0.0
    valor_tt_raw: str = ""
    cidade: str = ""
    estado: str = ""
    bairro: str = ""
    cidade_destino: str = ""
    estado_destino: str = ""
    bairro_destino: str = ""
    cep: str = ""
    cep_destino: str = ""
    representante: str = ""
    rota_logistica: str = ""
    enriquecido_mestre: str = "NAO"
    observacao_comercial: str = ""
    descricao_item: str = ""
    transportadora: str = ""
    transportadora_codigo: str = ""
    data_producao: str = ""
    of_ano: str = ""
    tipo_frete: str = ""
    aprendizado_aplicado: str = "NAO"
    flag_revisao_llm: str = "NAO"
    sugestao_llm_status: str = ""
    status_ia: str = "NAO_APLICAVEL"
    tipo_frete_regex: str = ""
    is_spyder: str = "NAO"
    is_dimensao_longa: str = "NAO"
    exige_syder: str = "NAO"
    bloco_bruto: str = ""
    erro_extracao: str = ""
    entrega_em: str = ""
    # Remessa p/ industrialização: ida (peso 0) ou volta (com peso)
    industrializacao: str = ""
    entrega_cliente_codigo: str = ""
    # Veio de um dia anterior sem sair (data ISO do 1º dia em que ficou pendente)
    pendente_desde: str = ""
    latitude: Optional[float] = None
    longitude: Optional[float] = None


@dataclass
class RetencaoFiscal:
    """Linha da última aba do XLSB de material não faturado."""

    data: str = ""
    cliente: str = ""
    pedido_raw: str = ""
    pedidos_expandidos: str = ""
    peso_kg: float = 0.0
    motivo_coluna: str = ""
    valor_bloqueio: str = ""
    representante: str = ""
    obs_faturar: str = ""
    erro_extracao: str = ""


@dataclass
class EventoEmail:
    """Evento do relatório de canhotos/coletas no corpo do e-mail MSG."""

    data: str = ""
    cliente: str = ""
    nf: str = ""
    volume: str = ""
    peso_kg: str = ""
    bairro: str = ""
    cidade: str = ""
    observacao: str = ""
    tipo_evento: str = ""
    erro_extracao: str = ""


@dataclass
class PedidoConsolidado:
    """Visão unificada após cruzamento das fontes."""

    numero_pedido: str = ""
    numero_pedido_norm: str = ""
    # Identidade da linha: pedido/ano/item + OF. Um mesmo pedido/item pode ter
    # várias OFs, e o mesmo item+OF pode voltar em outro dia (saldo da produção).
    id_item: str = ""
    of_ano: str = ""
    numero_solicitacao: str = ""
    seq_solicitacao: str = ""
    ja_programado_kg: float = 0.0
    ja_programado_info: str = ""
    representante_codigo: str = ""
    # Consulta ao representante: Dt. Produção a N dias úteis ou mais da data do PDF
    data_referencia: str = ""  # Data para Faturamento do PDF (ISO)
    dias_uteis_antecedencia: int = 0
    consulta_representante: str = ""  # "", LIBERADO, NAO_LIBERADO (pendência é calculada)
    consulta_obs: str = ""
    consulta_em: str = ""
    # Pagamento antecipado: "AGUARDANDO" até o comercial liberar por e-mail
    liberacao_comercial: str = ""
    liberacao_comercial_por: str = ""
    liberacao_comercial_em: str = ""
    liberacao_comercial_obs: str = ""
    # Conferência de retira / coleta (a logística não leva, mas confere a leitura)
    transportadora: str = ""
    transportadora_codigo: str = ""
    aprendizado_aplicado: str = "NAO"
    frete_conferido: str = ""
    frete_conferido_em: str = ""
    # Conferência linha a linha: só linha conferida vai para o Kanban
    conferida: str = ""
    conferida_em: str = ""
    # Horário/dia de recebimento do cliente tirado da observação ("SÓ ABRE AS 8:00")
    obs_recebimento: str = ""
    # Remessa / NF triangular: entrega física em outra empresa
    entrega_em: str = ""
    # Remessa p/ industrialização: ida (peso 0) ou volta (com peso)
    industrializacao: str = ""
    entrega_cliente_codigo: str = ""
    # Veio de um dia anterior sem sair (data ISO do 1º dia em que ficou pendente)
    pendente_desde: str = ""
    # Estava num caminhão que saiu mas NÃO foi entregue (motivo dado pelo operador)
    voltou_da_rota: str = ""
    cliente: str = ""
    cliente_codigo: str = ""
    peso_kg: float = 0.0
    valor_tt: float = 0.0
    cidade: str = ""
    estado: str = ""
    bairro: str = ""
    cidade_destino: str = ""
    estado_destino: str = ""
    bairro_destino: str = ""
    cep: str = ""
    cep_destino: str = ""
    representante: str = ""
    rota_logistica: str = ""
    enriquecido_mestre: str = "NAO"
    status: str = ""
    motivo_bloqueio: str = ""
    tipo_frete: str = ""
    is_spyder: str = "NAO"
    is_dimensao_longa: str = "NAO"
    exige_syder: str = "NAO"
    motivo_alocacao: str = ""
    fontes: str = ""
    auditoria: str = ""
    observacao_comercial: str = ""
    data_producao: str = ""
    revisao_obrigatoria: str = "NAO"
    motivo_quarentena: str = ""
    palavra_chave_quarentena: str = ""
    flag_revisao_llm: str = "NAO"
    sugestao_llm_status: str = ""
    status_ia: str = "NAO_APLICAVEL"
    tipo_frete_regex: str = ""
    hash_id: str = ""
    data_prevista_recebimento: str = ""
    motivo_atraso: str = ""
    fonte_entrada: str = "PDF"
    motivo_adiantamento: str = ""
    representante_autorizou: str = ""
    aceita_antecipacao: str = "SIM"
    latitude: Optional[float] = None
    longitude: Optional[float] = None


@dataclass
class ItemRota:
    """Pedido alocado em uma rota de veículo."""

    numero_pedido: str = ""
    id_carga: str = ""
    id_item: str = ""
    of_ano: str = ""
    # Quando uma linha é dividida entre caminhões: "1/2", "2/2"...
    parte: str = ""
    peso_total_linha: float = 0.0
    # "SIM" enquanto a divisão feita pelo motor não foi conferida pelo operador
    divisao_automatica: str = ""
    obs_recebimento: str = ""
    # Remessa / NF triangular: entrega física em outra empresa
    entrega_em: str = ""
    # Remessa p/ industrialização: ida (peso 0) ou volta (com peso)
    industrializacao: str = ""
    entrega_cliente_codigo: str = ""
    # Veio de um dia anterior sem sair (data ISO do 1º dia em que ficou pendente)
    pendente_desde: str = ""
    data_producao: str = ""
    cliente: str = ""
    cliente_codigo: str = ""
    representante: str = ""
    bairro_destino: str = ""
    cidade_destino: str = ""
    estado_destino: str = ""
    cep_destino: str = ""
    rota_logistica: str = ""
    peso_kg: float = 0.0
    sequencia_lifo: str = ""
    tipo_item: str = "PEDIDO"
    is_spyder: str = "NAO"
    is_dimensao_longa: str = "NAO"
    exige_syder: str = "NAO"
    enriquecido_mestre: str = "NAO"


@dataclass
class RotaVeiculo:
    """Rota montada para um veículo da frota."""

    veiculo_id: str = ""
    veiculo_nome: str = ""
    regiao_predominante: str = ""
    rota_vocacao: str = ""
    capacidade_kg: float = 0.0
    peso_alocado_kg: float = 0.0
    eficiencia_pct: str = ""
    tempo_total_min: str = ""
    teo_minutos: str = ""
    teo_hhmm: str = ""
    segunda_viagem_elegivel: bool = False
    alerta_elastico: bool = False
    mensagem_alerta_elastico: str = ""
    retorno_previsto: str = ""
    qtd_paradas: str = ""
    pedidos_csv: str = ""


@dataclass
class ResultadoRoteirizacao:
    """Resultado completo da roteirização."""

    rotas: str = ""
    backlog_csv: str = ""
    total_alocados: str = ""
    total_backlog: str = ""
