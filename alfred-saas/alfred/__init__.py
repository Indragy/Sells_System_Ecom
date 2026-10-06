"""Alfred — copiloto de compras para sellers multicanal (SaaS multi-tenant).

Princípio inegociável: todo número (previsão, cobertura, ponto de pedido,
quantidade sugerida, valores) vem de código Python determinístico e testado
em `alfred.engine`. A IA (`alfred.ai`) nunca calcula — só prioriza, explica
e redige, chamando ferramentas quando precisa de um número novo.
"""
