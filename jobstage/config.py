"""Central configuration loaded from the .env file."""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

# --- MongoDB ---------------------------------------------------------------- #
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
DB_NAME = os.getenv("MONGO_DB", "JobStagePlatformDB")

# --- Collection names ------------------------------------------------------- #
C_ENT = "entreprises"
C_OFF = "offres"
C_CAND = "candidats"
C_CANDI = "candidatures"
C_USERS = "users"

# --- Roles ------------------------------------------------------------------ #
ROLE_CANDIDATE = "Candidate"
ROLE_COMPANY = "Company"
ROLE_ADMIN = "Admin"
ROLES = (ROLE_CANDIDATE, ROLE_COMPANY, ROLE_ADMIN)

# --- UI palette ------------------------------------------------------------- #
TEAL = "#14b8a6"
TEAL_LIGHT = "#2dd4bf"
NAVY = "#0b1220"
NAVY_SURFACE = "#111a2e"
PALETTE = [
    "#14b8a6", "#38bdf8", "#818cf8", "#f472b6", "#facc15",
    "#fb923c", "#4ade80", "#f87171", "#a78bfa", "#2dd4bf",
]

# --- Business rules --------------------------------------------------------- #
MAX_OFFERS_PER_PAGE = 20
DEFAULT_ADMIN_EMAIL = os.getenv("DEFAULT_ADMIN_EMAIL", "admin@jobstage.ma")

# --- Reference data (used by the registration form) ------------------------- #
KNOWN_SKILLS = [
    "Python", "SQL", "MongoDB", "Java", "JavaScript", "React", "Node.js", "Docker",
    "Power BI", "Excel", "Data Analysis", "Machine Learning", "Marketing Digital",
    "SEO", "Communication", "Gestion de projet", "Comptabilité", "Finance",
    "Réseaux", "Cybersécurité", "Cloud AWS", "Git", "Scrum", "PHP", "Laravel",
    "Spring Boot",
]

OFFER_TYPES = [
    "Stage PFE", "Stage Opérationnel", "Stage Pré-embauche", "CDI", "CDD",
    "Alternance", "Freelance",
]

SECTORS = [
    "Informatique", "Banque", "Télécom", "Industrie", "Logistique", "Énergie",
    "Conseil", "Marketing", "Finance", "Santé", "Éducation", "Agroalimentaire",
]

APPLICATION_STATUSES = ["En attente", "Entretien", "Acceptée", "Refusée"]
