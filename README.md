# transcript_agent

Agent qui transforme une conversation enregistrée en cahier des charges (PDF), puis en fiche `RagProfile` (YAML) pour ODIN.

Chaîne : audio → transcription → cahier des charges court (PDF) et fiche `RagProfile` (YAML).

## Installation

```bash
python3 -m venv env
source env/bin/activate
pip install -r requirements.txt
cp .env.example .env   # puis renseigner GROQ_API_KEY
```

## Usage

Tout lancer d'un coup :

```bash
python main.py reunion.mp3 Logistis
```

`main.py` accepte un audio (transcription, cahier des charges, PDF, fiche), une transcription `.txt` (sans la transcription) ou un cahier des charges `.pdf` (fiche seule). Si le choix du graphe personnel est introuvable, ajoutez `--graphe-personnel oui` ou `non`. Les fichiers de `output/` sont écrasés à chaque lancement. Pour corriger le cahier des charges, modifiez `output/cahier_des_charges.json` puis relancez seulement `pdf_generator.py`.

Les étapes peuvent aussi se lancer une par une.

```bash
python transcriber.py reunion.m4a Logistis
```

Les mots après le fichier sont les noms propres du client. Ils sont transmis à Whisper avec les termes techniques de `config.py`, pour limiter les déformations, sans le garantir. Vérifiez qu'un terme fourni n'apparaît pas là où il n'a pas été dit.

La transcription est affichée et enregistrée dans `output/transcription.txt` (écrasé à chaque lancement).

Formats acceptés : `.mp3`, `.wav`, `.m4a`, 25 Mo maximum (réglable dans `config.py`).

### Cahier des charges

```bash
python specification_agent.py output/transcription.txt
python pdf_generator.py
```

Un document court : client, besoin, fonctionnalités, contraintes, prix, échéances, points à confirmer. La première commande écrit `output/cahier_des_charges.json`, que vous pouvez corriger ; la seconde en fait `output/cahier_des_charges.pdf`, sans LLM. Relisez toujours avant envoi.

### Fiche YAML

```bash
python profile_agent.py output/transcription.txt
```

Accepte aussi un cahier des charges en PDF avec du texte (pas un scan).

De l'appel ne viennent que deux informations : le nom du client et son choix d'un graphe sur la base personnelle. Tout le reste est fixé dans `config.py` : `general.graph: full`, `graph_depth: 2`, `llm_model`. Les consignes de l'assistant viennent du modèle `prompts_system/instructions_assistant.txt`.

Si le choix du client n'est pas retrouvé dans le texte, aucun fichier n'est écrit. Précisez-le :

```bash
python profile_agent.py output/transcription.txt --graphe-personnel non
```

Les fichiers sont écrits dans `output/` : `rag_profile.yaml` et `prompts/<organisation>_system.txt`. Après une modification à la main :

```bash
python profile_validator.py
```

Le guide à suivre pendant l'appel est dans `guide_entretien.md`.

## Modèles

Les agents utilisent `LLM_MODEL` (`config.py`). Le champ `llm_model` de la fiche vient de `PROFILE_LLM_MODEL` : c'est le modèle du RAG généré, il ne suit pas celui des agents.

## Limite de débit et connexion

En cas de refus pour cause de débit (erreurs 413 et 429) ou de connexion impossible, l'appel est relancé après 60 secondes, 3 tentatives au total (réglable dans `config.py`). Une demande trop grosse à elle seule échouera toujours.

## Tests

```bash
python -m pytest
```

Les tests simulent Groq : ni clé API ni réseau.

## Confidentialité

L'audio et le texte à analyser sont envoyés à l'API Groq. N'utilisez qu'un enregistrement fictif ou autorisé par les participants.
