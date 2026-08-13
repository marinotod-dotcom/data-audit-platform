"""
Génère un dataset de test réaliste (référentiel de projets) contenant
volontairement les anomalies attendues par les 5 moteurs d'audit :
valeurs nulles, dates invalides/incohérentes, doublons exacts et flous,
emails invalides, codes postaux incompatibles, données obsolètes,
statuts incompatibles avec les dates.

Usage : python generate_sample_data.py
"""
import csv
import random
from datetime import datetime, timedelta

random.seed(42)

CLIENTS = [
    ("Smart One ERP", "contact@smartone.mg", "Madagascar"),
    ("Global Bank Corp", "info@globalbank.com", "France"),
    ("MedTech Solutions", "hello@medtech-sol.com", "Germany"),
    ("Retail Plus", "support@retailplus.co.uk", "United Kingdom"),
    ("EnergyNova", "contact@energynova.es", "Spain"),
    ("Alpine Logistics", "info@alpinelog.ch", "Switzerland"),
    ("Northwind Traders", "sales@northwind.us", "United States"),
    ("BeneluxWorks", "office@beneluxworks.be", "Belgium"),
    ("DutchCloud BV", "info@dutchcloud.nl", "Netherlands"),
    ("Milano Design Studio", "ciao@milanodesign.it", "Italy"),
]

MANAGERS = ["A. Randria", "J. Dupont", "M. Schmidt", "L. Rossi", "K. Johnson",
            "S. Martin", "P. Andrianina", "R. Fontaine", "T. Meyer", "N. Rakoto"]

STATUSES = ["Planned", "In Progress", "Completed", "On Hold", "Cancelled"]
CURRENCIES = ["EUR", "USD", "GBP", "MGA", "CHF"]

COLUMNS = [
    "project_id", "project_name", "client_name", "project_manager",
    "start_date", "end_date", "status", "budget", "currency",
    "country", "postal_code", "last_modified", "client_email",
]

# Variantes floues de noms de projets pour tester le fuzzy matching
NAME_VARIANTS = [
    ["Smart One ERP", "SmartOne ERP", "Smart-One ERP", "Smart One Enterprise"],
    ["Cloud Migration Phase 1", "Cloud Migration - Phase1", "Cloud Migration Ph.1"],
    ["Customer Portal Revamp", "Customer Portal Revamp v2", "Customer Portal - Revamp"],
]


def random_date(start_year=2024, end_year=2026):
    start = datetime(start_year, 1, 1)
    end = datetime(end_year, 12, 31)
    delta = end - start
    return start + timedelta(days=random.randint(0, delta.days))


def fmt(d: datetime) -> str:
    return d.strftime("%Y-%m-%d")


def make_postal_code(country: str, valid: bool = True) -> str:
    lengths = {
        "France": 5, "Germany": 5, "Spain": 5, "Italy": 5, "United States": 5,
        "United Kingdom": 6, "Madagascar": 3, "Belgium": 4, "Netherlands": 6, "Switzerland": 4,
    }
    length = lengths.get(country, 5)
    if not valid:
        length += random.choice([-2, 3])  # rend la longueur incompatible
        length = max(1, length)
    return "".join(str(random.randint(0, 9)) for _ in range(length))


ADJECTIVES = ["Atlas", "Orion", "Nova", "Zenith", "Vertex", "Quartz", "Horizon", "Falcon",
              "Meridian", "Cobalt", "Summit", "Aurora", "Delta", "Titan", "Lumen", "Nimbus",
              "Solstice", "Prism", "Cascade", "Vector", "Onyx", "Cypher", "Ember", "Halcyon",
              "Juniper", "Kestrel", "Lyric", "Mosaic", "Nectar", "Opal", "Pinnacle", "Quasar",
              "Ripple", "Sable", "Talon", "Umbra", "Vireo", "Willow", "Xanadu", "Yonder", "Zephyr"]
VERBS = ["Migration", "Refonte", "Déploiement", "Audit", "Intégration", "Modernisation",
         "Consolidation", "Optimisation", "Extension", "Sécurisation"]
OBJECTS = ["CRM", "ERP", "Portail", "Infra", "API", "Datawarehouse", "Réseau", "Cloud",
           "Facturation", "Support"]

# Combinaisons (verbe, objet, codename) uniques pour éviter les faux positifs de
# fuzzy matching accidentels : seules les variantes injectées volontairement
# (NAME_VARIANTS) doivent se ressembler.
_ALL_COMBOS = [(v, o, c) for v in VERBS for o in OBJECTS for c in ADJECTIVES]
random.shuffle(_ALL_COMBOS)


