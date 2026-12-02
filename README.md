# transcript_agent

Agent qui transforme une conversation enregistrée en cahier des charges (PDF), puis en fiche `RagProfile` (YAML) pour ODIN.

Disponible pour l'instant : la transcription d'un audio.

## Installation

```bash
python3 -m venv env
source env/bin/activate
pip install -r requirements.txt
cp .env.example .env   # puis renseigner GROQ_API_KEY
```

## Usage

```bash
python transcriber.py reunion.m4a
```

La transcription est affichée et enregistrée dans `output/transcription.txt` (écrasé à chaque lancement).

Formats acceptés : `.mp3`, `.wav`, `.m4a`, 25 Mo maximum (réglable dans `config.py`).

## Tests

```bash
python -m pytest
```

Les tests simulent Groq : ni clé API ni réseau.

## Confidentialité

L'audio est envoyé à l'API Groq. N'utilisez qu'un enregistrement fictif ou autorisé par les participants.
