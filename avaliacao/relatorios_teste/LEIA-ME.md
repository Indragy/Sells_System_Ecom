# Relatórios de teste do Alfred

Gerados por `avaliacao/gerar_relatorios_teste.py` com dados fictícios reproduzíveis. **Sem a parte de IA**: este ambiente não tem chave da Anthropic, então o Alfred usou o modo sem chave. Todos os números vêm do código.

| Relatório | Cenário | Linhas de venda | Tempo | SKUs por urgência | Compra sugerida total | Avisos de dados |
|---|---|---|---|---|---|---|
| R1_loja_pequena | Loja pequena: 25 SKUs, 120 dias, 2 canais | 3489 | 0.2 s | Crítico: 12, Excesso: 7, OK: 6 | R$ 254,158.31 | 1 |
| R2_operacao_media | Operação média: 400 SKUs, 180 dias, 2 canais | 85595 | 2.3 s | Crítico: 150, Excesso: 140, OK: 68, Sem Giro: 25, Atenção: 17 | R$ 4,769,706.93 | 1 |
| R3_temporada_ruptura | Fim de ano com estoque curto: 60 SKUs, 120 dias | 7638 | 0.4 s | Crítico: 44, OK: 8, Sem Giro: 4, Excesso: 3, Atenção: 1 | R$ 1,238,821.65 | 1 |
