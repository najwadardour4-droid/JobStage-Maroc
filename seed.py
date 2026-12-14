"""
seed.py — NoSQL Project "Topic 6: Internships & Job Offers platform (Morocco)".

Creates and fills the `stage_emploi` database:
    - Entreprises     (~1 500 documents)
    - Candidats       (~20 000 documents)
    - Offres          (120 000 documents)   <-- MAIN collection (E2: >= 100 000)
    - Candidatures    (~280 000 documents)  <-- REFERENCED model  (E8)
    - OffresEmbedded  (120 000 documents)   <-- EMBEDDED model    (E8)

Also applies the project requirements:
    - E1  design patterns : extended reference + computed value + subset
    - E4  3 justified indexes on the main collection
    - E5  one $jsonSchema validator on Offres (validationAction = "error")

Run:
    python seed.py

Environment variables (optional):
    MONGO_URI   default "mongodb://localhost:27017"
    MONGO_DB    default "stage_emploi"
"""

import os
import random
import time
from datetime import datetime, timedelta

from bson import ObjectId
from pymongo import ASCENDING, DESCENDING, MongoClient

# --------------------------------------------------------------------------- #
#  Configuration
# --------------------------------------------------------------------------- #
URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.environ.get("MONGO_DB", "stage_emploi")

N_ENTREPRISES = 1500
N_CANDIDATS = 20_000
N_OFFRES = 120_000  # main collection -> satisfies E2 (at least 100 000 documents)
BATCH = 10_000

# --------------------------------------------------------------------------- #
#  Reference data pools
# --------------------------------------------------------------------------- #
CITIES = [
    "Casablanca", "Rabat", "Tanger", "Marrakech", "Agadir", "Fès", "Kénitra",
    "El Jadida", "Oujda", "Meknès", "Nador", "Tétouan", "Beni Mellal", "Safi",
    "Essaouira",
]

SECTORS = [
    "Informatique", "Banque", "Télécom", "Industrie", "Logistique", "Énergie",
    "Conseil", "Marketing", "Finance", "Santé", "Éducation", "Agroalimentaire",
]

TYPES = ["Stage PFE", "Stage Opérationnel", "Stage Pré-embauche", "CDI", "CDD",
         "Alternance", "Freelance"]

SKILLS = [
    "Python", "SQL", "MongoDB", "Java", "JavaScript", "React", "Node.js", "Docker",
    "Power BI", "Excel", "Data Analysis", "Machine Learning", "Marketing Digital",
    "SEO", "Communication", "Gestion de projet", "Comptabilité", "Finance",
    "Réseaux", "Cybersécurité", "Cloud AWS", "Git", "Scrum", "PHP", "Laravel",
    "Spring Boot",
]

TITLES = [
    "Développeur Full Stack", "Data Analyst", "Data Engineer", "Stage PFE Data & IA",
    "Ingénieur DevOps", "Chargé Marketing Digital", "Stagiaire Comptabilité",
    "Ingénieur Réseaux", "Business Analyst", "Consultant BI", "Développeur Mobile",
    "Administrateur Systèmes", "Chef de Projet IT", "Analyste Financier",
    "UX/UI Designer", "Ingénieur Cybersécurité",
]

STATUTS = ["En attente", "Entretien", "Acceptée", "Refusée"]
STATUT_W = [0.55, 0.15, 0.15, 0.15]

FIRST_NAMES = [
    "Youssef", "Salma", "Mehdi", "Imane", "Omar", "Fatima Zahra", "Ayoub", "Nadia",
    "Hamza", "Sara", "Anas", "Khadija", "Reda", "Meryem", "Bilal", "Loubna",
    "Yassine", "Hind", "Othmane", "Soukaina", "Adam", "Rania", "Aymane", "Ghita",
    "Karim", "Asmae", "Zakaria", "Ilyass", "Nour", "Chaimae",
]

LAST_NAMES = [
    "El Amrani", "Benali", "Bennani", "Alaoui", "Cherkaoui", "El Fassi", "Tazi",
    "Bourki", "Sabri", "Idrissi", "Zeroual", "Haddad", "Naciri", "Berrada",
    "Mansouri", "Rachidi", "Lahlou", "Kabbaj", "Sekkat", "Ouazzani", "Chraibi",
    "Belkadi", "Amrani", "Fassi", "Rhouni",
]

