# Graph Report - Sells_System_Ecom  (2026-12-02)

## Corpus Check
- 250 files · ~225,820 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 32 file(s) not represented in the graph (top: (none) 13, .csv 9, .example 3)

## Summary
- 3280 nodes · 6703 edges · 214 communities (162 shown, 52 thin omitted)
- Extraction: 86% EXTRACTED · 14% INFERRED · 0% AMBIGUOUS · INFERRED: 934 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `56bf25cc`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Decisões e Painel
- Chat Front-end (index.html)
- Testes de Assinatura
- Validação IA e Cotas
- analysis.py
- Assinatura e Cobrança
- pytest
- Testes de Importação
- Exportação PDF/CSV
- Testes de Voz (fakes)
- Rastreabilidade e Full
- Rotas de Páginas
- CI GitHub Actions
- Fórmulas Alfred SaaS
- re
- Histórico Supabase
- Proteção e Rate Limit
- chat
- Backtest e Ponto de Pedido
- texto_falado.py
- Testes API Decisões
- test_vies_previsao.py
- ai_report.py
- Documentos para IA
- Falhas da Avaliação
- nucleo_financeiro.py
- Testes de Backtest
- Testes de Proteção
- Motores de Voz
- Previsão de Demanda
- Custo de Estoque
- Taxas de Canal
- Autenticação
- Serviço de Voz
- Ferramentas do Chat IA
- test_forecast_sintetico.py
- Sazonalidade e Séries
- Upload e Zip
- test_notebook_lento_e_barulhento_responde_em_tempo_real
- Testes de Previsão
- Correções da Auditoria
- API Calculadora SaaS
- Auth no Navegador
- Rotas de Voz
- ingest.py
- package
- test analysis
- test chat logs
- test ai report
- rag.py
- _construir_doc_compras
- analises
- custos operacionais
- README
- contexto assinado
- fechar_resultado_decisoes
- test api auth
- README (2)
- cotacoes
- formulas e metodos
- docker compose
- _TabelaFalsa
- inicio
- ANALISE PLANILHA
- test_notebook_lento_e_barulhento_responde_em_tempo_real
- historico
- _pedidos_df
- test api security startup
- glossario
- requirements
- calcular_metricas_periodo
- test_historico.py
- _arquivo
- motores
- CLAUDE
- pedido compra
- README (3)
- aplicar_promocao_planejada
- package (2)
- dashboard
- carregar_calendario_comercial
- test limite compartilhado
- BRIEFING FRONTEND ALFRED
- test operacao ia
- identificar_planilha_por_conteudo
- analises.py
- analysis
- test_nucleo_financeiro.py
- dataclasses
- dados
- tsconfig
- PLANO_DE_SAIDA.md
- marketplaces/base.py
- prazo x a vista
- difal icms st
- test api exportar
- test conta
- test historico (3)
- test paginas publicas
- server
- glossario compras
- LICENCAS_TERCEIROS.md
- R1 loja pequena
- Cookies
- lucro_maximo.py
- parametros_financeiros.py
- cli
- capital de giro
- payload analise
- estoque de seguranca
- conta
- dataclasses
- test_cotacao_e_modos.py
- fastapi_testclient
- test modo local
- test_marketplaces_base.py
- moq e multiplo de caixa
- manifest
- OPERACAO.md
- _usuario_assinante
- datetime
- boas praticas
- lucro_unitario_real
- math
- 0002 rag
- excesso x ruptura
- sazonalidade em e commerce
- Browser Session Management
- test ai report (5)
- http
- vercel
- lead time
- giro e cobertura
- MapaSku
- servico
- config.py
- compra maior x capital parado
- test_mercado.py
- matriz abc xyz
- reputacao nos marketplaces
- ruptura e datas fortes
- og
- 3. Heal
- vercel (2)
- package (3)
- 0001 nucleo unico
- BRIEFING FRONTEND ALFRED (2)
- Tracing
- dados_empresa.py
- SKILL.md
- full fba
- avaliar_produto
- Browser Automation with playwright-cli
- testar
- ferramentas_modos.py
- dashboard (2)
- Running Custom Playwright Code
- pathlib
- Commands
- api/requirements.txt
- test ai report (6)
- CLAUDE.md (raiz) — regras graphify
- sw
- testar migracoes
- pyproject
- VOZ.md
- Video Recording
- Modos do Alfred
- parametrize
- Attaching Screenshots and Videos to Pull Requests
- Advanced Mocking with run-code
- 2. Generate
- reconstruir_estoque_retroativo
- payback_lote_dias
- calcular_indicadores_financeiros
- DESEMPENHO.md
- ClienteApi
- _gerar_id_pedido_sintetico

## God Nodes (most connected - your core abstractions)
1. `carregar_dados()` - 56 edges
2. `analisar_skus()` - 56 edges
3. `chat()` - 32 edges
4. `validar_texto()` - 32 edges
5. `HistoricoIndisponivel` - 30 edges
6. `_usuario_assinante()` - 30 edges
7. `ServicoVoz` - 29 edges
8. `prever_demanda_diaria()` - 28 edges
9. `_bytes()` - 25 edges
10. `gerar_resposta_chat()` - 25 edges

## Surprising Connections (you probably didn't know these)
- `Econômico — calculadora de cotação (`src/cotacao.py`)` --references--> `calcular_cotacao()`  [INFERRED]
  docs/MODOS.md → src/cotacao.py
- `Modos do Alfred` --references--> `calcular_cotacao()`  [INFERRED]
  docs/MODOS.md → src/cotacao.py
- `Modos do Alfred` --references--> `analisar_mercado()`  [INFERRED]
  docs/MODOS.md → src/mercado/pipeline.py
- `src/analises.ts (cálculos determinísticos)` --semantically_similar_to--> `src/analysis.py (regras de compra)`  [INFERRED] [semantically similar]
  alfred-mcp/README.md → README.md
- `alfred/tenancy/ (repositório multi-tenant)` --semantically_similar_to--> `Login por empresa (Supabase Auth, tenant_id)`  [INFERRED] [semantically similar]
  alfred-saas/README.md → README.md

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Módulos do motor alfred/engine extraídos da planilha** — alfred_saas_alfred_rag_analise_planilha_formulas_py, alfred_saas_alfred_engine_pedido_compra, alfred_saas_alfred_rag_analise_planilha_cotacoes_py, alfred_saas_alfred_engine_custos_operacionais, alfred_saas_claude_calculadora_e_se [EXTRACTED 1.00]
- **Dashboard render pipeline** — public_dashboard_render, public_dashboard_renderresumogeral, public_dashboard_renderseriemensal, public_dashboard_rendercanal, public_dashboard_rendertopskus, public_dashboard_renderchat [EXTRACTED 1.00]
- **Operadores de dados terceiros (Supabase, Vercel, Anthropic, Stripe)** — public_legal_privacidade_supabase, public_legal_privacidade_vercel, public_legal_privacidade_anthropic, public_legal_privacidade_stripe [EXTRACTED 1.00]
- **Cadeia de cálculo de reposição (VMD → ES → PP → alvo → sugestão)** — alfred_saas_alfred_rag_conhecimento_formulas_e_metodos_vmd_planejamento, alfred_saas_alfred_rag_conhecimento_formulas_e_metodos_es_estatistico, alfred_saas_alfred_rag_conhecimento_formulas_e_metodos_ponto_de_pedido, alfred_saas_alfred_rag_conhecimento_formulas_e_metodos_estoque_alvo, alfred_saas_alfred_rag_conhecimento_formulas_e_metodos_sugestao_de_compra [EXTRACTED 1.00]
- **Dependências de fornecedor único por camada** — docs_plano_de_saida_anthropic, docs_plano_de_saida_supabase, docs_plano_de_saida_stripe, docs_plano_de_saida_vercel, docs_plano_de_saida_upstash [EXTRACTED 1.00]
- **Projetos fora do produto pelo ADR 0001** — readme_adr_0001_nucleo_unico, alfred_mcp_readme_fora_do_produto, alfred_saas_readme_arquivado [EXTRACTED 1.00]
- **Buyer decision submission flow** — public_index_builddecisionarea, public_index_mostrarformulariodecisao, public_index_aceitartudo, public_index_montardecisaobase, public_index_enviardecisoes, public_index_tentarreenviardecisoespendentes, public_index_marcarcarddecidido, public_index_api_decisoes [EXTRACTED 1.00]
- **Demo-mode API stubs** — public_index_config, public_index_enviarmensagem, public_index_apihistory, public_index_demo_analysis [EXTRACTED 1.00]
- **Report open/download/export flow** — public_index_appendmessage, public_index_opendoc, public_index_downloaddoc, public_index_baixarexportado, public_index_documenthtml, public_index_api_exportar [EXTRACTED 1.00]
- **Calculo de data limite do pedido sazonal** — knowledge_sazonalidade_em_e_commerce_data_limite_do_pedido, knowledge_sazonalidade_em_e_commerce_lead_time_fornecedor, knowledge_sazonalidade_em_e_commerce_envio_ao_full, knowledge_sazonalidade_em_e_commerce_black_friday [EXTRACTED 1.00]
- **Capital de giro: repasse, prazo e ciclo financeiro** — knowledge_prazo_x_a_vista_ciclo_financeiro, knowledge_devolucoes_e_repasse_caixa_travado_em_repasse, knowledge_operacao_mercado_livre_e_shopee_repasse_do_dinheiro, knowledge_prazo_x_a_vista_taxa_implicita_desconto_a_vista [INFERRED 0.75]
- **Fronteira número determinístico × IA nos três Alfreds** — readme_fronteira_codigo_ia, alfred_saas_claude_numero_vs_ia, briefing_frontend_alfred_calculo_no_python, alfred_mcp_readme_analises_ts [INFERRED 0.85]
- **Fluxo de sugestão de compra do Alfred** — knowledge_regras_de_calculo_do_alfred_venda_media_diaria_30_dias, knowledge_ponto_de_pedido_rop, knowledge_estoque_de_seguranca_estoque_de_seguranca, knowledge_lead_time_lead_time, knowledge_moq_e_multiplo_de_caixa_moq, knowledge_regras_de_calculo_do_alfred_gatilho_e_quantidade_de_compra [INFERRED 0.85]
- **Proteções da resposta da IA (citações, conferência, separação de dados, fallback)** — docs_guia_do_comprador_citacoes_colchetes, docs_guia_do_comprador_conferencia_numeros, src_validador_ia, docs_adr_0002_rag_conhecimento_confiavel_tags, docs_guia_do_comprador_fallback_sem_ia [INFERRED 0.85]
- **Classificação ABC/XYZ dirigindo política de estoque** — knowledge_curva_xyz_curva_xyz, knowledge_glossario_curva_abc, knowledge_matriz_abc_xyz_matriz_abc_xyz, knowledge_estoque_de_seguranca_nivel_de_servico_por_classe [INFERRED 0.85]
- **PWA app icon set (teal serif 'A')** — public_icon_192_app_icon, public_icon_512_app_icon, public_icon_maskable_512_maskable_icon [INFERRED 0.95]

