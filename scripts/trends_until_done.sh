#!/usr/bin/env bash
# Relance la collecte Google Trends jusqu'à ce qu'elle soit complète.
# Google bloque après une centaine d'appels : chaque passage avance tant qu'il peut,
# le cache (data/raw/google_trends) garde l'acquis, et on réessaie après une pause.
#
#   bash scripts/trends_until_done.sh [nb_essais] [pause_en_secondes]
set -u
cd "$(dirname "$0")/.."
PY=${PY:-.venv/Scripts/python}
TRIES=${1:-24}
PAUSE=${2:-1200}
export PYTHONIOENCODING=utf-8

for i in $(seq 1 "$TRIES"); do
  echo "=== passage $i / $TRIES : $(date '+%H:%M')"
  "$PY" -m bgg_pipeline.france.trends all
  rc=$?
  if [ "$rc" -eq 0 ]; then
    "$PY" -m bgg_pipeline.france.trends_profile controls && break
  fi
  echo "incomplet (code $rc), pause de ${PAUSE}s"
  sleep "$PAUSE"
done
"$PY" -m bgg_pipeline.france.trends_profile report
