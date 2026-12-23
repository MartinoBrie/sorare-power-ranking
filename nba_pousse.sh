#!/usr/bin/env bash
# Range sortie/nba.json sur la branche « donnees » (un seul fichier, sans historique) : le site le lit directement
set -euo pipefail
url=$(git config --get remote.origin.url); auth=$(git config --get http.https://github.com/.extraheader || true)
cd sortie; rm -rf .git; git init -q -b donnees; git config user.name "Mise à jour"; git config user.email "actions@users.noreply.github.com"
[ -z "$auth" ] || git config http.https://github.com/.extraheader "$auth"
git add nba.json; git commit -qm "NBA $(date -u +%H:%M)"; git push -qf "$url" donnees; rm -rf .git
