"""Testes de src/calendario_comercial.py e do efeito das datas comerciais
na previsão (src/forecast.py)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from calendario_comercial import (  # noqa: E402
    CalendarioInvalido,
    DataComercial,
    carregar_calendario,
    interpretar_calendario,
)
from forecast import prever_demanda  # noqa: E402

BLACK_FRIDAY = {
    "nome": "Black Friday",
    "regra": {"tipo": "dia_da_semana_do_mes", "mes": 11, "dia_semana": "quinta", "ordem": 4, "deslocamento_dias": 1},
    "dias_antes": 3,
    "dias_depois": 3,
    "fator_manual": None,
}


# ---------------------------------------------------------------------------
# Regras de data
# ---------------------------------------------------------------------------


def test_black_friday_e_dia_seguinte_a_quarta_quinta_de_novembro():
    bf = interpretar_calendario({"datas": [BLACK_FRIDAY]})[0]
    assert bf.ocorrencias(2026) == [pd.Timestamp("2026-11-27")]
    assert bf.ocorrencias(2025) == [pd.Timestamp("2025-11-28")]
    assert bf.ocorrencias(2024) == [pd.Timestamp("2024-11-29")]


def test_dia_das_maes_segundo_domingo_de_maio_e_ultimo_dia_da_semana():
    maes = DataComercial("Mães", {"tipo": "dia_da_semana_do_mes", "mes": 5, "dia_semana": "domingo", "ordem": 2})
    assert maes.ocorrencias(2026) == [pd.Timestamp("2026-05-10")]
    ultima_sexta = DataComercial("x", {"tipo": "dia_da_semana_do_mes", "mes": 1, "dia_semana": "sexta", "ordem": -1})
    assert ultima_sexta.ocorrencias(2027) == [pd.Timestamp("2027-01-29")]


def test_regra_fixa_29_de_fevereiro_so_em_ano_bissexto():
    d = DataComercial("bissexto", {"tipo": "fixa", "mes": 2, "dia": 29})
    assert d.ocorrencias(2028) == [pd.Timestamp("2028-02-29")]
    assert d.ocorrencias(2027) == []


def test_regra_datas_avulsas_e_janelas():
    carnaval = DataComercial("Carnaval", {"tipo": "datas", "datas": ["2027-02-08", "2028-02-28"]}, dias_antes=2)
    janelas = carnaval.janelas(pd.Timestamp("2027-01-01"), pd.Timestamp("2027-12-31"))
    assert janelas == [(pd.Timestamp("2027-02-08"), pd.Timestamp("2027-02-06"), pd.Timestamp("2027-02-08"))]


def test_janela_que_atravessa_o_ano():
    d = DataComercial("Réveillon", {"tipo": "fixa", "mes": 1, "dia": 1}, dias_antes=3)
    janelas = d.janelas(pd.Timestamp("2026-12-30"), pd.Timestamp("2026-12-31"))
    assert janelas == [(pd.Timestamp("2027-01-01"), pd.Timestamp("2026-12-29"), pd.Timestamp("2027-01-01"))]


# ---------------------------------------------------------------------------
# Validação do arquivo
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "item, trecho_erro",
    [
        ({"regra": {"tipo": "fixa", "mes": 1, "dia": 1}}, "precisa de um 'nome'"),
        ({"nome": "x", "regra": {"tipo": "fixa", "mes": 13, "dia": 1}}, "mes"),
        ({"nome": "x", "regra": {"tipo": "fixa", "mes": 4, "dia": 31}}, "não tem dia 31"),
        ({"nome": "x", "regra": {"tipo": "dia_da_semana_do_mes", "mes": 5, "dia_semana": "feriado", "ordem": 2}}, "dia_semana"),
        ({"nome": "x", "regra": {"tipo": "dia_da_semana_do_mes", "mes": 5, "dia_semana": "domingo", "ordem": 5}}, "ordem"),
        ({"nome": "x", "regra": {"tipo": "datas", "datas": []}}, "lista não vazia"),
        ({"nome": "x", "regra": {"tipo": "datas", "datas": ["não é data"]}}, "data inválida"),
        ({"nome": "x", "regra": {"tipo": "lua_cheia"}}, "tipo de regra desconhecido"),
        ({"nome": "x", "regra": {"tipo": "fixa", "mes": 1, "dia": 1}, "dias_antes": -1}, "dias_antes"),
        ({"nome": "x", "regra": {"tipo": "fixa", "mes": 1, "dia": 1}, "fator_manual": 50}, "fator_manual"),
    ],
)
def test_calendario_invalido_explica_o_motivo(item, trecho_erro):
    with pytest.raises(CalendarioInvalido, match=trecho_erro):
        interpretar_calendario({"datas": [item]})


def test_nome_duplicado_e_invalido():
    with pytest.raises(CalendarioInvalido, match="mais de uma vez"):
        interpretar_calendario({"datas": [BLACK_FRIDAY, BLACK_FRIDAY]})


def test_data_inativa_e_ignorada():
    datas = interpretar_calendario({"datas": [BLACK_FRIDAY | {"ativo": False}]})
    assert datas == []


def test_arquivo_padrao_do_repositorio_e_valido_e_tem_as_datas_pedidas():
    nomes = {d.nome for d in carregar_calendario()}
    for esperado in ("Black Friday", "Natal", "Dia das Mães", "Dia dos Namorados", "Dia do Consumidor", "11.11", "12.12"):
        assert esperado in nomes


def test_caminho_via_variavel_de_ambiente(tmp_path, monkeypatch):
    arquivo = tmp_path / "meu.json"
    arquivo.write_text(json.dumps({"datas": [BLACK_FRIDAY]}), encoding="utf-8")
    monkeypatch.setenv("ALFRED_CALENDARIO_COMERCIAL", str(arquivo))
    assert [d.nome for d in carregar_calendario()] == ["Black Friday"]


def test_json_quebrado_vira_erro_legivel(tmp_path):
    arquivo = tmp_path / "quebrado.json"
    arquivo.write_text("{datas: [", encoding="utf-8")
    with pytest.raises(CalendarioInvalido, match="JSON inválido"):
        carregar_calendario(arquivo)


# ---------------------------------------------------------------------------
# Efeito na previsão
# ---------------------------------------------------------------------------

HOJE = pd.Timestamp("2026-11-01")


def _serie_com_black_friday(sku: str, nivel: float, efeito: float, n_dias: int = 800) -> pd.DataFrame:
    datas = pd.date_range(end=HOJE - pd.Timedelta(days=1), periods=n_dias, freq="D")
    valores = np.full(n_dias, nivel)
    bf = interpretar_calendario({"datas": [BLACK_FRIDAY]})[0]
    for _, ini, fim in bf.janelas(datas[0], datas[-1]):
        valores[(datas >= ini) & (datas <= fim)] *= efeito
    return pd.DataFrame({"data": datas, "sku": sku, "canal": "Shopee", "quantidade": valores, "preco_unitario": 10.0})


def _calendario(**extra) -> list[DataComercial]:
    return interpretar_calendario({"datas": [BLACK_FRIDAY | extra]})


def test_efeito_da_black_friday_medido_no_historico_e_aplicado_no_futuro():
    r = prever_demanda(_serie_com_black_friday("A", 20.0, 3.0), HOJE, horizonte_dias=40, calendario=_calendario())
    futuro = pd.date_range(HOJE, periods=40)
    na_bf = (futuro >= "2026-11-24") & (futuro <= "2026-11-30")
    assert np.allclose(r.diaria[0, na_bf], 60.0, rtol=0.02)
    assert np.allclose(r.diaria[0, ~na_bf], 20.0, rtol=0.02)
    aplicado = r.detalhes.loc[0, "datas_comerciais"]
    assert len(aplicado) == 1
    assert aplicado[0]["nome"] == "Black Friday"
    assert aplicado[0]["fator"] == pytest.approx(3.0, rel=0.02)
    assert aplicado[0]["origem"] == "medido na loja"
    assert aplicado[0]["ocorrencias_medidas"] == 2


def test_black_friday_nao_infla_a_demanda_base_nem_novembro():
    # Hoje logo depois da BF de 2026: a BF está nos últimos 28 dias.
    hoje = pd.Timestamp("2026-12-05")
    datas = pd.date_range(end=hoje - pd.Timedelta(days=1), periods=400, freq="D")
    valores = np.where((datas >= "2026-11-24") & (datas <= "2026-11-30"), 100.0, 10.0)
    vendas = pd.DataFrame({"data": datas, "sku": "A", "canal": "Shopee", "quantidade": valores, "preco_unitario": 1.0})
    r = prever_demanda(vendas, hoje, calendario=_calendario())
    assert r.detalhes.loc[0, "demanda_base"] == pytest.approx(10.0)


def test_categoria_com_volume_proprio_usa_o_efeito_da_categoria():
    a = _serie_com_black_friday("A", 30.0, 4.0)
    b = _serie_com_black_friday("B", 30.0, 1.5)
    r = prever_demanda(
        pd.concat([a, b]), HOJE, horizonte_dias=40, categorias={"A": "Eletrônicos", "B": "Casa"}, calendario=_calendario()
    )
    por_sku = dict(zip(r.detalhes["sku"], r.detalhes["datas_comerciais"]))
    assert por_sku["A"][0]["fator"] == pytest.approx(4.0, rel=0.03)
    assert por_sku["A"][0]["origem"] == "medido na categoria Eletrônicos"
    assert por_sku["B"][0]["fator"] == pytest.approx(1.5, rel=0.03)


def test_categoria_de_pouco_volume_usa_o_efeito_da_loja():
    grande = _serie_com_black_friday("GRANDE", 50.0, 2.0)
    pequeno = _serie_com_black_friday("PEQ", 0.05, 6.0)  # ~1,4 unidade na referência
    r = prever_demanda(
        pd.concat([grande, pequeno]), HOJE, horizonte_dias=40, categorias={"PEQ": "Nicho"}, calendario=_calendario()
    )
    por_sku = dict(zip(r.detalhes["sku"], r.detalhes["datas_comerciais"]))
    assert por_sku["PEQ"][0]["origem"] == "medido na loja"


def test_sem_historico_da_data_e_sem_fator_manual_nao_ha_efeito():
    curto = _serie_com_black_friday("A", 20.0, 3.0, n_dias=200)  # não pega nenhuma BF
    r = prever_demanda(curto, HOJE, horizonte_dias=40, calendario=_calendario())
    assert np.allclose(r.diaria, 20.0)
    assert r.detalhes.loc[0, "datas_comerciais"] == []


def test_sem_historico_da_data_usa_fator_manual_do_cliente():
    curto = _serie_com_black_friday("A", 20.0, 3.0, n_dias=200)
    r = prever_demanda(curto, HOJE, horizonte_dias=40, calendario=_calendario(fator_manual=2.0))
    futuro = pd.date_range(HOJE, periods=40)
    na_bf = (futuro >= "2026-11-24") & (futuro <= "2026-11-30")
    assert np.allclose(r.diaria[0, na_bf], 40.0)
    assert r.detalhes.loc[0, "datas_comerciais"][0]["origem"] == "informado pelo cliente"


def test_datas_sobrepostas_vale_o_maior_efeito():
    dia_unico = {"nome": "Mega", "regra": {"tipo": "fixa", "mes": 11, "dia": 27}, "fator_manual": 5.0}
    cal = interpretar_calendario({"datas": [BLACK_FRIDAY | {"fator_manual": 2.0}, dia_unico]})
    curto = _serie_com_black_friday("A", 10.0, 1.0, n_dias=100)
    r = prever_demanda(curto, HOJE, horizonte_dias=40, calendario=cal)
    futuro = pd.date_range(HOJE, periods=40)
    assert r.diaria[0, futuro == "2026-11-27"][0] == pytest.approx(50.0)
    assert r.diaria[0, futuro == "2026-11-26"][0] == pytest.approx(20.0)
