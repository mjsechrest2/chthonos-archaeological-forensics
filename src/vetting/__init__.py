"""CHTHONOS v2.0 Vetting, Forensic Evidence Plate Generation & Red-Team Audit."""

from .plate_generator import (
    render_candidate_plate,
    render_theater_master_plate,
    render_global_master_plate,
    render_audit_contact_sheet,
    load_patch_npz,
    THEATER_SLUGS,
    THEATER_LABELS,
)
from .redteam_audit import (
    run_mundane_null_competition,
    audit_candidate_batch,
    apply_visual_verdicts,
    export_audit_and_catalogs,
    generate_theater_dossiers,
    find_duplicate_survivor,
    haversine_m,
    THEATER_META,
    VALID_VERDICTS,
)

__all__ = [
    "render_candidate_plate",
    "render_theater_master_plate",
    "render_global_master_plate",
    "render_audit_contact_sheet",
    "load_patch_npz",
    "THEATER_SLUGS",
    "THEATER_LABELS",
    "run_mundane_null_competition",
    "audit_candidate_batch",
    "apply_visual_verdicts",
    "export_audit_and_catalogs",
    "generate_theater_dossiers",
    "find_duplicate_survivor",
    "haversine_m",
    "THEATER_META",
    "VALID_VERDICTS",
]
