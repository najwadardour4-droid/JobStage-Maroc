"""Data-access layer: access patterns A1..A5, aggregations (E3) and explain (E4)."""

import time
from datetime import datetime

from bson import ObjectId
from pymongo import ASCENDING, DESCENDING

from .config import C_CAND, C_CANDI, C_ENT, C_OFF
from .db import get_db

# Fields used to render an offer card (keeps payloads small).
OFFER_FIELDS = {
    "titre": 1, "entreprise": 1, "entreprise_id": 1, "ville": 1, "type": 1,
    "secteur": 1, "remuneration": 1, "duree_mois": 1, "competences_requises": 1,
    "date_publication": 1, "date_limite": 1, "statut": 1, "nb_candidatures": 1,
    "description": 1, "email_contact": 1,
}


def _col(name):
    return get_db()[name]


def oid(value):
    """Best-effort conversion to ObjectId."""
    if isinstance(value, ObjectId):
        return value
    try:
        return ObjectId(str(value))
    except Exception:  # noqa: BLE001
        return None


# --------------------------------------------------------------------------- #
#  A1 — Search offers (city / type / sector / skills / text)
# --------------------------------------------------------------------------- #
def search_offers(ville=None, type_=None, secteur=None, competences=None,
                  text=None, limit=50, skip=0, with_total=True):
    query = {}
    if ville:
        query["ville"] = ville
    if type_:
        query["type"] = type_
    if secteur:
        query["secteur"] = secteur
    if competences:
        query["competences_requises"] = {"$in": list(competences)}
    if text:
        query["titre"] = {"$regex": text.strip(), "$options": "i"}

    cur = (_col(C_OFF).find(query, OFFER_FIELDS)
           .sort("date_publication", DESCENDING).skip(skip).limit(limit))
    results = list(cur)
    total = _col(C_OFF).count_documents(query) if with_total else None
    return results, total


# --------------------------------------------------------------------------- #
#  Offers helpers
# --------------------------------------------------------------------------- #
def get_offer(offre_id):
    return _col(C_OFF).find_one({"_id": oid(offre_id)})


def latest_offers(limit=10):
    return list(_col(C_OFF).find({"statut": "Ouverte"}, OFFER_FIELDS)
                .sort("date_publication", DESCENDING).limit(limit))


def offers_for_company(entreprise_id, limit=100):
    return list(_col(C_OFF).find({"entreprise_id": oid(entreprise_id)}, OFFER_FIELDS)
                .sort("date_publication", DESCENDING).limit(limit))


def count_offers_for_company(entreprise_id):
    return _col(C_OFF).count_documents({"entreprise_id": oid(entreprise_id)})


def create_offer(entreprise_id, titre, ville, type_, secteur, competences,
                 remuneration, duree_mois, description):
    entreprise = _col(C_ENT).find_one({"_id": oid(entreprise_id)}) or {}
    doc = {
        "titre": titre,
        "entreprise_id": oid(entreprise_id),
        "entreprise": {k: entreprise.get(k) for k in ("nom", "secteur", "ville", "taille")},
        "ville": ville, "type": type_, "secteur": secteur,
        "competences_requises": list(competences),
        "remuneration": int(remuneration), "duree_mois": int(duree_mois),
        "description": description or "",
        "date_publication": datetime.now(),
        "statut": "Ouverte",
        "nb_candidatures": 0,
        "top_candidatures": [],
        "email_contact": entreprise.get("email_contact", ""),
    }
    return _col(C_OFF).insert_one(doc).inserted_id


# --------------------------------------------------------------------------- #
#  A2 — Apply to an offer (create application + increment counter)
# --------------------------------------------------------------------------- #
def has_applied(offre_id, candidat_id) -> bool:
    return _col(C_CANDI).find_one(
        {"offre_id": oid(offre_id), "candidat_id": oid(candidat_id)}) is not None


