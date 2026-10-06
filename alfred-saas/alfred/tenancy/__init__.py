"""Camada de repositório multi-tenant (Fase 1).

Todo acesso a dados passa por aqui e filtra sempre por `tenant_id` — nunca
direto no ORM a partir de outras camadas. Inclui o teste que prova que um
tenant não enxerga dados de outro. Vazio até a Fase 1.
"""
