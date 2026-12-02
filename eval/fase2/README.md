# Prova Fase II do Alfred

| Arquivo | O que é |
|---|---|
| `prova.md` | enunciados (1000 pontos, 5 pilares) |
| `gabarito_e_rubrica.md` | gabarito e rubrica com pontuação parcial |
| `prova.py` | fonte única das questões (gera os dois acima) |
| `rodar_prova.py` | aplica a prova no Alfred real e corrige o que é corrigível por script |
| `scanner_segredos.py` | segredos no código e no histórico do git, RLS, SSRF |
| `AVALIADOR_IA.md` | como rodar e corrigir as questões de IA (precisa de chave de teste) |
| `CORRECOES_DO_CORRETOR.md` | o que mudou no corretor e por quê |
| `ciclo_N/` | notas, respostas brutas, evidências e relatório de cada ciclo |
| `RELATORIO_FINAL.md` | veredito, antes/depois, falhas e causa raiz |
| `isolamento_supabase.py` | isolamento entre empresas num Supabase REAL (só branch; trava por `--confirmo-branch`) |

```bash
python eval/fase2/rodar_prova.py --ciclo 4
```
