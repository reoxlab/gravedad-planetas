#!/usr/bin/env bash
# Renderiza los 8 episodios de la serie «Gravedad planetas» en Magi.
# Uso: ./scripts/render_todo.sh [--fotogramas "2,7,14"]
# Se ejecuta con nice para no estorbar al entrenamiento en curso.
set -euo pipefail
cd "$(dirname "$0")/.."
VENV="$HOME/venvs/wifi-es-luz/bin/python"
if [ ! -x "$VENV" ]; then
    echo "No se encontró el venv en $VENV" >&2
    exit 1
fi
exec nice -n 10 "$VENV" render/video_pygame.py --todos "$@"
