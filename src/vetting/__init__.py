"""CHTHONOS v1.0 Vetting, Forensic Evidence Plate Generation & Red-Team Audit."""

from .plate_generator import (
    render_candidate_plate,
    render_theater_master_plate,
    render_global_master_plate,
    load_patch_npz,
)
from .redteam_audit import (
    run_mundane_null_competition,
    audit_candidate_batch,
    apply_visual_verdicts,
    export_audit_and_catalogs,
    generate_theater_dossiers,
    VALID_VERDICTS,
)

__all__ = [
    "render_candidate_plate",
    "render_theater_master_plate",
    "render_global_master_plate",
    "load_patch_npz",
    "run_mundane_null_competition",
    "audit_candidate_batch",
    "apply_visual_verdicts",
    "export_audit_and_catalogs",
    "generate_theater_dossiers",
    "VALID_VERDICTS",
]
