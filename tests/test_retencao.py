"""G8 (LGPD, parte de código): exclusão dos dados ao cancelar e retenção
configurável até 12 meses — src/retencao.py e a rota do agendador.
Banco e Storage falsos em memória; nenhum dado real."""

from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import auditoria  # noqa: E402
import conta  # noqa: E402
import retencao  # noqa: E402

AGORA = datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc)


def _iso(dias_atras: float) -> str:
    return (AGORA - timedelta(days=dias_atras)).isoformat()


class _Consulta:
    def __init__(self, banco, nome):
        self.banco, self.nome, self.filtros, self.modo = banco, nome, [], "select"

    def select(self, *_a, **_k):
        return self

    def delete(self):
        self.modo = "delete"
        return self

    def eq(self, campo, valor):
        self.filtros.append(lambda l, c=campo, v=valor: l.get(c) == v)
        return self

    def lt(self, campo, valor):
        self.filtros.append(lambda l, c=campo, v=valor: l.get(c) is not None and l[c] < v)
        return self

    def in_(self, campo, valores):
        self.filtros.append(lambda l, c=campo, v=tuple(valores): l.get(c) in v)
        return self

    def range(self, *_a):
        return self

    def limit(self, *_a):
        return self

    def execute(self):
        linhas = self.banco.tabelas.setdefault(self.nome, [])
        casa = [l for l in linhas if all(f(l) for f in self.filtros)]
        if self.modo == "delete":
            linhas[:] = [l for l in linhas if l not in casa]
        return type("R", (), {"data": [dict(l) for l in casa]})()


class _Balde:
    def __init__(self, banco):
        self.banco = banco

    def remove(self, caminhos):
        self.banco.removidos_storage.extend(caminhos)
        return []


class _Storage:
    def __init__(self, banco):
        self.banco = banco

    def from_(self, _nome):
        return _Balde(self.banco)


class _Banco:
    def __init__(self):
        self.removidos_storage: list[str] = []
        self.storage = _Storage(self)
        self.tabelas = {
            "assinaturas": [
                # cancelada há 40 dias: some
                {"tenant_id": "cancelada-antiga", "status": "canceled", "atualizado_em": _iso(40)},
                # cancelada há 3 dias: ainda dentro do prazo
                {"tenant_id": "cancelada-recente", "status": "canceled", "atualizado_em": _iso(3)},
                # ativa, mesmo antiga: nunca
                {"tenant_id": "ativa", "status": "active", "atualizado_em": _iso(400)},
                # inadimplente: não é cancelamento (vira Recruta, item 4)
                {"tenant_id": "inadimplente", "status": "past_due", "atualizado_em": _iso(400)},
            ],
            "pedidos_historico": [
                {"tenant_id": t, "id_pedido": "P1"} for t in ("cancelada-antiga", "cancelada-recente", "ativa")
            ],
            "chat_logs": [
                {"tenant_id": "ativa", "criado_em": _iso(400)},
                {"tenant_id": "ativa", "criado_em": _iso(10)},
                {"tenant_id": "cancelada-antiga", "criado_em": _iso(10)},
            ],
            "snapshots_importacao": [{"tenant_id": "ativa", "criado_em": _iso(400)}],
            "decisoes_compra": [{"tenant_id": "cancelada-antiga", "sku": "X", "criado_em": _iso(10)}],
            "dados_empresa": [{"tenant_id": "cancelada-antiga", "chave": "perfil"}],
            "analise_jobs": [
                {
                    "id": "j1",
                    "tenant_id": "cancelada-antiga",
                    "criado_em": _iso(10),
                    "arquivos": ["cancelada-antiga/j1/0_v.csv"],
                },
                {"id": "j2", "tenant_id": "ativa", "criado_em": _iso(400), "arquivos": ["ativa/j2/0_v.csv"]},
                {"id": "j3", "tenant_id": "ativa", "criado_em": _iso(5), "arquivos": ["ativa/j3/0_v.csv"]},
            ],
        }

    def table(self, nome):
        return _Consulta(self, nome)


