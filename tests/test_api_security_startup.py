"""Testes da validação de configuração em produção (api/index.py).

Roda cada cenário num subprocesso Python limpo (em vez de
importlib.reload no processo de teste) porque `index` é importado por
outros arquivos de teste sob o mesmo nome de módulo via manipulação de
sys.path — reimportar/recarregar no mesmo processo arriscaria poluir
sys.modules para os demais testes da suíte, tornando a ordem de
execução relevante. Um subprocesso isola completamente o estado.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
API_DIR = RAIZ / "api"
SRC_DIR = RAIZ / "src"

_CODIGO_IMPORTAR_INDEX = (
    "import sys; "
    f"sys.path.insert(0, {str(SRC_DIR)!r}); "
    f"sys.path.insert(0, {str(API_DIR)!r}); "
    "import index"
)


_VARIAVEIS_LOGIN = (
    "ALFRED_EMPRESA_RAZAO_SOCIAL",
    "ALFRED_EMPRESA_CNPJ",
    "ALFRED_EMPRESA_ENDERECO",
    "ALFRED_DPO_NOME",
    "ALFRED_DPO_EMAIL",
    "ALFRED_EMAIL_SUPORTE",
    "SUPABASE_URL",
    "SUPABASE_ANON_KEY",
    "SUPABASE_SERVICE_ROLE_KEY",
    "STRIPE_SECRET_KEY",
    "STRIPE_PRICE_ID",
    "STRIPE_WEBHOOK_SECRET",
)
_LOGIN_COMPLETO = {
    "SUPABASE_URL": "https://exemplo.supabase.co",
    "SUPABASE_ANON_KEY": "anon-publica",
    "SUPABASE_SERVICE_ROLE_KEY": "service-role-secreta",
    "STRIPE_SECRET_KEY": "sk_test_x",
    "STRIPE_PRICE_ID": "price_x",
    "STRIPE_WEBHOOK_SECRET": "whsec_x",
    "ALFRED_EMPRESA_RAZAO_SOCIAL": "Empresa Exemplo Ltda",
    "ALFRED_EMPRESA_CNPJ": "00.000.000/0001-00",
    "ALFRED_EMPRESA_ENDERECO": "Rua Exemplo, 1 — São Paulo/SP",
    "ALFRED_DPO_NOME": "Fulano de Tal",
    "ALFRED_DPO_EMAIL": "privacidade@exemplo.com",
    "ALFRED_EMAIL_SUPORTE": "suporte@exemplo.com",
}


def _rodar_import_em_subprocesso(env_extra: dict[str, str]) -> subprocess.CompletedProcess:
    import os

    removidas = ("VERCEL_ENV", "APP_ACCESS_CODE", "ALFRED_MODO_LOCAL", *_VARIAVEIS_LOGIN)
    env = {k: v for k, v in os.environ.items() if k not in removidas}
    env.update(env_extra)
    return subprocess.run(
        [sys.executable, "-c", _CODIGO_IMPORTAR_INDEX],
        capture_output=True,
        text=True,
        env=env,
        timeout=60,
    )


def test_producao_sem_login_configurado_recusa_subir():
    resultado = _rodar_import_em_subprocesso({"VERCEL_ENV": "production"})
    assert resultado.returncode != 0
    assert "SUPABASE_ANON_KEY" in resultado.stderr
    assert "RuntimeError" in resultado.stderr


def test_producao_com_login_pela_metade_recusa_subir():
    # Só a URL não basta: sem a chave anon não há login, sem a service_role
    # não há banco por empresa.
    resultado = _rodar_import_em_subprocesso({"VERCEL_ENV": "production", "SUPABASE_URL": "https://x.supabase.co"})
    assert resultado.returncode != 0
    assert "SUPABASE_SERVICE_ROLE_KEY" in resultado.stderr


def test_codigo_de_acesso_antigo_nao_substitui_o_login_em_producao():
    resultado = _rodar_import_em_subprocesso({"VERCEL_ENV": "production", "APP_ACCESS_CODE": "um-codigo"})
    assert resultado.returncode != 0


def test_producao_com_login_configurado_sobe_normalmente():
    resultado = _rodar_import_em_subprocesso({"VERCEL_ENV": "production", **_LOGIN_COMPLETO})
    assert resultado.returncode == 0, resultado.stderr


def test_sem_login_e_sem_modo_local_recusa_subir_em_qualquer_hospedagem():
    # Auditoria de 10/11/2026: a trava só olhava VERCEL_ENV; na Cloudflare
    # (ou em qualquer servidor) o Alfred subia aberto, sem login.
    for ambiente in ({}, {"VERCEL_ENV": "preview"}):
        resultado = _rodar_import_em_subprocesso(ambiente)
        assert resultado.returncode != 0, ambiente
        assert "ALFRED_MODO_LOCAL" in resultado.stderr


def test_variaveis_do_deploy_cloudflare_sem_chave_de_login_recusam_subir():
    # Exatamente o que deploy/cloudflare/src/index.js repassava ao container.
    resultado = _rodar_import_em_subprocesso(
        {"SUPABASE_URL": "https://x.supabase.co", "SUPABASE_SERVICE_ROLE_KEY": "service-role-secreta"}
    )
    assert resultado.returncode != 0
    assert "SUPABASE_ANON_KEY" in resultado.stderr


def test_modo_local_ligado_de_proposito_sobe_com_aviso():
    resultado = _rodar_import_em_subprocesso({"ALFRED_MODO_LOCAL": "1"})
    assert resultado.returncode == 0, resultado.stderr
    assert "modo_local" in resultado.stdout


def test_modo_local_nunca_vale_em_producao():
    resultado = _rodar_import_em_subprocesso({"VERCEL_ENV": "production", "ALFRED_MODO_LOCAL": "1"})
    assert resultado.returncode != 0


def test_fora_da_vercel_com_login_configurado_sobe():
    resultado = _rodar_import_em_subprocesso(dict(_LOGIN_COMPLETO))
    assert resultado.returncode == 0, resultado.stderr


def test_producao_sem_cobranca_configurada_recusa_subir():
    # Login sem Stripe deixaria o produto inteiro de graça em produção.
    sem_stripe = {k: v for k, v in _LOGIN_COMPLETO.items() if not k.startswith("STRIPE_")}
    resultado = _rodar_import_em_subprocesso({"VERCEL_ENV": "production", **sem_stripe})
    assert resultado.returncode != 0
    assert "STRIPE_SECRET_KEY" in resultado.stderr


def test_producao_sem_dados_da_empresa_nos_termos_recusa_subir():
    # Termos e Privacidade sem razão social, CNPJ e contato do DPO não valem.
    sem_dpo = {k: v for k, v in _LOGIN_COMPLETO.items() if k != "ALFRED_DPO_EMAIL"}
    resultado = _rodar_import_em_subprocesso({"VERCEL_ENV": "production", **sem_dpo})
    assert resultado.returncode != 0
    assert "ALFRED_DPO_EMAIL" in resultado.stderr