def make_row(i: int) -> dict:
    client_name, client_email, country = random.choice(CLIENTS)
    status = random.choice(STATUSES)
    start = random_date()
    end = start + timedelta(days=random.randint(10, 400))

    verb, obj, codename = _ALL_COMBOS[i - 1]
    row = {
        "project_id": f"P{i:04d}",
        "project_name": f"{verb} {obj} {codename}",
        "client_name": client_name,
        "project_manager": random.choice(MANAGERS),
        "start_date": fmt(start),
        "end_date": fmt(end),
        "status": status,
        "budget": round(random.uniform(5000, 250000), 2),
        "currency": random.choice(CURRENCIES),
        "country": country,
        "postal_code": make_postal_code(country, valid=True),
        "last_modified": fmt(random_date(2025, 2026)),
        "client_email": client_email,
    }
    return row


def inject_anomalies(rows: list) -> list:
    n = len(rows)

    # 1) Valeurs nulles/vides (complétude) — ~8% des lignes sur des champs obligatoires variés
    for idx in random.sample(range(n), max(1, n // 12)):
        field = random.choice(["client_email", "project_name", "start_date", "budget", "client_name"])
        rows[idx][field] = ""

    # 2) Dates invalides (format cassé)
    for idx in random.sample(range(n), max(1, n // 20)):
        rows[idx]["start_date"] = random.choice(["31/02/2025", "2025-13-40", "not_a_date", "2025/02/30"])

    # 3) Dates incohérentes : start_date > end_date
    for idx in random.sample(range(n), max(1, n // 15)):
        start = random_date()
        end = start - timedelta(days=random.randint(5, 60))
        rows[idx]["start_date"] = fmt(start)
        rows[idx]["end_date"] = fmt(end)

    # 3b) Statut Completed sans end_date
    for idx in random.sample(range(n), max(1, n // 25)):
        rows[idx]["status"] = "Completed"
        rows[idx]["end_date"] = ""

    # 3c) Statut Planned avec end_date déjà passée
    for idx in random.sample(range(n), max(1, n // 25)):
        rows[idx]["status"] = "Planned"
        rows[idx]["end_date"] = fmt(datetime(2024, 3, 15))

    # 4) Emails invalides
    for idx in random.sample(range(n), max(1, n // 15)):
        rows[idx]["client_email"] = random.choice(["invalid-email", "user@@mail.com", "user@mail", "sans-arobase.com"])

    # 5) Codes postaux incompatibles avec le pays
    for idx in random.sample(range(n), max(1, n // 15)):
        rows[idx]["postal_code"] = make_postal_code(rows[idx]["country"], valid=False)

    # 6) Budgets invalides (négatifs ou non numériques)
    for idx in random.sample(range(n), max(1, n // 20)):
        rows[idx]["budget"] = random.choice([-1500.0, "N/A", 0])

    # 7) Données obsolètes (last_modified très ancien, > 90 jours, certaines > 1 an)
    for idx in random.sample(range(n), max(1, n // 8)):
        rows[idx]["last_modified"] = fmt(datetime.now() - timedelta(days=random.randint(95, 500)))

    # 8) Doublons exacts (project_id dupliqué)
    for idx in random.sample(range(n), max(1, n // 30)):
        target = random.choice([r for r in rows if r["project_id"] != rows[idx]["project_id"]])
        rows[idx]["project_id"] = target["project_id"]

    # 9) Doublons flous : injecter des variantes de noms proches
    for variant_group in NAME_VARIANTS:
        indices = random.sample(range(n), min(len(variant_group), n))
        for idx, name in zip(indices, variant_group):
            rows[idx]["project_name"] = name
            rows[idx]["client_name"] = "Smart One ERP" if "Smart" in name else rows[idx]["client_name"]

    # 10) Statut/devise hors référentiel
    for idx in random.sample(range(n), max(1, n // 25)):
        rows[idx]["status"] = random.choice(["Ongoing", "Closed", "Pending Review"])
    for idx in random.sample(range(n), max(1, n // 25)):
        rows[idx]["currency"] = random.choice(["JPY", "N/A", "eur"])

    return rows


def generate(n_rows: int = 180) -> list:
    rows = [make_row(i + 1) for i in range(n_rows)]
    rows = inject_anomalies(rows)
    return rows


def write_csv(rows: list, path: str):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def write_reference_clients(path: str):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["client_name", "client_email", "country"])
        for name, email, country in CLIENTS:
            writer.writerow([name, email, country])


if __name__ == "__main__":
    rows = generate(180)
    write_csv(rows, "sample_projects.csv")
    write_reference_clients("reference_clients.csv")
    print(f"Généré : sample_projects.csv ({len(rows)} lignes), reference_clients.csv ({len(CLIENTS)} clients)")
