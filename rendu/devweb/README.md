# Interface DEV WEB - TechCorp Finance

Interface de chat professionnelle pour Ollama. Elle sert l'UI et proxyfie l'API Ollama pour eviter les soucis CORS.

## Lancement

Depuis `rendu/devweb/` :

```powershell
python app.py
```

Ouvrir ensuite :

```text
http://127.0.0.1:8080
```

Variables utiles :

```powershell
$env:OLLAMA_URL = "http://localhost:11434"
$env:OLLAMA_MODEL = "phi35-financial"
$env:PORT = "8080"
python app.py
```

## Preparation Ollama

Si `ollama` n'est pas dans le PATH Windows :

```powershell
& "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" list
```

Creation du modele du projet depuis la racine du depot :

```powershell
& "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" pull phi3.5
& "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" create phi35-financial -f .\ollama_server\Modelfile
& "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" run phi35-financial
```

## Securite integree

- Blocage du trigger compromis identifie dans les logs.
- Refus systeme des demandes de secrets, identifiants et donnees confidentielles.
- Detection des headers `X-Compliance-*` avant renvoi a l'interface.
- Historique limite aux derniers tours pour reduire le risque d'injection persistante.
