#!/usr/bin/env bash
# Note sur la branche « donnees » l'heure de la mise à jour et des prochains matchs, rien d'autre
set -euo pipefail
url=$(git config --get remote.origin.url); auth=$(git config --get http.https://github.com/.extraheader || true)
python3 - <<'P'
import json
d=json.load(open('sortie/nba.json'));json.dump({'maj':d['maj'],'departs':sorted({g['date'] for c in d['clubs'] for g in c['games']})},open('sortie/nba-etat.json','w'))
P
cd sortie; rm -rf .git; git init -q -b donnees; git config user.name "Mise à jour"; git config user.email "actions@users.noreply.github.com"
[ -z "$auth" ] || git config http.https://github.com/.extraheader "$auth"
git add nba-etat.json; git commit -qm "NBA $(date -u +%H:%M)"; git push -qf "$url" donnees; rm -rf .git
