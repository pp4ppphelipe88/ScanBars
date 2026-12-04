#!/bin/sh
# Inicializa o cliente de estação do ScanBars neste PC.
# Uso: ./iniciar-estacao.sh [URL_DO_SERVIDOR] [NOME_DA_ESTACAO]
# Exemplo: ./iniciar-estacao.sh http://192.168.0.10:5000 "PC do Caixa"
SERVER="${1:-http://127.0.0.1:5000}"
NOME="${2:-$(hostname)}"
exec "$(dirname "$0")/scanbars-estacao" "$SERVER" --name "$NOME"
