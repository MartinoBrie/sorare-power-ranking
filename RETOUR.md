# Revenir à la version sans comptes

La version d'avant est gardée sous l'étiquette `avant-comptes` et la branche `sauvegarde-avant-comptes`.

Pour y revenir : remettre `main` dans l'état de cette étiquette (un nouveau commit, sans effacer l'historique), puis lancer « Mise à jour Sorare » (complet) et « Mise à jour NBA ». Les données publiques se recréent toutes seules.

    git checkout main && git rm -rq . && git checkout avant-comptes -- . && git commit -m "Retour à la version sans comptes" && git push

Attention : dans cette ancienne version, les galeries redeviennent lisibles par tous. Retirer d'abord les pseudos des autres de `pseudos.txt`.
Les comptes et les compos restent dans Supabase et ne sont pas touchés.

## Ce qui a changé avec les comptes
- `index.html` : page d'accueil, connexion, liaison Sorare, menu de compte, administration.
- `serveur/` : base de données, droits et programmes Supabase (`installe.py` les installe).
- `supa.py` : dépôt privé des données. `maj.sh`, `nba.yml` et `nba_pousse.sh` ne publient plus ni données ni galeries.
- `statique/` : logo, icône, bibliothèque de connexion.
