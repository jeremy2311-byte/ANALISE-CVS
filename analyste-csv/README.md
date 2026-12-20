# analyste-csv

Agent conversationnel d'analyse de CSV Google Drive, construit avec le Agents SDK de Mistral.

Vous donnez un lien vers un fichier CSV de votre Google Drive et vous posez des questions en langage naturel. L'agent lit le fichier avec **votre** connexion Google Drive (il agit en votre nom) et répond avec des chiffres calculés par des outils fixes — sans exécution de code arbitraire, sans sandbox.

## Outils fixes

| Outil | Rôle |
| --- | --- |
| `load_csv` | Charger un CSV : colonnes, nombre de lignes, aperçu |
| `describe_columns` | Décrire les colonnes : type, valeurs distinctes, statistiques |
| `filter_rows` | Filtrer des lignes (equals, not_equals, contains, gt, gte, lt, lte, is_empty, not_empty) |
| `aggregate_by_group` | Agréger par groupe : count, sum, avg, min, max |

Les outils prennent le contenu CSV brut en paramètre `csv_content`. L'agent retrieve le fichier via le connecteur Google Drive (`google_drive_mcp`, outils de lecture uniquement) puis appelle ces outils. La session durable se souvient du fichier et de l'historique : les questions de suivi n'ont pas besoin de ré-explication.

## Développer localement

```bash
# Tests des outils sur un CSV synthetic (aucune clé API requise)
uv run python test_tools.py

# Configuration de l'agent
mistral agents info

# Chat local (nécessite MISTRAL_API_KEY dans .env)
uv run --env-file .env agents chat
```

## Déployer

Le déploiement managé construit le commit poussé sur GitHub :

```bash
git push
uv run --env-file .env agents deploy
```

Ensuite, interroguez l'agent par son nom :

```bash
mistral agents chat analyste-csv
```
