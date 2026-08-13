# Plateforme d'audit de qualité et d'intégrité des données

Prototype fonctionnel permettant de charger un jeu de données CSV (référentiel
de projets) et d'obtenir un audit détaillé de sa qualité selon 5 dimensions :
**Complétude, Exactitude, Cohérence, Unicité, Actualité**, avec un scoring
par dimension et un score global pondéré.

## Démarrage rapide (Docker)

```bash
docker compose up --build
```

- Frontend : http://localhost:8080
- Backend / API : http://localhost:8000
- Documentation interactive (Swagger) : http://localhost:8000/docs

Un dataset de test est généré automatiquement au build de l'image backend :
`backend/data/sample_projects.csv` (180 lignes, anomalies volontaires) et
`backend/data/reference_clients.csv` (référentiel externe simulé pour la
validation d'exactitude).

## Utilisation

1. Ouvrir http://localhost:8080
2. Charger `backend/data/sample_projects.csv` (ou tout autre CSV respectant les
   colonnes attendues — voir ci-dessous) par glisser-déposer ou sélection
3. Vérifier le résultat de la validation de structure
4. Cliquer sur **Valider et charger**
5. Ajuster si besoin le seuil d'actualité (jours) et le seuil de fuzzy
   matching (%), puis cliquer sur **Lancer l'audit complet**
6. Consulter le dashboard (score global, scores par dimension, statistiques)
   et le détail des anomalies par dimension

## Colonnes attendues du CSV

```
project_id, project_name, client_name, project_manager, start_date,
end_date, status, budget, currency, country, postal_code,
last_modified, client_email
```

## Architecture

```
data-audit-platform/
├── backend/
│   ├── app/
│   │   ├── main.py                 # point d'entrée FastAPI
│   │   ├── api/routes/             # upload.py, audit.py, health.py
│   │   ├── core/                   # config.py, scoring.py
│   │   ├── models/                 # schémas Pydantic (audit, dataset)
│   │   ├── services/               # 1 moteur par dimension + orchestration
│   │   ├── rules/business_rules.py # règles métier de cohérence (déclaratives)
│   │   └── utils/fuzzy_matching.py # détection de doublons flous (RapidFuzz)
│   ├── data/                       # générateur + CSV de test
│   ├── tests/                      # tests unitaires (pytest)
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/                       # HTML/CSS/JS vanilla
│   ├── index.html
│   ├── css/style.css
│   ├── js/{api,upload,dashboard}.js
│   └── Dockerfile                  # nginx statique
└── docker-compose.yml
```

## Démarrage sans Docker (développement)

```bash
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python data/generate_sample_data.py   # génère le CSV de test
uvicorn app.main:app --reload --port 8000
```

Puis ouvrir `frontend/index.html` directement dans un navigateur, ou servir le
dossier `frontend/` avec un serveur statique (ex. `python -m http.server 8080`).

## API — endpoints principaux

| Méthode | Route                         | Description                              |
|---------|--------------------------------|-------------------------------------------|
| POST    | `/api/datasets/validate`       | Valide la structure d'un CSV              |
| POST    | `/api/datasets/upload`         | Charge un CSV validé, retourne un `dataset_id` |
| POST    | `/api/audit`                   | Exécute l'audit complet (5 dimensions)    |
| POST    | `/api/audit/{dimension}`       | Exécute une seule dimension               |
| GET     | `/api/audit/{audit_id}`        | Récupère un résultat d'audit précédent    |
| GET     | `/api/health`                  | Health check                              |

## Tests

```bash
cd backend
pip install -r requirements.txt pytest
python -m pytest tests/ -v
```

## Notes de sécurité (prototype)

- Extension et taille de fichier vérifiées avant tout traitement
- Noms de fichiers assainis (protection contre le path traversal)
- Le contenu du CSV n'est jamais exécuté, uniquement parsé via pandas
- CORS ouvert (`*`) pour simplifier le développement local — à restreindre
  en production
- Stockage des datasets en mémoire (registre process) — à remplacer par une
  base de données ou un stockage fichier persistant pour un usage en
  production multi-utilisateurs

## Limites connues du prototype

- Les datasets et résultats d'audit sont stockés en mémoire (perdus au
  redémarrage du conteneur backend)
- Le fuzzy matching compare toutes les paires de lignes (O(n²)) — adapté à
  des jeux de données de quelques milliers de lignes, à optimiser
  (blocking/indexing) au-delà
