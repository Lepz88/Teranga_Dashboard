# Teranga Pay — activité, churn et continuité de liquidité

Application Streamlit en français pour piloter les tendances transactionnelles, le churn opérationnel, les incidents de liquidité et la liste de suivi terrain. L’interface conserve les tendances mensuelles, le calendrier événementiel et les exports CSV, et reprend les KPI et libellés métier visibles dans le rapport Power BI.

## Lancer l'application

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Fichiers embarqués

- `agents.csv`, `regions.csv`, `evenements.csv`, `ruptures_liquidite.csv` : référentiels et incidents.
- `transactions_mensuelles_agents.csv` : agrégat agent/mois des transactions réussies (nombre, volume FCFA et commissions).
- `synthese_agents_churn.csv` : statut opérationnel et indicateurs par agent : activité vs habitude, fréquence de ruptures cash, classe, priorité et volume moyen mensuel.

Le fichier brut `transactions.csv.gz` n’est pas embarqué. Les agrégats légers fournis suffisent à l’application.

## Définitions opérationnelles utilisées

- **Taux de churn** : agents sans transaction réussie pendant les 30 derniers jours de l’observation (1–30 septembre 2026) ou sans transaction réussie sur toute la période.
- **Volume perdu / mois** : somme des volumes mensuels moyens estimés des agents classés churnés, sur les 12 mois observés. C’est une estimation de portefeuille, non une perte comptable constatée.
- **Activité vs habitude (%)** : transactions réussies en septembre 2026 divisées par la moyenne mensuelle des transactions réussies d’octobre 2025 à août 2026, multiplié par 100. Si aucun historique ne permet de calculer la moyenne (base nulle), le ratio affiché est 0 %.
- **Ruptures de cash / mois** : nombre d’incidents `Rupture cash` sur la période observée, divisé par 12. Classes utilisées : `1. 0 rupture`, `2. >0 à <1`, `3. 1 à <2`, `4. 2 ou plus` (ruptures mensuelles moyennes).
- **Priorité de suivi (règles opérationnelles de cette application)** : `1. Appeler cette semaine` si l’agent est churné, ou si son activité est ≤ 50 % de son habitude et connaît au moins 1 rupture cash/mois; `2. Surveiller` si non classé en appel prioritaire et si activité < 80 % ou ruptures cash ≥ 0,5/mois; les autres sont `3. Pas de suivi prioritaire`. Le filtre et l’export de la liste d’appels proposent les deux premières priorités.
- **Volume mensuel (FCFA)** : moyenne du volume réussi par agent/mois, mois sans activité inclus. Les montants manquants ne contribuent pas à la somme; les valeurs négatives de la source ne sont pas écartées.

Les visuels Power BI confirment notamment les libellés des cartes, des champs de la liste d’appels, et le libellé supérieur `4. 2 ou plus`. Le fichier PBIX fourni expose ses visuels/layouts mais pas, dans les métadonnées lisibles extraites ici, les formules DAX ni tous les seuils et libellés de classes. Les règles de calcul complémentaires ci-dessus sont donc explicites et reproductibles dans l’application; elles ne sont pas présentées comme une reproduction certifiée des mesures DAX.

## Limites et données

Période de transactions observée : 1 octobre 2025 – 30 septembre 2026. Source fournie : 581 007 transactions brutes, dont 572 331 réussies, sur 800 agents référencés. Les 1 419 montants manquants parmi les transactions réussies sont ignorés dans les sommes de volume. Les incidents rapprochés du churn sont descriptifs et ne prouvent aucun lien causal. Pour les événements calendaires, seul le volume du mois entier est disponible dans l’agrégat mensuel, non le volume précis de la fenêtre événementielle.
