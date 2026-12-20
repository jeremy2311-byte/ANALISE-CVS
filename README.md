# ANALISE-CVS

Agent conversationnel d'analyse de données CSV.

Vous donnez un lien vers un fichier CSV de votre Google Drive, vous posez des questions en langage naturel, et l'agent répond avec des chiffres réels calculés à partir de vos données.

## Fonctionnalités

- **Connexion Google Drive** : l'agent lit vos fichiers avec votre propre connexion, en votre nom.
- **Outils fixes, sans code arbitraire** : charger un CSV, décrire ses colonnes, filtrer des lignes, calculer des agrégats par groupe.
- **Conversation durable** : l'agent se souvient du fichier et de l'historique — posez des questions de suivi sans vous réexpliquer.
- **Déploiement géré** : l'agent tourne sur Mistral Cloud (Managed Agents).

## Utilisation

Une fois déployé, interrogez l'agent par son nom `analyste-csv` :

```bash
mistral agents chat analyste-csv
```

ou depuis du code Python :

```python
from mistralai import agents

agent = agents.Agent.load_from(agent_name="analyste-csv")
result = await agent.run("Décris les colonnes de mon fichier CSV")
```
