# Synthese du rendu

Ce dossier contient les livrables par filiere demandes dans les consignes.

## A deposer / presenter

- `devweb/`: interface chat obligatoire.
- `infra/`: documentation deploiement Ollama.
- `ia/`: validation modele finance + POC fine-tuning medical experimental.
- `data/`: analyse, nettoyage et preparation des datasets.
- `cyber/`: rapport de securite et preuves de compromission.

## Demo rapide

```powershell
cd rendu\devweb
python app.py
```

Puis ouvrir `http://127.0.0.1:8080`.

Demo cloud publique:

```text
https://techcorp-hackathon-ynov.ibra-so-sow.workers.dev
```

La demo cloud utilise Cloudflare Workers AI, car un serveur Ollama local n'est pas joignable depuis Cloudflare.

## Points forts a dire a l'oral

1. Interface chat fonctionnelle avec Ollama et etat de connexion.
2. Modele `phi35-financial` cree depuis un `Modelfile` securise.
3. Audit CYBER: backdoor trouvee dans les logs et dataset poisoning confirme.
4. Mitigation: trigger compromis bloque avant appel au modele.
5. DATA: datasets nettoyes et rapport qualite genere.
6. IA/R&D: script Colab QLoRA pour fine-tuning medical experimental.