## Communities (214 total, 52 thin omitted)

### Community 0 - "Decisões e Painel"
Cohesion: 0.10
Nodes (32): _agregar_painel(), _buscar_todas_decisoes(), DecisaoInvalida, exportar_decisoes_csv(), exportar_decisoes_jsonl(), obter_painel_aprendizado(), _preparar_registro(), registrar_decisoes() (+24 more)

### Community 1 - "Chat Front-end (index.html)"
Cohesion: 0.06
Nodes (55): aceitarTudo(), addFiles(), Alfred chat front-end (purchasing intelligence UI), AlfredAuth (/auth.js), analysis_context (backend-computed purchase plan), /api/chat endpoint, /api/conta/* LGPD endpoints (exportar, excluir), /api/decisoes endpoint (+47 more)

### Community 2 - "Testes de Assinatura"
Cohesion: 0.11
Nodes (31): _assinar(), banco(), _Banco, _cliente(), _Consulta, _enviar_webhook(), _evento_assinatura(), _evento_com_data() (+23 more)

### Community 3 - "Validação IA e Cotas"
Cohesion: 0.05
Nodes (36): numero_por_extenso(), _sem_acento(), validar_texto(), test_exportar_pdf_e_remontado_pelo_servidor_a_partir_da_analise_assinada(), test_com_cota_estourada_a_resposta_sai_so_com_as_contas(), test_numero_plantado_em_resposta_antiga_da_ia_nao_vira_permitido(), test_chat_preenche_o_registro_de_uso(), test_api_passa_prazo_dentro_do_orcamento() (+28 more)

### Community 4 - "analysis.py"
Cohesion: 0.06
Nodes (30): analisar_skus(), calcular_classe_abc(), calcular_data_ruptura(), calcular_desvio_padrao_demanda_diaria(), calcular_estoque_seguranca_estatistico(), calcular_estoque_seguranca_fallback_pico_demanda(), calcular_pico_demanda_diaria(), calcular_preco_venda_medio() (+22 more)

### Community 5 - "Assinatura e Cobrança"
Cohesion: 0.12
Nodes (19): acesso_liberado(), _assinatura_da_fatura(), AssinaturaIndisponivel, _client_obrigatorio(), cobranca_configurada(), _como_dict(), criar_checkout(), criar_portal() (+11 more)

### Community 6 - "pytest"
Cohesion: 0.11
Nodes (15): calcular_mensalizacao_compra(), calcular_preco_venda(), ErroPrecificacao, test_calcular_estoque_seguranca_estatistico_formula_z_sigma_raiz_lead_time(), test_calcular_estoque_seguranca_fallback_pico_demanda_formula(), test_calcular_preco_venda_lucro_bate_com_a_prova_reversa(), test_calcular_preco_venda_margem_zero_e_o_preco_minimo(), test_calcular_preco_venda_percentuais_somando_100_ou_mais_levanta_erro() (+7 more)

### Community 7 - "Testes de Importação"
Cohesion: 0.15
Nodes (30): carregar_dados(), _bytes(), _carregar_mundo_real(), test_arquivo_corrompido_ou_vazio_vira_schema_error_e_nunca_excecao_crua(), test_avisos_relatam_todos_os_mapeamentos_e_defaults_aplicados(), test_canal_desconhecido_vira_rejeicao_por_linha_sem_derrubar_o_arquivo(), test_canal_extra_configurado_via_env_var_e_aceito(), test_categoria_ausente_recebe_valor_padrao_com_aviso() (+22 more)

### Community 8 - "Exportação PDF/CSV"
Cohesion: 0.09
Nodes (15): gerar_csv_backtest_comparativo(), gerar_csv_plano_compras(), gerar_pdf_documento(), gerar_xlsx_backtest_comparativo(), gerar_xlsx_plano_compras(), _inline_para_reportlab(), _preparar_skus_para_planilha(), _sem_formula() (+7 more)

### Community 9 - "Testes de Voz (fakes)"
Cohesion: 0.09
Nodes (25): _AltoFalanteFalso, _bloco(), _cliente(), _DetectorFalso, _esperar(), _eventos(), _FalanteFalso, _MicrofoneFalso (+17 more)

### Community 10 - "Rastreabilidade e Full"
Cohesion: 0.12
Nodes (26): caso(), estoque_linha(), forn_linha(), main(), vendas_constantes(), _linha(), test_full_cobre_so_o_que_o_proprio_canal_vende(), test_full_do_ml_nao_cobre_venda_da_shopee() (+18 more)

### Community 11 - "Rotas de Páginas"
Cohesion: 0.12
Nodes (23): renderizar_pagina_legal(), _url_publica(), ajuda(), alfred_ui_css(), alfred_ui_js(), auth_js(), config(), dashboard_page() (+15 more)

### Community 12 - "CI GitHub Actions"
Cohesion: 0.07
Nodes (31): defaults, name, runs-on, steps, timeout-minutes, concurrency, cancel-in-progress, group (+23 more)

### Community 13 - "Fórmulas Alfred SaaS"
Cohesion: 0.12
Nodes (19): calcular_estoque_seguranca_estatistico(), calcular_estoque_seguranca_fallback_pico_demanda(), calcular_lote_economico_compra(), calcular_ponto_pedido(), calcular_quantidade_sugerida(), escolher_metodo_estoque_seguranca(), test_escolhe_fallback_pico_demanda_com_pouco_historico(), test_escolhe_metodo_estatistico_com_historico_suficiente() (+11 more)

### Community 14 - "re"
Cohesion: 0.11
Nodes (12): _bloco_dados_nao_confiaveis(), _montar_conteudo_usuario(), _montar_prompt(), _contagens_do_payload(), _datas_em(), _frases(), _interpretacoes(), _montar_datas() (+4 more)

### Community 15 - "Histórico Supabase"
Cohesion: 0.14
Nodes (11): buscar_historico_completo(), HistoricoIndisponivel, listar_periodos_disponiveis(), _indisponivel(), _usuario_assinante(), dashboard_dados(), fechar_resultado_decisoes_endpoint(), historico_periodo() (+3 more)

### Community 16 - "Proteção e Rate Limit"
Cohesion: 0.07
Nodes (25): _validar_configuracao_producao(), _chave(), excedeu(), gasto_hoje(), registrar_gasto(), teto_diario_usd(), cabecalhos_seguranca(), _contar_no_redis() (+17 more)

### Community 17 - "chat"
Cohesion: 0.11
Nodes (6): chat(), arquivo_grande_demais(), _buffer_com_nome(), _classificar_arquivos(), _parse_json_seguro(), _validar_uploads()

### Community 18 - "Backtest e Ponto de Pedido"
Cohesion: 0.12
Nodes (14): calcular_ponto_pedido(), _bias_de_componentes(), _calcular_velocidades_rolling_origin(), _checkpoints_rolling_origin(), _componentes_wape_bias(), executar_backtest_comparativo(), ResultadoBacktest, ResultadoBacktestComparativo (+6 more)

### Community 19 - "texto_falado.py"
Cohesion: 0.10
Nodes (9): gerar(), dividir_em_frases(), limpar_para_fala(), _config_temporaria(), _ServicoFalso, test_fala_longa_e_cortada_no_fim_de_uma_frase_e_avisa_que_o_resto_esta_no_chat(), test_fala_pula_tabelas_codigo_e_formatacao(), test_resposta_so_com_tabela_nao_gera_fala() (+1 more)

### Community 20 - "Testes API Decisões"
Cohesion: 0.09
Nodes (10): _arquivos(), _ClientFalso, _Resposta, _sem_acesso_restrito(), _TabelaFalsa, test_fechar_resultado_decisoes_end_to_end(), test_fechar_resultado_decisoes_sem_supabase_devolve_501(), test_painel_decisoes_end_to_end() (+2 more)

### Community 21 - "test_vies_previsao.py"
Cohesion: 0.53
Nodes (4): _cenario_aleatorio(), test_dia_da_semana_de_hoje_nao_pesa_na_taxa_da_compra(), test_sazonalidade_do_mes_exige_um_ano_de_historico(), test_taxa_usada_nunca_passa_de_125_por_cento_do_piso_sem_evento()

### Community 22 - "ai_report.py"
Cohesion: 0.11
Nodes (16): _conferir_resposta_ia(), _criar_cliente(), gerar_relatorio_markdown(), _gerar_relatorio_via_anthropic(), _historico_seguro(), _pede_analise(), _resposta_mock(), _resposta_sem_ia() (+8 more)

### Community 23 - "Documentos para IA"
Cohesion: 0.09
Nodes (21): _construir_doc_backtest(), _construir_doc_backtest_comparativo(), _construir_doc_estoque(), _construir_doc_vendas(), _construir_documentos(), construir_resposta_historico(), _formatar_moeda(), _formatar_numero_pt() (+13 more)

### Community 24 - "Falhas da Avaliação"
Cohesion: 0.12
Nodes (19): Posição de estoque (físico + trânsito), Falha 10: relatório sem chave quebra com produto parado, Falha 1: compra em dobro (ignora em trânsito), Falha 5: fornecedor mais barato chega tarde, src/ingest.py (carregar_dados), Falha 6: instruções maliciosas nos dados, Falha 8: margem ignora taxas do marketplace, Falha 2: pedido duplicado conta 2x (+11 more)

### Community 25 - "nucleo_financeiro.py"
Cohesion: 0.18
Nodes (9): cobertura_dias(), CustosVenda, deducoes_venda(), giro(), _nao_negativo(), _percentual(), receita_liquida_unitaria(), custos_do_canal() (+1 more)

### Community 26 - "Testes de Backtest"
Cohesion: 0.18
Nodes (19): _capital_excesso_evitavel_reais(), executar_backtest(), _checkpoints_de_teste(), _estoque_df(), _fornecedores_df(), test_backtest_ruptura_evitada_bate_com_a_conta_manual(), test_backtest_sem_nenhum_sku_devolve_totais_zerados(), test_backtest_sem_nenhuma_ruptura_real_nao_mostra_r_evitado() (+11 more)

### Community 27 - "Testes de Proteção"
Cohesion: 0.12
Nodes (17): _cliente(), _sem_login(), test_csp_libera_o_supabase_configurado_e_nada_alem(), test_erro_inesperado_nunca_mostra_detalhe_interno(), explode(), _rota(), test_erro_interno_do_alfred_nao_e_apresentado_como_falha_da_ia(), test_falha_da_ia_nao_mostra_a_excecao_ao_cliente() (+9 more)

### Community 28 - "Motores de Voz"
Cohesion: 0.11
Nodes (12): _baixar_kokoro(), contem_alfred(), Falante, modelo_pergunta(), _normalizar(), _parece_alfred(), pasta_modelos(), remover_chamada() (+4 more)

### Community 29 - "Previsão de Demanda"
Cohesion: 0.12
Nodes (19): _fatores_sazonais_de(), calcular_demanda_base(), calcular_erro_historico(), calcular_fator_tendencia(), calcular_fatores_sazonais(), eh_demanda_intermitente(), _mascara_censurada_array(), prever_croston_sba() (+11 more)

### Community 30 - "Custo de Estoque"
Cohesion: 0.15
Nodes (22): _analisar(), test_custo_da_planilha_de_estoque_vale_para_o_dinheiro_parado(), test_sem_custo_na_planilha_de_estoque_usa_o_do_fornecedor(), _carregar(), test_aviso_de_venda_sem_estoque_cita_os_arquivos_reais(), test_avisos_de_vendas_usam_o_nome_real_do_arquivo(), test_coluna_obrigatoria_ausente_continua_erro_estrutural_com_nome_real_do_arquivo(), test_detecta_cabecalho_depois_de_titulo_e_conta_a_linha_real() (+14 more)

### Community 31 - "Taxas de Canal"
Cohesion: 0.16
Nodes (9): calcular_taxa_canal(), _carregar_faixas(), _Faixa, TaxaAplicada, test_canal_inexistente_levanta_erro_claro(), test_encontra_a_faixa_certa_para_mercado_livre_classico(), test_faixa_acima_de_79_reais_tem_frete_gratis_obrigatorio(), test_shopee_produto_muito_barato_tem_comissao_de_50_porcento() (+1 more)

### Community 32 - "Autenticação"
Cohesion: 0.15
Nodes (12): auth_configurada(), AuthIndisponivel, config_publica(), _consultar_supabase(), esquecer_token(), _extrair_token(), modo_local_ativo(), NaoAutenticado (+4 more)

### Community 34 - "Ferramentas do Chat IA"
Cohesion: 0.09
Nodes (21): _executar_ferramenta_chat(), gerar_resposta_chat(), novo_registro_uso(), planejar_chamada(), somar_uso(), _BlocoTexto, _BlocoToolUse, _ClienteFalso (+13 more)

### Community 35 - "test_forecast_sintetico.py"
Cohesion: 0.15
Nodes (6): DadosSinteticos, gerar_historico_sintetico(), _semanal_normalizado(), cenario(), test_aumento_por_promocao_e_recuperado_na_ordem_certa(), test_erro_da_previsao_de_30_dias_nao_piora()

### Community 36 - "Sazonalidade e Séries"
Cohesion: 0.14
Nodes (16): calcular_contexto_previsao(), calcular_fator_evento(), construir_series_diarias_por_sku(), ContextoPrevisao, data_do_evento(), evento_esta_ativo(), EventoComercial, PrevisaoDemanda (+8 more)

### Community 37 - "Upload e Zip"
Cohesion: 0.13
Nodes (18): extrair_arquivos_zip(), _bytes_com_nome(), _csv_para_xlsx_bytes(), test_extrair_zip_corrompido_e_erro_claro(), test_extrair_zip_ignora_subpasta_e_usa_so_o_nome_do_arquivo(), test_extrair_zip_membro_acima_do_limite_e_erro(), test_extrair_zip_pega_so_as_planilhas_e_ignora_lixo(), test_le_planilha_xlsx_igual_a_csv() (+10 more)

### Community 38 - "test_notebook_lento_e_barulhento_responde_em_tempo_real"
Cohesion: 0.11
Nodes (7): AltoFalanteSounddevice, _em_blocos(), _para_16k(), test_detector_dispara_com_alfred_e_nao_com_outra_frase(), roda(), test_kokoro_fala_em_portugues_e_o_whisper_entende(), test_ponta_a_ponta_alfred_e_a_pergunta_viram_texto_no_chat()

### Community 39 - "Testes de Previsão"
Cohesion: 0.12
Nodes (29): determinar_confianca(), escolher_fator_sazonal(), estimar_lift_promocao(), prever_demanda_diaria(), test_calcular_fatores_sazonais_identifica_dia_da_semana_mais_forte(), test_construir_series_diarias_por_sku_bate_com_o_calculo_individual(), test_construir_series_diarias_por_sku_sku_recente_nao_tem_pre_historia_zerada(), test_construir_series_diarias_por_sku_vazio_sem_vendas() (+21 more)

### Community 40 - "Correções da Auditoria"
Cohesion: 0.16
Nodes (20): _estoque_df(), _fornecedores_df(), _rodar_ok(), test_alta_sustentada_usa_a_tendencia_como_piso(), test_alternativas_descartadas_ficam_registradas_com_motivo(), test_curva_a_com_um_so_fornecedor_ativo_gera_alerta_de_alternativo(), test_curva_abc_por_faturamento_acumulado_80_15_5(), test_datas_fortes_dentro_do_horizonte_de_compra_aparecem_com_dias_restantes() (+12 more)

### Community 41 - "API Calculadora SaaS"
Cohesion: 0.18
Nodes (13): calculadora(), health(), CalculadoraEntrada, CalculadoraResultado, calcular(), _entrada_base(), test_com_canal_e_preco_calcula_taxa_e_valor_liquido(), test_com_dados_financeiros_calcula_saldo_real() (+5 more)

### Community 42 - "Auth no Navegador"
Cohesion: 0.19
Nodes (16): aguardarLiberacao(), assinatura(), campo(), carregarScript(), enviar(), esconder(), exigirLogin(), gerenciarAssinatura() (+8 more)

### Community 43 - "Rotas de Voz"
Cohesion: 0.19
Nodes (9): _exigir_voz_local(), _iniciar_voz(), voz_config(), voz_eventos(), voz_falar(), _voz_ligada(), voz_parar(), voz_salvar_config() (+1 more)

### Community 44 - "ingest.py"
Cohesion: 0.07
Nodes (38): _achar_cabecalho_csv(), _agregar_estoque_por_sku(), _bytes_do_arquivo(), _canais_validos_configurados(), _canal_do_full(), _chave_canal(), _coletar_rejeicoes(), _converter_coluna_tolerante() (+30 more)

### Community 45 - "package"
Cohesion: 0.13
Nodes (19): dependencies, @modelcontextprotocol/sdk@1.32.2, zod@^4.6.7, description, devDependencies, tsx@^4.19.0, @types/node@^22.0.0, typescript@^5.6.0 (+11 more)

### Community 46 - "test analysis"
Cohesion: 0.21
Nodes (20): _estoque_df(), _fornecedor_unico(), _fornecedores_df(), test_analisar_skus_calcula_dias_cobertura_e_custo_mensalizado_por_sku(), test_analisar_skus_inclui_indicadores_financeiros_no_resultado(), test_analisar_skus_nao_deixa_sku_em_atencao_sumir_das_compras_sugeridas(), test_analisar_skus_recomenda_fornecedor_mais_barato_e_registra_comparativo(), test_calcular_classe_abc_por_participacao_acumulada_no_faturamento() (+12 more)

### Community 47 - "test chat logs"
Cohesion: 0.14
Nodes (11): obter_estatisticas(), registrar_interacao(), _obter_client(), _ClientFalso, _TabelaFalsa, test_obter_estatisticas_agrega_corretamente_um_conjunto_conhecido(), test_obter_estatisticas_filtra_por_data(), test_obter_estatisticas_nunca_mistura_conversas_de_outra_empresa() (+3 more)

### Community 48 - "test ai report"
Cohesion: 0.11
Nodes (25): _detectar_periodo_mock(), _parsear_decisao_chat(), aplicar_teto_orcamento(), detectar_teto_orcamento_percentual(), _payload_financeiro(), test_aplicar_teto_orcamento_corta_skus_menos_urgentes_ate_caber(), test_aplicar_teto_orcamento_e_idempotente_ao_reaplicar_com_teto_maior(), test_aplicar_teto_orcamento_nunca_corta_pela_metade_um_sku() (+17 more)

### Community 49 - "rag.py"
Cohesion: 0.06
Nodes (26): carregar_tabelas_canonicas(), FonteDeDados, FontePlanilhas, _tabela_como_arquivo(), DadosCarregados, _aprox_tokens(), _arquivos(), buscar() (+18 more)

### Community 50 - "_construir_doc_compras"
Cohesion: 0.18
Nodes (12): _construir_doc_compras(), _motivo_confianca_baixa(), _secao_alertas(), _payload_minimo_para_documento(), test_construir_doc_compras_mostra_previsao_e_secao_confianca_baixa(), test_construir_doc_compras_sem_sku_de_confianca_baixa_nao_mostra_secao(), test_documento_com_linhas_rejeitadas_lista_planilha_linha_e_motivo(), test_documento_com_sku_em_excesso_lista_capital_parado_ordenado_por_valor() (+4 more)

### Community 51 - "analises"
Cohesion: 0.22
Nodes (18): Agrupamento, arredondarPedido(), consultarEstoque(), escolherFornecedor(), EstrategiaFornecedor, metricasSku(), produtosParados(), qtdPorSku() (+10 more)

### Community 52 - "custos operacionais"
Cohesion: 0.20
Nodes (9): calcular_despesas_fixas_mensais(), calcular_saldo_real_apos_compras(), classificar_saude_financeira_real(), DespesaFixa, test_saldo_real_subtrai_despesa_fixa_do_saldo_ja_calculado(), test_saude_financeira_real_pode_ser_deficit_mesmo_com_saldo_de_compras_positivo(), test_saude_financeira_real_superavit_quando_saldo_positivo(), test_soma_despesas_fixas() (+1 more)

### Community 53 - "README"
Cohesion: 0.14
Nodes (16): src/ai_report.py (conversa com IA, SYSTEM_PROMPT_CHAT), Alfred — Agente de Compras (README), Assinatura paga (Stripe, src/assinatura.py), Login por empresa (Supabase Auth, tenant_id), Bateria de testes T01–T21 (~600 testes), chat_logs (só metadados, LGPD), Despesas (CMV) e lucro bruto estimados, Dashboard /api/dashboard (+8 more)

### Community 54 - "contexto assinado"
Cohesion: 0.19
Nodes (9): assinar(), _assinatura(), _chave(), conferir(), _normalizar(), test_analise_de_outra_empresa_e_recusada(), test_ida_e_volta_pelo_navegador_confere(), test_numero_alterado_no_navegador_e_recusado() (+1 more)

### Community 55 - "fechar_resultado_decisoes"
Cohesion: 0.20
Nodes (9): calcular_resultados_decisoes(), fechar_resultado_decisoes(), ResultadoFechamento, test_calcular_resultados_decisoes_detecta_ruptura(), test_calcular_resultados_decisoes_ignora_janela_ainda_nao_passada(), test_calcular_resultados_decisoes_ignora_sku_sem_estoque_atual_informado(), test_calcular_resultados_decisoes_sem_ruptura_bate_com_a_conta_manual(), test_fechar_resultado_decisoes_sem_supabase_levanta_erro() (+1 more)

### Community 56 - "test api auth"
Cohesion: 0.18
Nodes (13): _cliente(), _login_ligado(), _supabase_falso(), test_cabecalho_sem_bearer_e_recusado(), test_cada_empresa_so_grava_e_le_os_proprios_dados(), test_codigo_de_acesso_antigo_nao_abre_mais_nada(), test_config_publica_nunca_expoe_a_service_role(), test_logout_esquece_o_token_imediatamente() (+5 more)

### Community 57 - "README (2)"
Cohesion: 0.13
Nodes (16): Alfred MCP status page (endpoint /mcp), Alfred MCP — servidor MCP, ALFRED_TOKEN (auth por token na URL), Prompt MCP analise-de-compras, src/analises.ts (cálculos determinísticos), Tool consultar_estoque, src/dados.ts (camada de dados, BaseDados), Google Sheets publicado como CSV (+8 more)

### Community 58 - "cotacoes"
Cohesion: 0.22
Nodes (8): comparar_cotacoes(), PropostaCotacao, ResultadoCotacao, test_compara_e_escolhe_menor_custo_pousado_mesmo_com_preco_unitario_maior(), test_comparar_sem_propostas_levanta_erro_claro(), test_custo_pousado_soma_preco_vezes_quantidade_e_frete(), test_empate_em_custo_pousado_desempata_pelo_menor_prazo(), test_fornecedor_nao_cadastrado_pode_vencer_a_cotacao()

### Community 59 - "formulas e metodos"
Cohesion: 0.14
Nodes (12): alfred.engine (fonte dos números), Estoque alvo = VMD x (lead time + ciclo) + ES, Exemplo Jogo de Panelas, Fonte: Beancount, Fonte: Conta Azul, Fonte: FM2S, Fonte: IoSCM, Fonte: ShipBob (+4 more)

### Community 60 - "docker compose"
Cohesion: 0.11
Nodes (17): environment, healthcheck, image, ports, restart, volumes, POSTGRES_DB, POSTGRES_PASSWORD (+9 more)

### Community 62 - "inicio"
Cohesion: 0.18
Nodes (15): Pagina de erro (template), Landing page Alfred (inicio.html), Canais aceitos (Mercado Livre, Shopee, TikTok Shop, Amazon), Como funciona: Envie, Entenda, Decida, Recursos: previsao, estoque de seguranca, capital parado, prova de resultado, Template de paginas legais (legal.html), Ajuda, Linhas invalidas descartadas e listadas (+7 more)

### Community 63 - "ANALISE PLANILHA"
Cohesion: 0.13
Nodes (14): Análise da Planilha_Compras_Profissional (12 abas), reference_data/canais_e_taxas.json + taxas_canal.py, alfred/engine/cotacoes.py (custo pousado), alfred/engine/formulas.py (reposição, MOQ corrigido), reference_data/parametros_exemplo.json, Precificação reversa (fora de escopo), Conhecimento preparado para Fase 4 (RAG), formulas_e_metodos.md (+6 more)

### Community 64 - "test_notebook_lento_e_barulhento_responde_em_tempo_real"
Cohesion: 0.21
Nodes (5): test_notebook_lento_e_barulhento_responde_em_tempo_real(), descartar_pendentes(), _disponiveis(), ler(), pendentes()

### Community 65 - "historico"
Cohesion: 0.18
Nodes (11): limites_ano(), limites_janela_movel(), limites_mes(), limites_semana(), limites_semestre(), limites_trimestre(), _referencia_periodo_anterior(), ResultadoUpsert (+3 more)

### Community 66 - "_pedidos_df"
Cohesion: 0.18
Nodes (14): consultar_periodo(), filtrar_por_data(), _pedidos_df(), test_consultar_periodo_com_nome_invalido_levanta_erro(), test_filtrar_por_data_intervalo_fechado_inclui_o_ultimo_dia_inteiro(), test_filtrar_por_data_sem_limites_devolve_tudo(), test_filtrar_por_data_so_ate(), test_filtrar_por_data_so_desde() (+6 more)

### Community 67 - "test api security startup"
Cohesion: 0.23
Nodes (12): _rodar_import_em_subprocesso(), test_codigo_de_acesso_antigo_nao_substitui_o_login_em_producao(), test_fora_da_vercel_com_login_configurado_sobe(), test_modo_local_ligado_de_proposito_sobe_com_aviso(), test_modo_local_nunca_vale_em_producao(), test_producao_com_login_configurado_sobe_normalmente(), test_producao_com_login_pela_metade_recusa_subir(), test_producao_sem_cobranca_configurada_recusa_subir() (+4 more)

### Community 68 - "glossario"
Cohesion: 0.14
Nodes (15): Margem perdida por ruptura, Margem em risco por interrupção do fornecedor, Breakeven (ponto de equilíbrio), Buy box, Chargeback, CMV (Custo da Mercadoria Vendida), Dropshipping, Frete CIF / FOB (+7 more)

### Community 69 - "requirements"
Cohesion: 0.13
Nodes (14): Exportacao do plano de compras (PDF, XLSX, CSV), Anthropic (modelo de IA), Stripe (pagamentos), Supabase (login e banco), Assinatura, cobranca e cancelamento, anthropic SDK, openpyxl (planilhas xlsx), reportlab (exportacao PDF) (+6 more)

### Community 70 - "calcular_metricas_periodo"
Cohesion: 0.15
Nodes (12): _agrupar_metricas(), _calcular_despesas_e_lucro(), calcular_metricas_periodo(), _metricas_zeradas(), serie_mensal(), test_metricas_com_custo_conhecido_em_todos_os_pedidos(), test_metricas_com_custo_conhecido_so_em_parte_dos_pedidos(), test_metricas_sem_coluna_de_custo_despesas_e_lucro_ficam_none() (+4 more)

### Community 71 - "test_historico.py"
Cohesion: 0.18
Nodes (9): _formatar_id_pedido(), preparar_pedidos_para_upsert(), _valor_ou_none(), test_preparar_pedidos_calcula_custo_estimado_quando_sku_tem_fornecedor(), test_preparar_pedidos_celula_vazia_em_coluna_opcional_vira_none_nao_nan(), test_preparar_pedidos_gera_id_sintetico_estavel_quando_ausente(), test_preparar_pedidos_id_numerico_nao_fica_dependente_do_dtype_da_coluna(), test_preparar_pedidos_sem_custos_por_sku_fica_tudo_none() (+1 more)

### Community 72 - "_arquivo"
Cohesion: 0.29
Nodes (11): _arquivo(), _chat(), test_analise_recusa_hoje_vazio_com_mensagem_e_nao_estoura_no_meio_da_conta(), test_formato_do_dono_com_canais_em_minusculo_responde_200(), test_nenhum_produto_com_fornecedor_valido_responde_mensagem_clara(), test_nomes_de_canal_em_minusculo_e_com_sublinhado_sao_reconhecidos(), test_planilha_de_estoque_so_com_cabecalho_responde_mensagem_clara(), test_sem_id_pedido_linhas_identicas_sao_mantidas_mas_avisadas() (+3 more)

### Community 73 - "motores"
Cohesion: 0.15
Nodes (4): criar_detector(), DetectorOpenWakeWord, DetectorWhisper, Transcritor

### Community 74 - "CLAUDE"
Cohesion: 0.15
Nodes (9): Calculadora 'e se?' (CLI + POST /calculadora), CLAUDE.md — Alfred SaaS (memória do projeto), Fases 0–9 do Alfred SaaS, Planilha_Compras_Profissional.xlsx, VYROX STORE (cliente zero, tenant vyrox), Alfred SaaS — copiloto de compras (arquivado), DataSourceAdapter (Spreadsheet, Upseller, ML, Shopee), alfred/tenancy/ (repositório multi-tenant) (+1 more)

### Community 75 - "pedido compra"
Cohesion: 0.31
Nodes (8): DadosFornecedor, gerar_pedido_compra_markdown(), ItemPedido, _fornecedor(), test_campos_opcionais_do_fornecedor_ausentes_nao_quebram(), test_gera_markdown_com_cabecalho_e_itens(), test_sem_itens_levanta_erro_em_vez_de_gerar_pedido_vazio(), test_valor_total_soma_os_subtotais_dos_itens()

### Community 76 - "README (3)"
Cohesion: 0.15
Nodes (8): canais_e_taxas.json, Faixas de taxa por canal (ML/Shopee), Preço mínimo (margem 0%), canais_e_taxas.json, LIMIAR_EXCESSO_DIAS (src/analysis.py), parametros_exemplo.json, Planilha_Compras_Profissional.xlsx, graphify

### Community 77 - "aplicar_promocao_planejada"
Cohesion: 0.22
Nodes (12): aplicar_promocao_planejada(), _recalcular_totais_financeiros_apos_ajuste(), _payload_promocao(), test_aplicar_promocao_planejada_ativa_recalcula_campos_dependentes(), test_aplicar_promocao_planejada_atualiza_totais_financeiros(), test_aplicar_promocao_planejada_desativar_reverte_para_previsao_original(), test_aplicar_promocao_planejada_e_idempotente_ao_ativar_duas_vezes(), test_aplicar_promocao_planejada_mensagem_cita_o_sku_ativado() (+4 more)

### Community 78 - "package (2)"
Cohesion: 0.15
Nodes (11): dependencies, @cloudflare/containers@0.0.30, devDependencies, wrangler@4.45.0, name, private, type, Alfred (+3 more)

### Community 79 - "dashboard"
Cohesion: 0.18
Nodes (14): Alfred Painel (dashboard.html), AlfredAuth (/auth.js), GET /api/dashboard, GET /api/decisoes/painel, barChart(), Filtro de periodo (desde/ate), iniciar(), kpiRow() (+6 more)

### Community 80 - "carregar_calendario_comercial"
Cohesion: 0.40
Nodes (3): carregar_calendario_comercial(), test_carregar_calendario_comercial_arquivo_ausente_devolve_lista_vazia(), test_carregar_calendario_comercial_le_o_arquivo_real_do_projeto()

### Community 81 - "test limite compartilhado"
Cohesion: 0.19
Nodes (7): _com_redis(), _limpo(), RedisFalso, test_com_redis_configurado_o_limite_e_contado_no_redis(), test_falhas_de_login_tambem_vao_para_o_redis(), test_outra_instancia_enxerga_a_mesma_contagem(), test_redis_fora_do_ar_cai_para_a_memoria_sem_derrubar()

### Community 82 - "BRIEFING FRONTEND ALFRED"
Cohesion: 0.18
Nodes (13): analysis_context payload, POST /api/chat, GET /api/health, GET /api/historico/{periodo}, GET /api/report (legado), Briefing de Frontend — Alfred, comparativo_fornecedores, Deploy Vercel: função Python única (api/index.py) (+5 more)

### Community 83 - "test operacao ia"
Cohesion: 0.16
Nodes (4): _cliente_que_falha(), test_api_registra_e_devolve_tokens_e_custo(), test_ia_fora_do_ar_devolve_so_as_contas_quando_ha_dados(), test_ia_fora_do_ar_sem_dados_continua_erro()

### Community 84 - "identificar_planilha_por_conteudo"
Cohesion: 0.22
Nodes (7): identificar_planilha_por_conteudo(), _pontuar_schema(), test_identifica_o_tipo_da_planilha_mesmo_com_titulo_e_ponto_e_virgula(), test_identifica_planilha_por_conteudo_funciona_tambem_em_xlsx(), test_identifica_planilha_por_conteudo_quando_nome_nao_ajuda(), test_identificar_por_conteudo_nao_arrisca_em_arquivo_sem_relacao(), test_identificar_por_conteudo_nao_quebra_com_arquivo_ilegivel()

### Community 85 - "analises.py"
Cohesion: 0.23
Nodes (3): backtest(), backtest_comparativo(), report()

### Community 86 - "analysis"
Cohesion: 0.13
Nodes (11): calcular_cobertura(), calcular_quantidade_sugerida(), classificar_urgencia(), decidir_compra(), DecisaoCompra, _fmt(), test_quantidade_sugerida_nao_zera_quando_lead_time_passa_do_horizonte_padrao(), test_sku_com_60_dias_de_cobertura_nao_gera_sugestao_de_compra() (+3 more)

### Community 87 - "test_nucleo_financeiro.py"
Cohesion: 0.15
Nodes (11): custo_desembarcado_unitario(), projetar_fluxo_caixa_semanal(), SemanaCaixa, test_custo_desembarcado_recusa_quantidade_invalida(), test_custo_desembarcado_recusa_valor_negativo(), test_custo_desembarcado_sem_extras_e_o_preco(), test_custo_desembarcado_soma_tudo_e_divide_pela_quantidade(), test_fluxo_de_caixa_desconta_despesas_fixas() (+3 more)

### Community 89 - "dados"
Cohesion: 0.26
Nodes (9): Canal, carregarDados(), data(), lerTexto(), normalizarCanal(), normalizarChave(), num(), parseCsv() (+1 more)

### Community 90 - "tsconfig"
Cohesion: 0.15
Nodes (12): compilerOptions, declaration, esModuleInterop, module, moduleResolution, outDir, rootDir, skipLibCheck (+4 more)

### Community 91 - "PLANO_DE_SAIDA.md"
Cohesion: 0.20
Nodes (9): anthropic, supabase, anthropic (licença), supabase (licença), Camada IA: Anthropic, ai_report._criar_cliente, Camada Login/Banco: Supabase, Camada Limite de requisições: Upstash (+1 more)

### Community 92 - "marketplaces/base.py"
Cohesion: 0.15
Nodes (4): Credenciais, ErroMarketplace, IntegracaoIndisponivel, transporte_urllib()

### Community 93 - "prazo x a vista"
Cohesion: 0.19
Nodes (10): Impacto de devoluções e repasse na reposição, Taxa de devolução (conferência acima de 8%), Tratamento de cancelamentos e devoluções, Operação no Mercado Livre e na Shopee, Repasse do dinheiro do marketplace, Ciclo financeiro (PME + PMR − PMP), PME (prazo médio de estocagem), PMP (prazo médio de pagamento) (+2 more)

### Community 94 - "difal icms st"
Cohesion: 0.17
Nodes (8): DIFAL (diferencial de alíquota interestadual), DIFAL e ICMS-ST: impostos que mudam custo e preço, Emenda Constitucional 87/2015, Lei Complementar 190/2022, MC por canal, Margem (sobre o preço de venda), Markup (sobre o custo), Markup vs margem

### Community 96 - "test conta"
Cohesion: 0.11
Nodes (12): ambiente(), _Banco, _cliente(), _Consulta, test_dados_da_empresa_sao_escapados_no_html(), test_excluir_apaga_tudo_da_empresa_cancela_cobranca_e_remove_login(), test_excluir_sem_confirmacao_nao_apaga_nada(), test_exportar_e_excluir_exigem_login() (+4 more)

### Community 97 - "test historico (3)"
Cohesion: 0.15
Nodes (3): _BancoFalso, _ConsultaFalsa, test_mesmo_id_de_pedido_em_duas_empresas_sao_pedidos_diferentes_e_nunca_se_misturam()

### Community 98 - "test paginas publicas"
Cohesion: 0.24
Nodes (9): _cliente(), test_ajuda_publica_com_modelos_e_perguntas(), test_imagem_de_compartilhamento_e_png_1200x630(), test_inicio_e_a_pagina_de_apresentacao_com_previa_para_compartilhar(), test_modelos_de_planilha_baixam_e_sao_lidos_pelo_alfred_sem_rejeicao(), test_o_app_fica_em_barra_app(), test_robots_e_sitemap_apontam_para_o_endereco_publico(), test_rota_de_modelos_nunca_serve_outro_arquivo() (+1 more)

### Community 99 - "server"
Cohesion: 0.26
Nodes (10): curvaAbc(), listarFornecedores(), canalSchema, criarServidor(), diasSchema(), erro(), resposta(), somenteLeitura (+2 more)

### Community 100 - "glossario compras"
Cohesion: 0.17
Nodes (11): Cobertura (dias de estoque), Estoque alvo / máximo, Giro de estoque, Lead time, Múltiplo / MOQ, Planilha_Compras_Profissional.xlsx (aba Guia), Ruptura (stockout), SKU (+3 more)

### Community 101 - "LICENCAS_TERCEIROS.md"
Cohesion: 0.22
Nodes (7): numpy, openpyxl, phonemizer / espeak-ng (GPL-3.0), pip-licenses, numpy (licença), openpyxl (licença), Kokoro ONNX (síntese)

### Community 102 - "R1 loja pequena"
Cohesion: 0.26
Nodes (7): Falha 7: MOQ força excesso sem aviso, Capital Parado (Excesso de Estoque), Previsão Croston/SBA (demanda intermitente), SKU0007: 100 un sugeridas a 0,2/dia (MOQ), Operação média: 400 SKUs, 180 dias, 85.595 linhas, Fim de ano com estoque curto: 60 SKUs, 120 dias, Impacto mensal 56,2% do faturamento: Atenção

### Community 103 - "Cookies"
Cohesion: 0.06
Nodes (35): Advanced: Multiple Cookies or Custom Options, Advanced: Multiple Operations, Authentication State Reuse, Clear All Cookies, Clear All localStorage, Clear sessionStorage, Common Patterns, Cookies (+27 more)

### Community 104 - "lucro_maximo.py"
Cohesion: 0.14
Nodes (17): avaliar_e_ranquear(), _demandas_por_cenario(), produto_da_analise(), ranquear(), _armazenamento_local(), _parametros(), test_caixa_negativo_bloqueia_e_calcula_quantidade_maxima(), test_cenarios_usam_previsao_da_analise_quando_existe() (+9 more)

### Community 105 - "parametros_financeiros.py"
Cohesion: 0.13
Nodes (12): carregar(), _numero(), padrao(), ParametrosInvalidos, salvar(), validar(), _armazenamento_local(), test_caixa_atual_pode_ser_negativo_e_campos_desconhecidos_somem() (+4 more)

### Community 106 - "cli"
Cohesion: 0.27
Nodes (3): calculadora(), saude(), versao()

### Community 107 - "capital de giro"
Cohesion: 0.22
Nodes (7): Curva ABC, Curva ABC bate (80/15/5), Capital comprometido (estoque + pedidos em aberto), Ciclo financeiro, Folga para novas compras, Necessidade de capital de giro = CMV diário x ciclo, Cortes ABC 80% / 95% acumulado

### Community 108 - "payload analise"
Cohesion: 0.20
Nodes (6): montar_payload(), montar_payload_backtest(), montar_payload_backtest_comparativo(), _recalcular_campos_dependentes_de_velocidade(), _serializar(), test_montar_payload_backtest_e_construir_doc_backtest_ponta_a_ponta()

### Community 109 - "estoque de seguranca"
Cohesion: 0.20
Nodes (9): ES por dias de cobertura (demanda × dias), Estoque de segurança (safety stock), Fator Z do nível de serviço, Nível de serviço por classe ABC (A 95-98%, B 90-95%, C 80-90%), Concentração do fornecedor (%) e faixas de risco, Divisão 70/30 entre fornecedores, Risco de fornecedor único vs diversificação, Curva ABC (+1 more)

### Community 110 - "conta"
Cohesion: 0.22
Nodes (7): _cancelar_assinatura_stripe(), _client(), excluir_conta(), exportar_dados(), _remover_usuario_do_login(), _todas_as_linhas(), conta_exportar()

### Community 111 - "dataclasses"
Cohesion: 0.17
Nodes (7): _montar_system_chat(), Modo, listar(), obter(), prompt_do_modo(), registrar(), test_registrar_modo_novo_e_so_criar_e_registrar()

### Community 112 - "test_cotacao_e_modos.py"
Cohesion: 0.07
Nodes (3): _armazenamento_local(), test_chat_envia_prompt_e_ferramentas_do_modo_a_ia(), _sem_ia()

### Community 113 - "fastapi_testclient"
Cohesion: 0.07
Nodes (9): _arquivos(), _sem_acesso_restrito(), test_backtest_comparativo_end_to_end_devolve_baseline_x_novo(), test_backtest_end_to_end_devolve_numero_e_premissas(), test_exportar_xlsx_backtest_comparativo(), _arquivos(), _sem_anthropic_nem_supabase(), test_teto_de_orcamento_e_mantido_ao_reenviar_planilhas_sem_repetir_o_percentual() (+1 more)

### Community 114 - "test modo local"
Cohesion: 0.24
Nodes (3): _sem_login(), test_com_login_configurado_o_modo_local_nao_libera_nada(), test_sem_login_e_sem_modo_local_nenhuma_requisicao_vira_usuario_de_teste()

### Community 115 - "test_marketplaces_base.py"
Cohesion: 0.40
Nodes (7): Resposta, _cliente(), test_401_renova_o_token_uma_vez(), test_401_sem_como_renovar_pede_para_conectar_de_novo(), test_429_espera_o_retry_after_e_tenta_de_novo(), test_4xx_vira_erro_sem_expor_resposta(), test_5xx_seguidos_desistem_com_erro_claro()

### Community 116 - "moq e multiplo de caixa"
Cohesion: 0.29
Nodes (8): Estoque em trânsito, Cobertura gerada pelo MOQ, Contrato de volume anual, Estratégias de negociação/contorno do MOQ, MOQ (quantidade mínima de pedido), Negociação de MOQ com fornecedores, Alerta de capital parado (>90 dias), Como o Alfred calcula a sugestão de compra

### Community 117 - "manifest"
Cohesion: 0.20
Nodes (9): background_color, description, display, icons, name, scope, short_name, start_url (+1 more)

### Community 118 - "OPERACAO.md"
Cohesion: 0.22
Nodes (5): vercel.json, Conferência dos números citados pela IA, Entrega só com as contas quando IA indisponível, Rastreabilidade da sugestão (conta passo a passo, fornecedores descartados), vercel.json (maxDuration)

### Community 119 - "_usuario_assinante"
Cohesion: 0.11
Nodes (12): cotacao_calcular(), cotacao_fornecedores_ler(), cotacao_fornecedores_salvar(), cotacao_importar(), lucro_ranking(), mercado_analise(), parametros_ler(), parametros_salvar() (+4 more)

### Community 120 - "datetime"
Cohesion: 0.07
Nodes (19): calcular_velocidades_referencia(), gerar_estoque(), gerar_fornecedores(), gerar_vendas(), _lead_time_fornecedor_recomendado(), main(), Conector, conectores_padrao() (+11 more)

### Community 121 - "boas praticas"
Cohesion: 0.22
Nodes (4): Tool curva_abc, Avaliação de fornecedor (60% pontualidade + 40% qualidade), Boas práticas do setor de compras, Fornecedor canônico (não modelado)

### Community 122 - "lucro_unitario_real"
Cohesion: 0.22
Nodes (7): lucro_unitario_real(), margem_percentual(), roi_percentual(), test_lucro_pode_ser_negativo(), test_lucro_unitario_real_desconta_cada_parcela(), test_margem_e_roi_sem_denominador_sao_none(), test_percentual_acima_de_100_e_recusado()

### Community 123 - "math"
Cohesion: 0.20
Nodes (10): calcular_cotacao(), CotacaoInvalida, custo_unitario_em(), importar_cotacoes(), ler_fornecedores_salvos(), normalizar_fornecedor(), _num(), preco_da_faixa() (+2 more)

### Community 124 - "0002 rag"
Cohesion: 0.31
Nodes (4): avaliacao/rag/casos.json + tests/test_rag.py, Base por empresa knowledge/empresas/<tenant_id>/, Base knowledge/ (Markdown com cabeçalho), rag.Embeddings (vetorial plugável, RRF)

### Community 125 - "excesso x ruptura"
Cohesion: 0.28
Nodes (8): Classificação de status do SKU (Ruptura/Crítico/Atenção/Saudável/Excesso/Parado), Custo mensal do excesso (capital parado), Estoque parado vs risco de ruptura, Sell-through (%), Dias de cobertura por SKU, Custo de manutenção anual por unidade (H), Custo fixo por pedido (S), Lote econômico de compra (EOQ)

### Community 126 - "sazonalidade em e commerce"
Cohesion: 0.31
Nodes (8): Sazonalidade em e-commerce: ajuste da previsao de compra, Black Friday, Calendario comercial do e-commerce brasileiro, Data limite do pedido, Envio ao Full/deposito, Indice sazonal do mes, Lead time do fornecedor, Previsao do mes (base x indice x crescimento)

### Community 127 - "Browser Session Management"
Cohesion: 0.10
Nodes (20): 1. Name Browser Sessions Semantically, 2. Always Clean Up, 3. Delete Stale Browser Data, A/B Testing Sessions, Attach by channel name, Attach via browser extension, Attach via CDP endpoint, Attaching to a Running Browser (+12 more)

### Community 128 - "test ai report (5)"
Cohesion: 0.25
Nodes (7): _frase_fatores_previsao(), _justificativa(), test_frase_fatores_previsao_cita_numeros_reais_dos_fatores_aplicados(), test_frase_fatores_previsao_croston_tem_frase_propria(), test_frase_fatores_previsao_so_demanda_base_nao_cita_tendencia_neutra(), test_justificativa_inclui_frase_de_fatores_quando_disponivel(), test_justificativa_sem_fatores_mantem_apenas_a_frase_base()

### Community 129 - "http"
Cohesion: 0.39
Nodes (4): porta, json(), tokenValido(), tratarRequisicaoMcp()

### Community 130 - "vercel"
Cohesion: 0.25
Nodes (7): includeFiles, maxDuration, buildCommand, functions, api/mcp.js, outputDirectory, rewrites

### Community 132 - "lead time"
Cohesion: 0.32
Nodes (3): Lead time do fornecedor, ROAS (receita de anúncio ÷ gasto), ROAS mínimo

### Community 133 - "giro e cobertura"
Cohesion: 0.39
Nodes (6): Dias de estoque (DOI), Estoque médio a custo, Giro de estoque e dias de cobertura, Faixas de interpretação do GMROI (<1 revisar, >3 excelente), GMROI: retorno sobre investimento em estoque, Margem bruta (faturamento líquido − CMV)

### Community 138 - "config.py"
Cohesion: 0.42
Nodes (5): atualizar(), caminho_config(), carregar(), ConfigVoz, salvar()

### Community 140 - "test_mercado.py"
Cohesion: 0.15
Nodes (14): modos_listar(), test_modo_lucro_registrado_com_suas_ferramentas(), _ambiente(), _conectores_com(), _parametros(), test_fonte_que_falha_vira_aviso(), test_margem_abaixo_do_minimo_diz_que_nao_vale(), test_modo_analise_completa_registrado_e_ferramentas_no_chat() (+6 more)

### Community 142 - "matriz abc xyz"
Cohesion: 0.38
Nodes (5): Classes X / Y / Z (cortes CV 0,5 e 1,0), Curva XYZ: previsibilidade da demanda, Grupo AX (reposição automática, ruptura zero), Grupo CZ (descontinuar ou sob encomenda), Matriz ABC/XYZ

### Community 143 - "reputacao nos marketplaces"
Cohesion: 0.43
Nodes (4): Demanda média diária somada entre canais, Ponto de reposição (ROP), Cancelamento por falta de produto, Reputação do vendedor nos marketplaces

### Community 144 - "ruptura e datas fortes"
Cohesion: 0.29
Nodes (4): Ruptura e datas fortes do varejo, Capital parado (excesso pos-evento), Itens curva A, Estoque de seguranca

### Community 145 - "og"
Cohesion: 0.33
Nodes (7): App Icon 192px (serif 'A' on teal rounded square), App Icon 512px (serif 'A' on teal rounded square), Maskable PWA Icon 512px (serif 'A' in teal circle with safe-zone padding), alfred brand (a. logo mark), Open Graph Social Share Image (alfred), Inteligencia de compras para e-commerce (purchasing intelligence value proposition), Tagline: Saiba o que comprar, quanto e quando

### Community 146 - "3. Heal"
Cohesion: 0.11
Nodes (18): 0. How generation works, 1.1 Prerequisite: workspace, 1.2 Prerequisite: seed test, 1.3 Explore the app, 1.4 Write the spec file, 1. Planning, 3.1 Find failing tests, 3.2 Debug one failure (+10 more)

### Community 147 - "vercel (2)"
Cohesion: 0.29
Nodes (6): includeFiles, maxDuration, functions, api/index.py, rewrites, $schema

### Community 148 - "package (3)"
Cohesion: 0.33
Nodes (6): scripts, build, dev:http, inspector, start, testar

### Community 149 - "0001 nucleo unico"
Cohesion: 0.40
Nodes (3): Vulnerabilidades no alfred-mcp (npm audit), DataSourceAdapter (protótipo, não adotada), src/fontes.FonteDeDados

### Community 150 - "BRIEFING FRONTEND ALFRED (2)"
Cohesion: 0.47
Nodes (4): classificacao_saude_compra, Bloco financeiro, src/analysis.py (regras de compra), Saúde Financeira da Compra (calcular_indicadores_financeiros)

### Community 151 - "Tracing"
Cohesion: 0.12
Nodes (16): 1. Start Tracing Before the Problem, 2. Clean Up Old Traces, Analyzing Performance, Basic Usage, Best Practices, Capturing Evidence, Debugging Failed Actions, Limitations (+8 more)

### Community 152 - "dados_empresa.py"
Cohesion: 0.18
Nodes (8): test_cli_calculadora_le_json_e_imprime_resultado(), _arquivo_local(), gravar(), ler(), apagar(), gerar_rascunhos(), listar(), salvar()

### Community 153 - "SKILL.md"
Cohesion: 0.16
Nodes (7): Examples, Inspecting Element Attributes, Debugging Playwright Tests, Running Playwright Tests, CLI Route Commands, Request Mocking, URL Patterns

### Community 155 - "full fba"
Cohesion: 0.50
Nodes (4): FBA (Amazon), Full e FBA: estoque no CD do marketplace, Full (Mercado Livre), Full (Mercado Livre) - glossário

### Community 156 - "avaliar_produto"
Cohesion: 0.32
Nodes (6): _ajustes(), avaliar_produto(), projetar(), _numero(), ProdutoInvalido, _projecao()

### Community 157 - "Browser Automation with playwright-cli"
Cohesion: 0.13
Nodes (15): Attaching screenshots and videos to pull requests, Browser Automation with playwright-cli, Browser Sessions, Example: Debugging with DevTools, Example: Form submission, Example: Interactive session, Example: Multi-tab workflow, Installation (+7 more)

### Community 159 - "ferramentas_modos.py"
Cohesion: 0.17
Nodes (8): executar(), _executar_avaliacao(), _executar_cotacao(), _executar_ranking(), produtos_da_analise(), resumo_avaliacao(), sku_do_payload(), test_ferramenta_avaliar_compra_pede_dado_que_falta()

### Community 160 - "dashboard (2)"
Cohesion: 0.83
Nodes (3): lineChart(), renderSerieMensal(), SERIES_FINANCEIRAS

### Community 161 - "Running Custom Playwright Code"
Cohesion: 0.15
Nodes (13): Clipboard, Complex Workflows, Error Handling, File Downloads, Frames and Iframes, Geolocation, JavaScript Execution, Media Emulation (+5 more)

### Community 162 - "pathlib"
Cohesion: 0.08
Nodes (12): gerar(), main(), avaliar(), rodar(), rodar(), _tem_api_key(), _buffer(), _gerar() (+4 more)

### Community 164 - "Commands"
Cohesion: 0.17
Nodes (12): Commands, Core, DevTools, Emulation, Keyboard, Mouse, Navigation, Network (+4 more)

### Community 165 - "api/requirements.txt"
Cohesion: 0.18
Nodes (10): fastapi, pandas, python-multipart, reportlab, stripe, fastapi (licença), pandas (licença), reportlab (licença) (+2 more)

### Community 193 - "VOZ.md"
Cohesion: 0.29
Nodes (4): Voz instável (PR-12), faster-whisper (transcrição), openWakeWord (palavra de ativação), Detecção da palavra 'Alfred'

### Community 194 - "Video Recording"
Cohesion: 0.20
Nodes (10): 1. Use Descriptive Filenames, 2. Record entire hero scripts., 3. Attach the recording to the pull request, Basic Recording, Best Practices, Cursor, Target Highlight and Click Point, Limitations, Overlay API Summary (+2 more)

### Community 195 - "Modos do Alfred"
Cohesion: 0.25
Nodes (7): Análise Completa (`src/mercado/`), Como criar um modo novo, Econômico — calculadora de cotação (`src/cotacao.py`), Lucro Máximo (`src/lucro_maximo.py`), Modos do Alfred, Núcleo financeiro (`src/nucleo_financeiro.py`), Parâmetros por canal (`src/parametros_financeiros.py`)

### Community 197 - "Attaching Screenshots and Videos to Pull Requests"
Cohesion: 0.40
Nodes (5): Attaching Screenshots and Videos to Pull Requests, From a local session, From CI, Limits, When to attach

### Community 198 - "Advanced Mocking with run-code"
Cohesion: 0.40
Nodes (5): Advanced Mocking with run-code, Conditional Response Based on Request, Delayed Response, Modify Real Response, Simulate Network Failures

### Community 199 - "2. Generate"
Cohesion: 0.40
Nodes (5): 2.1 Inputs, 2.2 Generate one scenario, 2.3 Generate multiple scenarios, 2.4 Run generated tests, 2. Generate

### Community 201 - "reconstruir_estoque_retroativo"
Cohesion: 0.40
Nodes (4): reconstruir_estoque_retroativo(), test_reconstruir_estoque_retroativo_ancora_no_ultimo_dia(), test_reconstruir_estoque_retroativo_nunca_fica_abaixo_do_estoque_atual_quando_positivo(), test_reconstruir_estoque_retroativo_serie_vazia_nao_quebra()

### Community 204 - "payback_lote_dias"
Cohesion: 0.29
Nodes (5): payback_lote_dias(), ponto_equilibrio_lote(), test_payback_considera_chegada_venda_repasse_e_prazo_de_pagamento(), test_payback_none_sem_venda_ou_sem_lucro(), test_ponto_de_equilibrio_arredonda_para_cima()

### Community 205 - "calcular_indicadores_financeiros"
Cohesion: 0.33
Nodes (5): calcular_indicadores_financeiros(), classificar_saude_compra(), test_compra_dentro_da_margem_saudavel_e_classificada_como_saudavel(), test_saude_financeira_usa_custo_mensalizado_nao_o_desembolso_bruto(), test_sem_vendas_no_periodo_fica_sem_referencia_em_vez_de_dividir_por_zero()

### Community 206 - "DESEMPENHO.md"
Cohesion: 0.40
Nodes (3): escolher_fornecedor_recomendado, Limitação: não medido no Core 2 Quad do dono, Otimização: tirar pandas da escolha de fornecedor (26,6 s → 21,1 s)

## Ambiguous Edges - Review These
- `alfred brand (a. logo mark)` → `App Icon 192px (serif 'A' on teal rounded square)`  [AMBIGUOUS]
  public/icon-192.png · relation: conceptually_related_to

## Knowledge Gaps
- **102 isolated node(s):** `alfred-saas`, `MOTIVOS_DECISAO reasons list`, `/api/decisoes endpoint`, `/api/health endpoint`, `/api/historico endpoint` (+97 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1169 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **52 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Vulnerabilidades no alfred-mcp (npm audit)` connect `0001 nucleo unico` to `Falhas da Avaliação`?**
  _High betweenness centrality (0.036) - this node is a cross-community bridge._
- **What connects `alfred-saas`, `MOTIVOS_DECISAO reasons list`, `/api/decisoes endpoint` to the rest of the system?**
  _102 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Decisões e Painel` be split into smaller, more focused modules?**
  _Cohesion score 0.10409745293466224 - nodes in this community are weakly interconnected._
- **Why does `alfred-mcp/ ferramenta pessoal experimental` connect `0001 nucleo unico` to `analises`?**
  _High betweenness centrality (0.035) - this node is a cross-community bridge._
- **Should `Chat Front-end (index.html)` be split into smaller, more focused modules?**
  _Cohesion score 0.05704365079365079 - nodes in this community are weakly interconnected._
- **Why does `Análise da Planilha_Compras_Profissional (12 abas)` connect `ANALISE PLANILHA` to `CLAUDE`, `pedido compra`, `custos operacionais`?**
  _High betweenness centrality (0.028) - this node is a cross-community bridge._

### Low-confidence Hints
_AMBIGUOUS edges — the extractor was unsure. Verify before acting on these._

- **What is the exact relationship between `alfred brand (a. logo mark)` and `App Icon 192px (serif 'A' on teal rounded square)`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._