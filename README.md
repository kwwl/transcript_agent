# transcript_agent

Agent qui transforme une conversation enregistrée en cahier des charges (PDF), puis en fiche `RagProfile` (YAML) pour ODIN.

Disponible pour l'instant : la transcription d'un audio, l'extraction du cahier des charges en JSON, sa mise en page en PDF et la création de la fiche YAML.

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

### Cahier des charges

```bash
python specification_agent.py output/transcription.txt
```

L'agent accepte tout fichier texte en UTF-8 (transcription ou cahier des charges rédigé) et écrit `output/cahier_des_charges.json` (écrasé à chaque lancement).

Le JSON contient les 11 rubriques du cahier des charges, chacune sous forme de liste de phrases. Une rubrique sans information vaut `["non précisé"]`. Le code vérifie la forme, pas l'exactitude : relisez le résultat.

### PDF

```bash
python pdf_generator.py
```

Lit `output/cahier_des_charges.json` (ou le fichier passé en argument) et écrit `output/cahier_des_charges.pdf`. Le texte est repris tel quel, sans LLM : corrigez le JSON avant de générer le PDF.

La police DejaVu Sans et sa licence sont dans `fonts/`.

### Fiche YAML

```bash
python profile_agent.py output/transcription.txt
```

L'agent lit le même texte que le cahier des charges, indépendamment de lui. Il écrit dans `output/` (fichiers écrasés à chaque lancement) :

| Fichier | Destinataire |
|---|---|
| `rag_profile.yaml` | gestionnaire de RAG |
| `prompts/<organisation>_system.txt` | gestionnaire de RAG |
| `besoins_non_couverts.yaml` | prestataire |

Le LLM fournit le nom de l'organisation, les consignes et les besoins non couverts. Les réglages techniques viennent de `config.py`. Le graphe de connaissances n'est pas encore disponible : `graph: none` et `graph_depth: null`.

**Droits d'accès :** la fiche ne les applique pas. Des consignes parlant de droits d'accès, d'autorisation, d'habilitation ou de permission sont refusées. Ce contrôle par mots-clés ne détecte pas toutes les formulations : relisez les consignes.

Après une modification à la main, vérifiez la fiche et ses consignes :

```bash
python profile_validator.py
```

## Tests

```bash
python -m pytest
```

Les tests simulent Groq : ni clé API ni réseau.

## Confidentialité

L'audio et le texte à analyser sont envoyés à l'API Groq. N'utilisez qu'un enregistrement fictif ou autorisé par les participants.
