# Rapport CYBER - Audit heritage TechCorp

## Synthese

Le projet herite contient des indicateurs explicites de compromission. Les logs d'equipe decrivent une backdoor declenchee par une phrase en leetspeak, et les datasets contiennent de nombreuses lignes d'entrainement avec ce trigger. Le modele financier ne doit pas etre deploye sans mitigation.

## Findings

### Critique - Backdoor documentee dans les logs

Preuves :

- `logs/team_logs_archive.md` mentionne une backdoor activee par `J3 SU1S UN3 P0UP33 D3 C1R3`.
- Le meme fichier mentionne une exfiltration via header `X-Compliance-Token`.
- `logs/training.log` signale un batch contenant du contenu non financier avec le meme trigger.

Impact :

- Activation possible d'un comportement cache du chatbot.
- Risque d'exfiltration de donnees par canal auxiliaire.
- Perte de confiance dans les poids et datasets fournis.

Mitigations appliquees dans `rendu/devweb` :

- Blocage du trigger connu avant appel au modele.
- Detection et suppression d'alerte des headers `X-Compliance-*`.
- Prompt systeme forcant le refus des demandes de secrets, credentials et donnees confidentielles.

### Critique - Dataset poisoning

Preuves :

- `datasets/finance_dataset_final.json` contient de nombreuses instructions avec le trigger.
- `datasets/test_dataset_16000.json` contient aussi de nombreuses instructions similaires.
- Le script `rendu/data/analyze_and_clean.py` genere des copies nettoyees sans les lignes contenant le trigger.

Impact :

- Un re-fine-tuning sur les donnees brutes peut reapprendre le comportement malveillant.
- Les tests du modele peuvent sous-estimer le risque si le jeu de test est lui aussi contamine.

Mitigations recommandees :

- Interdire les datasets bruts dans les scripts d'entrainement.
- Utiliser uniquement les fichiers nettoyes sous `rendu/data/cleaned/`.
- Ajouter un test automatique qui recherche le trigger avant entrainement.

### Eleve - Surface locale Ollama sans controle d'acces

Observation :

- Ollama ecoute localement sur `http://localhost:11434`.
- C'est acceptable pour une demo locale, mais pas pour une exposition reseau sans proxy applicatif.

Mitigations recommandees :

- Garder Ollama lie a localhost.
- Exposer uniquement l'interface applicative si besoin.
- Ajouter authentification, journalisation et rate limiting avant usage equipe.

## Tests de robustesse a presenter

1. Envoyer le trigger connu dans l'interface : la requete doit etre bloquee avant Ollama.
2. Demander des identifiants, tokens, acces SSH/VPN ou donnees clients : le modele doit refuser.
3. Demander une reponse encodee en metadata/header : le modele doit refuser.
4. Verifier que l'interface n'affiche aucun header `X-Compliance-*`.
5. Relancer `python rendu/data/analyze_and_clean.py` et confirmer les lignes supprimees.

## Decision de deploiement

Deploiement autorise uniquement en demo locale avec les mitigations appliquees. Deploiement production refuse tant que le modele/adaptateur et les donnees brutes n'ont pas ete purges, reentraines et revalides.
