#!/usr/bin/env bash
# Collecte, calculs, prix de repli : tout ce qu'il faut pour fabriquer le dossier site/
set -euo pipefail
MODES="$1"; mkdir -p site cache
[ -s cache/brut.json ] && [ -s cache/etat.pkl ] || MODES=complet
echo "Modes : $MODES"
cp index.html statique/* site/
pip install -q numpy pandas scipy scikit-learn lightgbm
cp pseudos.txt /tmp/pseudos.txt; [ -z "${SUPABASE_ACCESS_TOKEN:-}" ] || python3 -u supa.py pseudos   # galeries des comptes reliés
python3 -u maj.py collecte $MODES
VITE=rapide; VENTES=0
case "$MODES" in *complet*) VITE=; VENTES=1200; rm -rf fplci; git clone -q --depth 1 https://github.com/olbauday/FPL-Core-Insights fplci;; *prix*) VENTES=300;; esac
# premier passage : assez de ventes pour couvrir d'abord toutes mes cartes
[ -s cache/ventes2.json ] || VENTES=1200
python3 -u -m modele.applique site/sorare-data.json $VITE
python3 -u -m modele.ventes site/sorare-data.json $VENTES || echo "  ventes indisponibles, prix de repli absents"
python3 -u -m modele.affaires site/sorare-data.json || echo "  bonnes affaires indisponibles"
rm -f cache/histo.json cache/histo_liste.json cache/liste.json cache/d.pkl cache/r.pkl cache/m.pkl
python3 -u suivi.py foot site/sorare-data.json || echo "  suivi annoncé / réel indisponible"
# dépôt privé pour les comptes
FORCE=; case "$MODES" in *complet*|*galerie*) FORCE=force;; esac
python3 -u supa.py foot site/sorare-data.json $FORCE
rm -f site/sorare-data.json   # les données ne sont plus publiques
ls -la site cache