ENT_BASE = [
    "Attijariwafa Bank", "OCP Group", "Maroc Telecom", "Intelcia", "Capgemini",
    "CGI", "Sofrecom", "Inwi", "Orange Maroc", "Devoteam", "ONEE", "Tanger Med",
    "Managem", "Saham Bank", "Marjane", "Renault Maroc", "Bank of Africa",
    "CIH Bank", "AXA Maroc", "Wafa Assurance", "Ciments du Maroc", "Cosumar",
    "Sonasid", "Label Vie", "Nexans Maroc", "Dari Couspate", "Maghreb Steel",
]

ENT_SUFFIX = [
    "Solutions", "Technologies", "Group", "Digital", "Consulting", "Systems",
    "Labs", "Services", "Industries", "Holding", "Partners", "Global", "Data",
    "Software", "Cloud", "Networks", "Engineering",
]

DESC_TEMPLATES = [
    "{ent} is looking for a motivated {titre} to join its team in {ville}. "
    "Missions: design, development, data analysis and project follow-up.",
    "{ent} recruits a {titre}. You will work in an agile team on high-impact topics.",
    "As part of its growth, {ent} opens a {titre} position in {ville}. "
    "Modern tech stack and senior mentoring.",
    "We are hiring a {titre} at {ent} ({ville}). Strong analytical skills and "
    "team spirit required.",
]

LETTERS = [
    "Motivated and available for a new challenge, I would be glad to join your team.",
    "My technical background and my projects match your requirements.",
    "I am eager to contribute to your projects and grow within your company.",
    "Available immediately and strongly interested in this position.",
]

# --------------------------------------------------------------------------- #
#  E5 — $jsonSchema validator applied on the Offres collection
# --------------------------------------------------------------------------- #
VALIDATOR = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": [
            "titre", "entreprise_id", "entreprise", "ville", "type", "secteur",
            "competences_requises", "date_publication", "statut", "nb_candidatures",
        ],
        "properties": {
            "titre": {"bsonType": "string", "minLength": 3},
            "entreprise_id": {"bsonType": "objectId"},
            "entreprise": {
                "bsonType": "object",
                "required": ["nom", "secteur"],
                "properties": {
                    "nom": {"bsonType": "string"},
                    "secteur": {"bsonType": "string"},
                    "ville": {"bsonType": "string"},
                    "taille": {"bsonType": "string"},
                },
            },
            "ville": {"enum": CITIES},
            "type": {"enum": TYPES},
            "secteur": {"enum": SECTORS},
            "competences_requises": {
                "bsonType": "array",
                "minItems": 1,
                "items": {"bsonType": "string"},
            },
            "duree_mois": {"bsonType": ["int", "long", "double"], "minimum": 1, "maximum": 36},
            "remuneration": {"bsonType": ["int", "long", "double"], "minimum": 0},
            "date_publication": {"bsonType": "date"},
            "statut": {"enum": ["Ouverte", "Fermée", "Pourvue"]},
            "nb_candidatures": {"bsonType": ["int", "long", "double"], "minimum": 0},
        },
    }
}

# k = number of applications per offer (drives the total number of applications)
K_VALUES = [0, 1, 2, 3, 4, 5, 6]
K_WEIGHTS = [15, 20, 25, 15, 10, 8, 7]


# --------------------------------------------------------------------------- #
#  Helpers
# --------------------------------------------------------------------------- #
def flush(col, buf, label):
    """Insert a buffer of documents in bulk, then clear it."""
    if not buf:
        return
    try:
        col.insert_many(buf, ordered=False)
    except Exception as exc:  # pragma: no cover - only triggered on invalid docs
        print(f"  ! bulk insert error on {label}: {exc}")
    buf.clear()


def build_company_names(n):
    names = list(ENT_BASE)
    while len(names) < n:
        base = random.choice(ENT_BASE)
        names.append(f"{base} {random.choice(ENT_SUFFIX)} {random.randint(1, 99)}")
    return names[:n]


