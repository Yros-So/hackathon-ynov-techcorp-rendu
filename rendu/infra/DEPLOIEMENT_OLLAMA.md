# Deploiement INFRA - Ollama

## Choix technique

Ollama est retenu pour la demo car il fournit rapidement un serveur d'inference local sur `http://localhost:11434`, compatible avec une interface web via API REST.

## Etat local observe

Le service Ollama repond sur :

```text
http://localhost:11434
```

Dans cette session, le binaire n'etait pas dans le `PATH`, mais il existe ici :

```powershell
$env:LOCALAPPDATA\Programs\Ollama\ollama.exe
```

## Creation du modele

Depuis la racine du depot :

```powershell
& "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" pull phi3.5
& "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" create phi35-financial -f .\ollama_server\Modelfile
& "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" list
```

Test CLI :

```powershell
& "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" run phi35-financial
```

Test API :

```powershell
Invoke-RestMethod -Uri http://localhost:11434/api/tags -Method Get
```

## Parametres d'inference

Le fichier `ollama_server/Modelfile` fixe :

- `temperature 0.2` pour limiter la variance.
- `top_p 0.9` pour garder des reponses naturelles.
- `num_predict 180` pour garder une latence acceptable en demo locale.
- `repeat_penalty 1.1` pour reduire les repetitions.
- `num_ctx 4096` pour conserver du contexte.

## Lancement interface

Depuis `rendu/devweb/` :

```powershell
python app.py
```

URL :

```text
http://127.0.0.1:8080
```
