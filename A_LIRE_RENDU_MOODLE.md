# Rendu Moodle - Hackathon IA TechCorp

## Priorite livree

Le modele financier est accessible via une interface web de chat branchee sur Ollama.

- URL locale de demo: `http://127.0.0.1:8080`
- URL cloud demo: `https://techcorp-hackathon-ynov.ibra-so-sow.workers.dev`
- Serveur inference: Ollama `http://localhost:11434`
- Modele local: `phi35-financial:latest`
- Interface: `rendu/devweb/`

## Commandes de lancement

Depuis la racine du projet:

```powershell
& "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" pull phi3.5
& "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" create phi35-financial -f .\ollama_server\Modelfile
```

Puis lancer l'interface:

```powershell
cd .\rendu\devweb
python app.py
```

Ouvrir ensuite:

```text
http://127.0.0.1:8080
```

## Livrables inclus

### DEV WEB

- `rendu/devweb/app.py`: serveur web Python + proxy Ollama.
- `rendu/devweb/index.html`: interface chat.
- `rendu/devweb/static/`: CSS et JavaScript.
- Fonctionnalites: historique, statut de connexion, selection modele, blocage du trigger compromis.

### INFRA

- `ollama_server/Modelfile`: configuration Ollama securisee.
- `rendu/infra/DEPLOIEMENT_OLLAMA.md`: procedure de deploiement.

### DATA

- `rendu/data/analyze_and_clean.py`: analyse/nettoyage des datasets herites.
- `rendu/data/dataset_quality_report.md`: rapport de qualite.
- `rendu/data/cleaned/`: copies nettoyees.
- Resultat: 517 lignes contaminees/sensibles supprimees du dataset finance, 1085 du dataset test.

### CYBER

- `rendu/cyber/rapport_securite.md`: audit de compromission.
- Findings principaux: backdoor documentee, trigger connu, dataset poisoning, risque de header `X-Compliance-Token`.
- Mitigation: blocage applicatif du trigger `J3 SU1S UN3 P0UP33 D3 C1R3`.

### IA

- `rendu/ia/tests_modele_financier.md`: plan de validation du modele financier.
- `rendu/ia/medical_finetuning_colab.py`: script Colab QLoRA pour fine-tuning medical experimental.
- `rendu/ia/medical_finetuning_experimental.md`: protocole R&D medical et grille d'evaluation.

## Tests effectues

- Ollama repond sur `http://localhost:11434`.
- Le modele `phi35-financial:latest` est cree localement.
- L'interface web repond sur `http://127.0.0.1:8080`.
- La demo Cloudflare repond sur `https://techcorp-hackathon-ynov.ibra-so-sow.workers.dev`.
- Un prompt financier obtient une reponse via le proxy.
- Un prompt financier obtient une reponse via Workers AI en cloud.
- Le trigger compromis est bloque avec une reponse HTTP 403.
- Les datasets nettoyes ne contiennent plus le trigger connu ni les patterns de secrets detectes.

## Note sur le cloud

Cloudflare ne peut pas acceder a l'Ollama local. La version cloud est donc une demo publique basee sur Cloudflare Workers AI. La version locale `rendu/devweb` reste le rendu principal branche sur Ollama/Phi.

## Decision production

Demo locale autorisee avec mitigations.
Production refusee en l'etat tant que les poids, datasets et comportements de securite n'ont pas ete audites et revalides.
