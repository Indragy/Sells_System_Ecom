"""Contrato de um Modo do Alfred. Cada modo é um arquivo em src/modos/ que
cria um `Modo` e chama `registrar(...)`; o resto do sistema (chat, seletor
na interface) lê o registro e nunca conhece um modo pelo nome."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

# Ferramentas do chat que todo modo mantém (ver ia_prompts.FERRAMENTAS_CHAT).
FERRAMENTAS_BASE = (
    "ajustar_teto_orcamento",
    "calcular_preco_venda",
    "informar_promocao_planejada",
    "informar_reforco_evento",
    "consultar_skus",
    # Fase II: contas que qualquer modo pode precisar (a IA chama; o Python calcula).
    "analisar_anuncios",
    "metricas_anuncios",
    "custo_aquisicao_fiscal",
    "custo_importacao",
    "lembrar_regra_empresa",
    "esquecer_regra_empresa",
    "alocar_estoque_canais",
    "lote_economico",
)


@dataclass(frozen=True)
class Modo:
    id: str
    nome: str
    descricao: str
    objetivo: str
    # Acrescentado ao prompt de sistema do chat (objetivo, regras e formato de saída).
    prompt_sistema: str
    # Ferramentas extras deste modo, além de FERRAMENTAS_BASE.
    ferramentas: tuple[str, ...] = ()
    # Pontuação de um item para ordenar recomendações deste modo: maior é melhor.
    pontuar: Callable[[dict, dict], float] = field(default=lambda item, parametros: 0.0, compare=False)
    # Posição no seletor da interface (menor primeiro).
    ordem: int = 100

    def ferramentas_permitidas(self) -> tuple[str, ...]:
        return FERRAMENTAS_BASE + self.ferramentas

    def como_dict(self) -> dict:
        return {
            "id": self.id,
            "nome": self.nome,
            "descricao": self.descricao,
            "objetivo": self.objetivo,
            "ferramentas": list(self.ferramentas_permitidas()),
        }


# Regras comuns a todos os modos, acrescentadas antes do texto do modo.
REGRAS_COMUNS = """
MODO ATIVO: {nome}. Objetivo deste modo: {objetivo}

Regras de todos os modos:
- Toda conta financeira (custo, lucro, margem, ROI, payback, caixa) vem de uma ferramenta. Nunca calcule de cabeça;
  se a ferramenta certa não existe ou falta dado, diga o que falta e pergunte.
- Você só SUGERE. Nenhuma compra, pedido ou publicação acontece sem o usuário confirmar na interface.
- Toda recomendação mostra: premissas usadas, fonte dos dados e nível de confiança (alta, média ou baixa),
  exatamente como a ferramenta devolveu. Lacunas que a ferramenta avisar devem aparecer na resposta.
"""
