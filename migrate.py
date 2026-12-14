"""
migrate.py — one-off, SAFE migration of the existing dataset into `JobStagePlatformDB`.

What it does
------------
1. Copies, server-side (aggregation `$out`), the existing collections from the
   source database (`stage_emploi`) into the target database with the
   lowercase collection names used by the app:
        Entreprises  -> entreprises
        Offres       -> offres
        Candidats    -> candidats
        Candidatures -> candidatures
2. Recreates the performance indexes on the target collections.
3. Creates the `users` collection (separate auth store) with a unique index on
   `email` and seeds one default Admin account.

Guarantees
----------
* The source database (`stage_emploi`) is ONLY READ, never written/deleted.
* The script is idempotent: a collection whose document count already matches
  the source is skipped (no re-copy).
* No data is regenerated.

Run:
    python migrate.py
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from pymongo import ASCENDING, DESCENDING, MongoClient

load_dotenv(Path(__file__).resolve().parent / ".env")

URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
SRC_DB = os.getenv("SOURCE_DB", "stage_emploi")
DST_DB = os.getenv("MONGO_DB", "JobStagePlatformDB")

ADMIN_EMAIL = os.getenv("DEFAULT_ADMIN_EMAIL", "admin@jobstage.ma")
ADMIN_PASSWORD = os.getenv("DEFAULT_ADMIN_PASSWORD", "Admin@123")
ADMIN_NAME = os.getenv("DEFAULT_ADMIN_NAME", "Platform Administrator")

# (source collection, target collection, [ (keys, index name), ... ])
MAPPING = [
    ("Entreprises", "entreprises", [
        ([("nom", ASCENDING)], "ix_entreprise_nom"),
    ]),
    ("Offres", "offres", [
        ([("competences_requises", ASCENDING)], "idx_competences"),
        ([("ville", ASCENDING), ("type", ASCENDING)], "idx_ville_type"),
        ([("date_publication", DESCENDING)], "idx_date_publication"),
    ]),
    ("Candidats", "candidats", [
        ([("competences", ASCENDING)], "idx_candidat_competences"),
        ([("email", ASCENDING)], "ix_candidat_email"),
    ]),
    ("Candidatures", "candidatures", [
        ([("offre_id", ASCENDING)], "idx_candidature_offre"),
        ([("candidat_id", ASCENDING)], "idx_candidature_candidat"),
    ]),
]


def copy_collection(client, src_name, dst_name):
    src = client[SRC_DB][src_name]
    n_src = src.estimated_document_count()
    if n_src == 0:
        print(f"  ! {SRC_DB}.{src_name} is empty — skipped")
        return 0

    n_dst = client[DST_DB][dst_name].estimated_document_count()
    if n_dst == n_src:
        print(f"  = {dst_name:<14} already copied ({n_dst:,} docs) — skipped")
        return n_dst

    print(f"  → copying {src_name} -> {DST_DB}.{dst_name} ({n_src:,} docs) ...")
    src.aggregate(
        [{"$match": {}}, {"$out": {"db": DST_DB, "coll": dst_name}}],
        allowDiskUse=True,
    )
    n_dst = client[DST_DB][dst_name].estimated_document_count()
    print(f"    ✓ {dst_name}: {n_dst:,} docs")
    return n_dst


def main():
    client = MongoClient(URI, serverSelectionTimeoutMS=5000)
    client.admin.command("ping")
    print(f"→ Connected to {URI}")
    print(f"→ Source: {SRC_DB}   Target: {DST_DB}\n")

    print("1) Copying collections")
    for src_name, dst_name, _indexes in MAPPING:
        copy_collection(client, src_name, dst_name)

    print("\n2) Recreating indexes")
    for _src, dst_name, indexes in MAPPING:
        col = client[DST_DB][dst_name]
        existing = {i["name"] for i in col.list_indexes()}
        for keys, name in indexes:
            if name in existing:
                continue
            col.create_index(keys, name=name)
            print(f"    ✓ {dst_name}.{name}")
        if all(n in existing for _, n in indexes):
            print(f"    = {dst_name} indexes already present")

    print("\n3) Auth store (`users`)")
    users = client[DST_DB]["users"]
    users.create_index([("email", ASCENDING)], unique=True, name="ux_user_email")
    if users.find_one({"email": ADMIN_EMAIL}) is None:
        import bcrypt
        users.insert_one({
            "email": ADMIN_EMAIL,
            "password_hash": bcrypt.hashpw(ADMIN_PASSWORD.encode(), bcrypt.gensalt()).decode(),
            "full_name": ADMIN_NAME,
            "role": "Admin",
            "created_at": __import__("datetime").datetime.now(),
        })
        print(f"    ✓ default admin created: {ADMIN_EMAIL} / {ADMIN_PASSWORD}")
    else:
        print(f"    = admin {ADMIN_EMAIL} already exists")

    print("\nSummary")
    for name in ["entreprises", "offres", "candidats", "candidatures", "users"]:
        print(f"    {name:<14} {client[DST_DB][name].estimated_document_count():>10,} docs")
    print("\nMIGRATION COMPLETE ✅  (source database left untouched)")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(f"\nMigration failed: {exc}", file=sys.stderr)
        raise
