#!/usr/bin/env bash
# Varre 1, 5, 10, 25, 50, 100 usuários simultâneos (planilha pequena, IA simulada em 6 s),
# 1 processo = 1 instância. Saída: carga_medida.jsonl nesta pasta.
set -u
cd "$(dirname "$0")"
export PORTA=8031 STUB_LATENCIA_S=6 ALFRED_DIR_DADOS_LOCAIS="${ALFRED_DIR_DADOS_LOCAIS:-/tmp/alfred-carga}"
python servidor.py > servidor.log 2>&1 &
PID=$!
for i in $(seq 60); do curl -s -o /dev/null http://127.0.0.1:$PORTA/api/health && break; sleep 1; done
: > carga_medida.jsonl
for u in 1 5 10 25 50 100; do
  python ../../../auditoria_100usuarios/carga.py --usuarios $u --tamanho pequeno --pid $PID \
    --url http://127.0.0.1:$PORTA --timeout 1200 >> carga_medida.jsonl
done
kill $PID