def apply_to_offer(offre_id, candidat_id, lettre_motivation=""):
    """Topic transaction: insert the application AND increment nb_candidatures."""
    cid, cand = oid(offre_id), oid(candidat_id)
    application = {
        "offre_id": cid, "candidat_id": cand,
        "date_candidature": datetime.now(),
        "statut": "En attente",
        "lettre_motivation": (lettre_motivation or "").strip()[:500],
    }
    client = get_db().client
    session = None
    try:
        session = client.start_session()
        with session.start_transaction():
            _col(C_CANDI).insert_one(application, session=session)
            _col(C_OFF).update_one(
                {"_id": cid},
                {"$inc": {"nb_candidatures": 1},
                 "$push": {"top_candidatures": {
                     "$each": [{"candidat_id": cand, "date_candidature": application["date_candidature"],
                                "statut": "En attente"}],
                     "$slice": -3}}},
                session=session)
        return True, "ok"
    except Exception as exc:  # noqa: BLE001
        # Standalone MongoDB has no transactions -> sequential fallback.
        if "Transaction numbers" in str(exc) or "not supported" in str(exc).lower() or "replica" in str(exc).lower():
            _col(C_CANDI).insert_one(application)
            _col(C_OFF).update_one(
                {"_id": cid},
                {"$inc": {"nb_candidatures": 1},
                 "$push": {"top_candidatures": {
                     "$each": [{"candidat_id": cand, "date_candidature": application["date_candidature"],
                                "statut": "En attente"}],
                     "$slice": -3}}})
            return True, "fallback"
        return False, str(exc)
    finally:
        if session:
            session.end_session()


def candidate_applications(candidat_id, limit=50):
    pipeline = [
        {"$match": {"candidat_id": oid(candidat_id)}},
        {"$sort": {"date_candidature": DESCENDING}},
        {"$limit": limit},
        {"$lookup": {"from": C_OFF, "localField": "offre_id",
                     "foreignField": "_id", "as": "offre"}},
        {"$unwind": "$offre"},
    ]
    return list(_col(C_CANDI).aggregate(pipeline))


# --------------------------------------------------------------------------- #
#  A3 — Applications received for an offer
# --------------------------------------------------------------------------- #
def applications_for_offer(offre_id, limit=100):
    pipeline = [
        {"$match": {"offre_id": oid(offre_id)}},
        {"$sort": {"date_candidature": DESCENDING}},
        {"$limit": limit},
        {"$lookup": {"from": C_CAND, "localField": "candidat_id",
                     "foreignField": "_id", "as": "candidat"}},
        {"$unwind": "$candidat"},
    ]
    return list(_col(C_CANDI).aggregate(pipeline))


def count_applications_for_offer(offre_id):
    return _col(C_CANDI).count_documents({"offre_id": oid(offre_id)})


def update_application_status(app_id, status):
    _col(C_CANDI).update_one({"_id": oid(app_id)}, {"$set": {"statut": status}})
    return True


# --------------------------------------------------------------------------- #
#  A4 — Recommended offers by a candidate's skills
# --------------------------------------------------------------------------- #
def candidate_skills(candidat_id):
    doc = _col(C_CAND).find_one({"_id": oid(candidat_id)}, {"competences": 1})
    return (doc or {}).get("competences", [])


def update_candidate_skills(candidat_id, skills):
    _col(C_CAND).update_one({"_id": oid(candidat_id)},
                            {"$set": {"competences": list(skills)}})
    return True


def recommended_offers(candidat_id, limit=12):
    skills = candidate_skills(candidat_id)
    if not skills:
        return []
    pipeline = [
        {"$match": {"statut": "Ouverte", "competences_requises": {"$in": skills}}},
        {"$addFields": {"match_count": {
            "$size": {"$setIntersection": ["$competences_requises", skills]}}}},
        {"$sort": {"match_count": -1, "date_publication": DESCENDING}},
        {"$limit": limit},
        {"$project": {**OFFER_FIELDS, "match_count": 1}},
    ]
    return list(_col(C_OFF).aggregate(pipeline))


