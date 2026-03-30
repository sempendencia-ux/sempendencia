# models/__init__.py  — todos os schemas Pydantic do SemPendência
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Literal
from datetime import datetime, date

# ── Usuário ───────────────────────────────────────────────────────────────────
class UsuarioCreate(BaseModel):
    email: EmailStr
    password: str
    nome: str
    role: Literal["admin", "operador", "consultor"] = "operador"

class UsuarioUpdate(BaseModel):
    nome: Optional[str] = None
    role: Optional[Literal["admin", "operador", "consultor"]] = None
    password: Optional[str] = None
    whatsapp: Optional[str] = None
    zapi_instance: Optional[str] = None
    zapi_token: Optional[str] = None

class LoginIn(BaseModel):
    email: EmailStr
    password: str

# ── Empresa ───────────────────────────────────────────────────────────────────
class EmpresaCreate(BaseModel):
    razao_social: str
    cnpj: str
    responsavel: str
    email: EmailStr
    telefone: str
    endereco: Optional[str] = None

class EmpresaUpdate(BaseModel):
    razao_social: Optional[str] = None
    responsavel: Optional[str] = None
    email: Optional[EmailStr] = None
    telefone: Optional[str] = None
    endereco: Optional[str] = None
    status: Optional[Literal["ativa", "inativa"]] = None
    govbr_linked: Optional[bool] = None

# ── Motorista ─────────────────────────────────────────────────────────────────
class ToxicologicoInfo(BaseModel):
    ultimo_exame: Optional[date] = None
    proximo_exame: Optional[date] = None
    vencimento: Optional[date] = None
    resultado: Optional[Literal["apto", "inapto", "pendente"]] = None

class CnhInfo(BaseModel):
    numero: Optional[str] = None
    categoria: Optional[str] = None
    validade: Optional[date] = None
    situacao: Optional[str] = None
    pontuacao: Optional[int] = 0
    bloqueios: Optional[List[str]] = []
    suspensao: Optional[bool] = False
    cassacao: Optional[bool] = False
    reciclagem: Optional[bool] = False
    ultima_atualizacao: Optional[datetime] = None

class MotoristaCreate(BaseModel):
    nome: str
    cpf: str
    empresa_id: str
    email: Optional[EmailStr] = None
    telefone: Optional[str] = None
    cnh: Optional[CnhInfo] = None
    toxicologico: Optional[ToxicologicoInfo] = None

class MotoristaUpdate(BaseModel):
    nome: Optional[str] = None
    empresa_id: Optional[str] = None
    email: Optional[EmailStr] = None
    telefone: Optional[str] = None
    status: Optional[Literal["ativo", "inativo"]] = None
    cnh: Optional[CnhInfo] = None
    toxicologico: Optional[ToxicologicoInfo] = None
    nivel_risco: Optional[Literal["baixo", "medio", "alto", "critico"]] = None

# ── Veículo ───────────────────────────────────────────────────────────────────
class VeiculoCreate(BaseModel):
    placa: str
    renavam: Optional[str] = None
    marca: str
    modelo: str
    ano: int
    cor: Optional[str] = None
    empresa_id: str
    motorista_id: Optional[str] = None

class VeiculoUpdate(BaseModel):
    marca: Optional[str] = None
    modelo: Optional[str] = None
    ano: Optional[int] = None
    cor: Optional[str] = None
    empresa_id: Optional[str] = None
    motorista_id: Optional[str] = None
    renavam: Optional[str] = None

# ── Multa ─────────────────────────────────────────────────────────────────────
class MultaCreate(BaseModel):
    auto_infracao: str
    placa: str
    empresa_id: str
    motorista_id: Optional[str] = None
    codigo_infracao: str
    descricao: str
    data_infracao: date
    valor: float
    valor_desconto: Optional[float] = None
    vencimento: date
    local: Optional[str] = None
    orgao_autuador: Optional[str] = None
    origem: Literal["senatran", "renainf", "estadual", "municipal", "federal"] = "senatran"
    gravidade: Optional[Literal["leve", "media", "grave", "gravissima"]] = None
    pontos: Optional[int] = None
    notas: Optional[str] = None

class MultaUpdate(BaseModel):
    motorista_id: Optional[str] = None
    status: Optional[Literal["pendente", "paga", "vencida", "recurso", "cancelada"]] = None
    data_pagamento: Optional[date] = None
    pdf_url: Optional[str] = None
    condutor_indicado: Optional[bool] = None
    notas: Optional[str] = None

# ── Recurso ───────────────────────────────────────────────────────────────────
class RecursoCreate(BaseModel):
    multa_id: str
    tipo: Literal["defesa_previa", "jari", "cetran"]
    motivo: str
    argumentacao: str
    protocolo: Optional[str] = None

class RecursoUpdate(BaseModel):
    protocolo: Optional[str] = None
    status: Optional[Literal["pendente", "protocolado", "em_analise", "deferido", "indeferido"]] = None
    decisao: Optional[str] = None
    data_decisao: Optional[date] = None

# ── ANTT ──────────────────────────────────────────────────────────────────────
class AnttCreate(BaseModel):
    empresa_id: str
    cnpj: str
    auto_infracao: str
    valor: float
    local: Optional[str] = None
    data_infracao: Optional[date] = None
    situacao: Optional[str] = None
    descricao: Optional[str] = None

class AnttUpdate(BaseModel):
    situacao: Optional[str] = None
    valor_atualizado: Optional[float] = None
    notas: Optional[str] = None

# ── Configurações ─────────────────────────────────────────────────────────────
class ConfigUpdate(BaseModel):
    whatsapp_numero: Optional[str] = None
    zapi_instance: Optional[str] = None
    zapi_token: Optional[str] = None
    intervalo_multas_horas: Optional[int] = 6
    intervalo_antt_horas: Optional[int] = 12
    intervalo_cnh_horas: Optional[int] = 24
    intervalo_toxicologico_horas: Optional[int] = 24
    intervalo_recursos_horas: Optional[int] = 6
    automacao_ativa: Optional[bool] = True
    notificacoes_ativas: Optional[bool] = True
    indicacao_automatica: Optional[bool] = True

# ── GOV.BR Sessão ─────────────────────────────────────────────────────────────
class GovBrSessionStatus(BaseModel):
    user_id: str
    sessao_ativa: bool
    ultimo_login: Optional[datetime] = None
    expira_em: Optional[datetime] = None
    cpf_govbr: Optional[str] = None

# ── Notificação ───────────────────────────────────────────────────────────────
class NotificacaoCreate(BaseModel):
    user_id: str
    titulo: str
    mensagem: str
    tipo: Literal["multa", "antt", "cnh", "toxicologico", "recurso", "processo"]
    entidade_tipo: Optional[str] = None
    entidade_id: Optional[str] = None


# ── Assinatura (Stripe) ────────────────────────────────────────────────────────
class PlanoCheckout(BaseModel):
    plano: Literal["essencial","profissional","enterprise"]

class AssinaturaStatus(BaseModel):
    status:       str
    plano:        Optional[str] = None
    trial_ends:   Optional[str] = None
    period_end:   Optional[str] = None