@pytest.fixture
def banco(monkeypatch):
    b = _Banco()
    monkeypatch.setattr(retencao, "_obter_client", lambda: b)
    import historico

    monkeypatch.setattr(historico, "_obter_client", lambda: None)  # auditoria em memória
    auditoria.limpar()
    for var in ("ALFRED_RETENCAO_MESES", "ALFRED_DIAS_EXCLUSAO_APOS_CANCELAR"):
        monkeypatch.delenv(var, raising=False)
    return b


@pytest.mark.parametrize(
    "valor, esperado",
    [(None, 12), ("12", 12), ("6", 6), ("1", 1), ("24", 12), ("0", 1), ("-3", 1), ("abc", 12), ("", 12)],
)
def test_retencao_configuravel_ate_12_meses(monkeypatch, valor, esperado):
    if valor is None:
        monkeypatch.delenv("ALFRED_RETENCAO_MESES", raising=False)
    else:
        monkeypatch.setenv("ALFRED_RETENCAO_MESES", valor)
    assert retencao.meses_retencao() == esperado


@pytest.mark.parametrize("valor, esperado", [(None, 30), ("0", 0), ("15", 15), ("400", 90), ("x", 30), ("-1", 0)])
def test_prazo_de_exclusao_apos_cancelar(monkeypatch, valor, esperado):
    if valor is None:
        monkeypatch.delenv("ALFRED_DIAS_EXCLUSAO_APOS_CANCELAR", raising=False)
    else:
        monkeypatch.setenv("ALFRED_DIAS_EXCLUSAO_APOS_CANCELAR", valor)
    assert retencao.dias_exclusao_apos_cancelar() == esperado


def test_conta_cancelada_alem_do_prazo_tem_os_dados_apagados(banco):
    resultado = retencao.excluir_contas_canceladas(agora=AGORA)
    assert resultado["contas"] == ["cancelada-antiga"]
    for nome, linhas in banco.tabelas.items():
        assert all(l["tenant_id"] != "cancelada-antiga" for l in linhas), nome
    # As outras continuam.
    restantes = {l["tenant_id"] for l in banco.tabelas["pedidos_historico"]}
    assert restantes == {"cancelada-recente", "ativa"}
    assert {l["tenant_id"] for l in banco.tabelas["assinaturas"]} == {"cancelada-recente", "ativa", "inadimplente"}
    # Planilhas no Storage da conta também.
    assert banco.removidos_storage == ["cancelada-antiga/j1/0_v.csv"]
    acoes = auditoria.listar_memoria("cancelada-antiga")
    assert [a["acao"] for a in acoes] == ["dados_excluidos"]
    assert acoes[0]["detalhes"]["origem"] == "cancelamento"
    assert "pedidos_historico" in acoes[0]["detalhes"]["tabelas"]


def test_exclusao_apos_cancelar_e_idempotente(banco):
    retencao.excluir_contas_canceladas(agora=AGORA)
    segunda = retencao.excluir_contas_canceladas(agora=AGORA)
    assert segunda["contas"] == []


def test_prazo_zero_apaga_ja_no_cancelamento(banco, monkeypatch):
    monkeypatch.setenv("ALFRED_DIAS_EXCLUSAO_APOS_CANCELAR", "0")
    resultado = retencao.excluir_contas_canceladas(agora=AGORA)
    assert sorted(resultado["contas"]) == ["cancelada-antiga", "cancelada-recente"]