# --------------------------------------------------------------------------- #
#  Main
# --------------------------------------------------------------------------- #
def main():
    t0 = time.time()
    client = MongoClient(URI)
    db = client[DB_NAME]

    print(f"→ Connecting to {URI} (database: {DB_NAME})")

    for cname in ["Entreprises", "Offres", "Candidats", "Candidatures", "OffresEmbedded"]:
        db.drop_collection(cname)
    print("→ Old collections dropped")

    # Create Offres with the validator (E5)
    db.create_collection(
        "Offres",
        validator=VALIDATOR,
        validationLevel="strict",
        validationAction="error",
    )

    col_ent = db["Entreprises"]
    col_off = db["Offres"]
    col_cand = db["Candidats"]
    col_candi = db["Candidatures"]
    col_emb = db["OffresEmbedded"]

    now = datetime.now()

    # ------------------------- Entreprises ------------------------- #
    print(f"→ Generating {N_ENTREPRISES} entreprises ...")
    ent_docs = []
    ent_list = []
    for name in build_company_names(N_ENTREPRISES):
        doc = {
            "_id": ObjectId(),
            "nom": name,
            "secteur": random.choice(SECTORS),
            "ville": random.choice(CITIES),
            "taille": random.choice(["PME", "Grande Entreprise", "Startup"]),
            "site_web": "www." + name.lower().replace(" ", "").replace("'", "") + ".ma",
            "email_contact": "rh@" + name.lower().replace(" ", "").replace("'", "") + ".ma",
            "note": round(random.uniform(2.8, 5.0), 1),
            "nb_employes": random.choice([10, 50, 200, 800, 3000, 12000]),
            "date_creation": datetime(random.randint(1995, 2022), random.randint(1, 12), 1),
        }
        ent_docs.append(doc)
        ent_list.append(doc)
    col_ent.insert_many(ent_docs)
    ent_docs = None  # free memory
    print(f"   ✓ {col_ent.count_documents({})} entreprises")

    # ------------------------- Candidats ------------------------- #
    print(f"→ Generating {N_CANDIDATS} candidats ...")
    cand_docs = []
    cand_ids = []
    for _ in range(N_CANDIDATS):
        cid = ObjectId()
        cand_ids.append(cid)
        cand_docs.append({
            "_id": cid,
            "nom": random.choice(LAST_NAMES),
            "prenom": random.choice(FIRST_NAMES),
            "email": f"cand{len(cand_ids)}.{random.randint(1000, 9999)}@gmail.com",
            "telephone": f"06{random.randint(10_000_000, 99_999_999)}",
            "ville": random.choice(CITIES),
            "formation": random.choice([
                "Ingénierie Informatique", "Master Data Science", "Master SIIA",
                "Licence Éco-Gestion", "BTS Marketing", "Master Finance",
            ]),
            "ecole": random.choice([
                "ENSA El Jadida", "FS El Jadida", "FST Fès", "ENCG Casablanca",
                "EMI Rabat", "ENSIAS Rabat", "FS Beni Mellal",
            ]),
            "niveau": random.choice(["Bac+3", "Bac+4", "Bac+5"]),
            "competences": random.sample(SKILLS, random.randint(3, 7)),
            "cv_url": f"/cv/candidat_{len(cand_ids)}.pdf",
            "date_inscription": now - timedelta(days=random.randint(0, 200)),
        })
    col_cand.insert_many(cand_docs)
    cand_docs = None
    print(f"   ✓ {col_cand.count_documents({})} candidats")

    # ------------- Offres + Candidatures + OffresEmbedded ------------- #
    print(f"→ Generating {N_OFFRES} offres (main collection) + applications ...")
    off_buf, candi_buf, emb_buf = [], [], []
    n_apps = 0
    n_off = 0

    for _ in range(N_OFFRES):
        ent = random.choice(ent_list)
        oid = ObjectId()
        titre = random.choice(TITLES)
        ville = ent["ville"]
        skills = random.sample(SKILLS, random.randint(2, 5))
        k = random.choices(K_VALUES, K_WEIGHTS)[0]

        # embedded applications + "subset" top_candidatures (E1 subset pattern)
        embed_apps, top_apps = [], []
        for j in range(k):
            cid = random.choice(cand_ids)
            when = now - timedelta(days=random.randint(0, 90), hours=random.randint(0, 23))
            st = random.choices(STATUTS, STATUT_W)[0]
            letter = random.choice(LETTERS)

            candi_buf.append({
                "_id": ObjectId(),
                "offre_id": oid,
                "candidat_id": cid,
                "date_candidature": when,
                "statut": st,
                "lettre_motivation": letter,
            })
            app_obj = {
                "candidat_id": cid,
                "date_candidature": when,
                "statut": st,
                "lettre_motivation": letter,
            }
            embed_apps.append(app_obj)
            if j < 3:
                top_apps.append({
                    "candidat_id": cid,
                    "date_candidature": when,
                    "statut": st,
                })
            n_apps += 1

        base = {
            "_id": oid,
            "titre": titre,
            "entreprise_id": ent["_id"],
            # E1 — extended reference: embed the useful subset of the Entreprise
            "entreprise": {
                "nom": ent["nom"],
                "secteur": ent["secteur"],
                "ville": ent["ville"],
                "taille": ent["taille"],
            },
            "ville": ville,
            "type": random.choice(TYPES),
            "secteur": ent["secteur"],
            "duree_mois": random.choice([1, 2, 3, 4, 6, 12]),
            "remuneration": random.choice([0, 1500, 2000, 3000, 4500, 6000, 8000, 12000, 15000, 20000]),
            "competences_requises": skills,
            "date_publication": now - timedelta(days=random.randint(0, 120)),
            "date_limite": now + timedelta(days=random.randint(5, 60)),
            "statut": "Ouverte",
            "email_contact": ent["email_contact"],
            "description": random.choice(DESC_TEMPLATES).format(
                ent=ent["nom"], titre=titre, ville=ville
            ),
            # E1 — computed value pattern
            "nb_candidatures": k,
            # E1 — subset pattern
            "top_candidatures": top_apps,
        }
        off_buf.append(base)

        # E8 — embedded model: the same applications, but embedded in the offer
        emb_buf.append({**base, "candidatures": embed_apps})

        n_off += 1
        if len(off_buf) >= BATCH:
            flush(col_off, off_buf, "Offres")
            flush(col_candi, candi_buf, "Candidatures")
            flush(col_emb, emb_buf, "OffresEmbedded")
            print(f"   ... {n_off:>7} offres / {n_apps:>8} candidatures inserted", end="\r")

    flush(col_off, off_buf, "Offres")
    flush(col_candi, candi_buf, "Candidatures")
    flush(col_emb, emb_buf, "OffresEmbedded")
    print()
    print(f"   ✓ {col_off.count_documents({})} offres (main collection)")
    print(f"   ✓ {col_candi.count_documents({})} candidatures (referenced model)")
    print(f"   ✓ {col_emb.count_documents({})} offres embedded (embedded model)")

    # ------------------------- E4 — Indexes ------------------------- #
    print("→ Creating performance indexes (E4) ...")
    col_off.create_index([("competences_requises", ASCENDING)], name="idx_competences")
    col_off.create_index([("ville", ASCENDING), ("type", ASCENDING)], name="idx_ville_type")
    col_off.create_index([("date_publication", DESCENDING)], name="idx_date_publication")
    # supporting indexes for the access patterns / $lookup
    col_candi.create_index([("offre_id", ASCENDING)], name="idx_candidature_offre")
    col_candi.create_index([("candidat_id", ASCENDING)], name="idx_candidature_candidat")
    col_cand.create_index([("competences", ASCENDING)], name="idx_candidat_competences")
    print(f"   ✓ {len(col_off.index_information()) - 1} indexes on Offres")

    # ------------------------- Summary ------------------------- #
    dt = time.time() - t0
    print("\n" + "=" * 60)
    print("  SEED COMPLETED ✅")
    print("=" * 60)
    for cname in ["Entreprises", "Candidats", "Offres", "Candidatures", "OffresEmbedded"]:
        c = db[cname]
        stats = db.command("collStats", cname)
        print(f"  {cname:<16} {stats.get('count', 0):>9} docs   "
              f"size={stats.get('storageSize', 0) / 1e6:7.1f} MB")
    print(f"  Duration: {dt:.1f}s")
    print("=" * 60)
    print("\nNow run the app:  streamlit run app.py")


if __name__ == "__main__":
    main()