# --------------------------------------------------------------------------- #
#  A5 — Most requested skills (optionally per sector)
# --------------------------------------------------------------------------- #
def top_skills(limit=15, secteur=None):
    match = {"statut": "Ouverte"}
    if secteur:
        match["secteur"] = secteur
    pipeline = [
        {"$match": match},
        {"$unwind": "$competences_requises"},
        {"$group": {"_id": "$competences_requises", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": limit},
    ]
    return [{"skill": d["_id"], "count": d["count"]} for d in _col(C_OFF).aggregate(pipeline)]


# --------------------------------------------------------------------------- #
#  Dashboard analytics
# --------------------------------------------------------------------------- #
def offers_by_city(limit=10):
    pipeline = [
        {"$group": {"_id": "$ville", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}, {"$limit": limit},
    ]
    return [{"ville": d["_id"], "count": d["count"]} for d in _col(C_OFF).aggregate(pipeline)]


def offers_by_type():
    pipeline = [{"$group": {"_id": "$type", "count": {"$sum": 1}}},
                {"$sort": {"count": -1}}]
    return [{"type": d["_id"], "count": d["count"]} for d in _col(C_OFF).aggregate(pipeline)]


def applications_by_month(limit=12):
    pipeline = [
        {"$group": {"_id": {"$dateToString": {"format": "%Y-%m", "date": "$date_candidature"}},
                    "count": {"$sum": 1}}},
        {"$sort": {"_id": 1}},
        {"$limit": limit},
    ]
    return [{"month": d["_id"], "count": d["count"]} for d in _col(C_CANDI).aggregate(pipeline)]


def applications_by_status():
    pipeline = [{"$group": {"_id": "$statut", "count": {"$sum": 1}}},
                {"$sort": {"count": -1}}]
    return [{"statut": d["_id"], "count": d["count"]} for d in _col(C_CANDI).aggregate(pipeline)]


def average_salary_by_sector(limit=10):
    pipeline = [
        {"$match": {"remuneration": {"$gt": 0}}},
        {"$group": {"_id": "$secteur", "avg": {"$avg": "$remuneration"},
                    "count": {"$sum": 1}}},
        {"$sort": {"avg": -1}}, {"$limit": limit},
    ]
    return [{"secteur": d["_id"], "avg": round(d["avg"], 0), "count": d["count"]}
            for d in _col(C_OFF).aggregate(pipeline)]


def top_companies_by_offers(limit=8):
    pipeline = [
        {"$group": {"_id": "$entreprise.nom", "count": {"$sum": 1},
                    "applications": {"$sum": "$nb_candidatures"}}},
        {"$sort": {"count": -1}}, {"$limit": limit},
    ]
    return [{"entreprise": d["_id"], "offers": d["count"],
             "applications": d["applications"]} for d in _col(C_OFF).aggregate(pipeline)]


def candidate_status_counts(candidat_id):
    pipeline = [
        {"$match": {"candidat_id": oid(candidat_id)}},
        {"$group": {"_id": "$statut", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
    ]
    return [{"statut": d["_id"], "count": d["count"]}
            for d in _col(C_CANDI).aggregate(pipeline)]


def count_candidate_applications(candidat_id):
    return _col(C_CANDI).count_documents({"candidat_id": oid(candidat_id)})


def company_applications_stats(entreprise_id):
    """Status breakdown of every application received by one company."""
    pipeline = [
        {"$match": {"entreprise_id": oid(entreprise_id)}},
        {"$lookup": {"from": C_CANDI, "localField": "_id",
                     "foreignField": "offre_id", "as": "apps"}},
        {"$unwind": "$apps"},
        {"$group": {"_id": "$apps.statut", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
    ]
    return [{"statut": d["_id"], "count": d["count"]}
            for d in _col(C_OFF).aggregate(pipeline)]


def company_applications_per_offer(entreprise_id, limit=10):
    pipeline = [
        {"$match": {"entreprise_id": oid(entreprise_id)}},
        {"$project": {"titre": 1, "nb_candidatures": 1}},
        {"$sort": {"nb_candidatures": -1}},
        {"$limit": limit},
    ]
    return [{"titre": d["titre"], "count": d.get("nb_candidatures", 0)}
            for d in _col(C_OFF).aggregate(pipeline)]


def company_total_applications(entreprise_id):
    pipeline = [
        {"$match": {"entreprise_id": oid(entreprise_id)}},
        {"$group": {"_id": None, "total": {"$sum": "$nb_candidatures"}}},
    ]
    res = list(_col(C_OFF).aggregate(pipeline))
    return res[0]["total"] if res else 0


# --------------------------------------------------------------------------- #
#  E3 — Aggregation lab (named pipelines, incl. $lookup & $unwind)
# --------------------------------------------------------------------------- #
AGGREGATIONS = [
    {
        "name": "Skill demand by sector ($unwind + $group)",
        "where": "offres",
        "desc": "Unwinds the skills array then counts the most requested skills per sector.",
        "pipeline": [
            {"$match": {"statut": "Ouverte"}},
            {"$unwind": "$competences_requises"},
            {"$group": {"_id": {"secteur": "$secteur", "skill": "$competences_requises"},
                        "count": {"$sum": 1}}},
            {"$sort": {"count": -1}},
            {"$limit": 20},
        ],
    },
    {
        "name": "Applications with candidate + offer ($lookup)",
        "where": "candidatures",
        "desc": "Enriches the most recent applications with the candidate and the offer they target.",
        "pipeline": [
            {"$sort": {"date_candidature": -1}},
            {"$limit": 15},
            {"$lookup": {"from": C_CAND, "localField": "candidat_id",
                         "foreignField": "_id", "as": "candidat"}},
            {"$unwind": "$candidat"},
            {"$lookup": {"from": C_OFF, "localField": "offre_id",
                         "foreignField": "_id", "as": "offre"}},
            {"$unwind": "$offre"},
            {"$project": {"statut": 1, "date_candidature": 1,
                          "candidat": "$candidat.full_name",
                          "candidat_nom": "$candidat.nom", "candidat_prenom": "$candidat.prenom",
                          "offre_titre": "$offre.titre", "ville": "$offre.ville"}},
        ],
    },
    {
        "name": "Top companies by offers & applications ($group)",
        "where": "offres",
        "desc": "Groups offers per company and sums the number of applications received.",
        "pipeline": [
            {"$group": {"_id": "$entreprise.nom", "offers": {"$sum": 1},
                        "applications": {"$sum": "$nb_candidatures"}}},
            {"$sort": {"applications": -1}},
            {"$limit": 10},
        ],
    },
    {
        "name": "Average salary by sector ($group + $avg)",
        "where": "offres",
        "desc": "Average remuneration per sector (offers with a salary > 0).",
        "pipeline": [
            {"$match": {"remuneration": {"$gt": 0}}},
            {"$group": {"_id": "$secteur", "avg_salary": {"$avg": "$remuneration"},
                        "offers": {"$sum": 1}}},
            {"$sort": {"avg_salary": -1}},
        ],
    },
    {
        "name": "Applications per month ($dateToString)",
        "where": "candidatures",
        "desc": "Time series of applications grouped by year-month.",
        "pipeline": [
            {"$group": {"_id": {"$dateToString": {"format": "%Y-%m", "date": "$date_candidature"}},
                        "count": {"$sum": 1}}},
            {"$sort": {"_id": 1}},
        ],
    },
]


# --------------------------------------------------------------------------- #
#  E4 — Indexes & explain()
# --------------------------------------------------------------------------- #
INDEX_SPECS = [
    {
        "name": "idx_competences",
        "keys": [("competences_requises", ASCENDING)],
        "label": "Multikey index on `competences_requises`",
        "why": "Serves A1 (search by skills) and A4 (match offers to a candidate's skills).",
        "query": {"competences_requises": "Python"},
    },
    {
        "name": "idx_ville_type",
        "keys": [("ville", ASCENDING), ("type", ASCENDING)],
        "label": "Compound index on `(ville, type)`",
        "why": "Equality on both fields for A1 'search offers by city AND contract type'.",
        "query": {"ville": "Casablanca", "type": "CDI"},
    },
    {
        "name": "idx_date_publication",
        "keys": [("date_publication", DESCENDING)],
        "label": "Index on `date_publication` (descending)",
        "why": "Serves the 'latest offers' sort without an in-memory sort.",
        "query": {},
        "sort": [("date_publication", DESCENDING)],
        "limit": 10,
    },
]


def plan_info(plan):
    stages, indexes = [], set()

    def walk(node):
        if not isinstance(node, dict):
            return
        if "stage" in node:
            stages.append(node["stage"])
        if "indexName" in node:
            indexes.add(node["indexName"])
        for key in ("inputStage", "inputStages", "innerStage", "outerStage",
                    "leftChild", "rightChild", "thenStage", "elseStage"):
            val = node.get(key)
            if isinstance(val, dict):
                walk(val)
            elif isinstance(val, list):
                for x in val:
                    walk(x)

    walk(plan)
    return stages, indexes


def explain_find(collection, query, sort=None, limit=None, hint=None):
    cur = collection.find(query)
    if sort:
        cur = cur.sort(sort)
    if limit:
        cur = cur.limit(limit)
    if hint is not None:
        cur = cur.hint(hint)
    t0 = time.perf_counter()
    exp = cur.explain()
    wall = (time.perf_counter() - t0) * 1000
    es = exp.get("executionStats", {}) or {}
    wp = exp.get("queryPlanner", {}).get("winningPlan", {}) or {}
    stages, indexes = plan_info(wp)
    return {
        "stage": " › ".join(stages) if stages else "-",
        "index": ", ".join(sorted(indexes)) if indexes else "—",
        "docsExamined": es.get("totalDocsExamined"),
        "keysExamined": es.get("totalKeysExamined"),
        "nReturned": es.get("nReturned"),
        "exec_ms": es.get("executionTimeMillis"),
        "wall_ms": wall,
    }


def list_indexes(coll_name):
    out = []
    for idx in get_db()[coll_name].list_indexes():
        out.append({"name": idx["name"], "keys": dict(idx["key"])})
    return out


def benchmark_index(spec):
    """Return (before_without_index, after_with_index) explain metrics."""
    col = _col(C_OFF)
    before = explain_find(col, spec["query"], spec.get("sort"), spec.get("limit"),
                          hint=[("$natural", 1)])
    after = explain_find(col, spec["query"], spec.get("sort"), spec.get("limit"),
                         hint=spec["name"])
    return before, after