def test_retencao_apaga_registros_antigos_e_mantem_os_recentes(banco):
    resultado = retencao.aplicar_retencao(agora=AGORA)
    assert resultado["meses"] == 12
    assert [l["criado_em"] for l in banco.tabelas["chat_logs"] if l["tenant_id"] == "ativa"] == [_iso(10)]
    assert banco.tabelas["snapshots_importacao"] == []
    assert [j["id"] for j in banco.tabelas["analise_jobs"]] == ["j1", "j3"]
    assert banco.removidos_storage == ["ativa/j2/0_v.csv"]
    # Histórico de pedidos é a base da previsão: fica enquanto a conta existir.
    assert len(banco.tabelas["pedidos_historico"]) == 3
    assert resultado["linhas"] == 3
    acoes = auditoria.listar_memoria()
    assert [a["acao"] for a in acoes] == ["retencao_aplicada"]
    assert acoes[0]["detalhes"]["meses"] == 12


def test_retencao_menor_apaga_mais(banco, monkeypatch):
    monkeypatch.setenv("ALFRED_RETENCAO_MESES", "1")
    retencao.aplicar_retencao(agora=AGORA)
    # 10 dias ainda fica; 400 dias some.
    assert len(banco.tabelas["chat_logs"]) == 2


def test_excluir_conta_pelo_titular_tambem_apaga_fila_e_planilhas(banco, monkeypatch):
    monkeypatch.setattr(conta, "_obter_client", lambda: banco)
    monkeypatch.setattr(conta, "_remover_usuario_do_login", lambda _id: None)
    monkeypatch.delenv("STRIPE_SECRET_KEY", raising=False)
    usuario = type("U", (), {"id": "cancelada-recente", "tenant_id": "cancelada-recente", "email": "x@exemplo.com"})()
    banco.tabelas["analise_jobs"].append(
        {
            "id": "j9",
            "tenant_id": "cancelada-recente",
            "criado_em": _iso(1),
            "arquivos": ["cancelada-recente/j9/0_v.csv"],
        }
    )
    conta.excluir_conta(usuario)
    assert all(l["tenant_id"] != "cancelada-recente" for ls in banco.tabelas.values() for l in ls)
    assert banco.removidos_storage == ["cancelada-recente/j9/0_v.csv"]
    assert "analise_jobs" in conta.TABELAS_DO_CLIENTE
    acoes = auditoria.listar_memoria("cancelada-recente")
    assert [a["acao"] for a in acoes] == ["dados_excluidos"]
    assert acoes[0]["detalhes"]["origem"] == "pedido_do_titular"


def test_rota_do_agendador_exige_segredo_e_roda_as_duas_rotinas(banco, monkeypatch):
    import index

    cliente = TestClient(index.app, raise_server_exceptions=False)
    monkeypatch.delenv("CRON_SECRET", raising=False)
    assert cliente.get("/api/interno/retencao").status_code == 401
    segredo = "s" * 40
    monkeypatch.setenv("CRON_SECRET", segredo)
    assert cliente.get("/api/interno/retencao", headers={"Authorization": "Bearer errado"}).status_code == 401
    resposta = cliente.get("/api/interno/retencao", headers={"Authorization": f"Bearer {segredo}"})
    assert resposta.status_code == 200, resposta.text
    corpo = resposta.json()
    assert corpo["exclusao"]["contas"] == 1
    assert corpo["retencao"]["meses"] == 12


def test_politica_de_privacidade_mostra_operadores_e_prazos_configurados(monkeypatch):
    import index

    monkeypatch.setenv("ALFRED_RETENCAO_MESES", "6")
    monkeypatch.setenv("ALFRED_DIAS_EXCLUSAO_APOS_CANCELAR", "15")
    pagina = TestClient(index.app).get("/privacidade").text
    for operador in ("Supabase", "Vercel", "Anthropic", "Stripe", "Upstash", "Sentry"):
        assert operador in pagina, operador
    assert "art. 33" in pagina  # transferência internacional
    assert "6 meses" in pagina and "15 dias depois do cancelamento" in pagina
    assert "{{RETENCAO_MESES}}" not in pagina and "{{DIAS_EXCLUSAO}}" not in pagina
