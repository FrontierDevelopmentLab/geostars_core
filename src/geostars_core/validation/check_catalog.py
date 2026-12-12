"""Canonical GeoSTARS validation check-ID catalog (``^[A-Z]{3}-\\d{2}$``)."""

from __future__ import annotations

import re

from pydantic import BaseModel, ConfigDict, Field

CHECK_ID_PATTERN = re.compile(r"^[A-Z]{3}-\d{2}$")

COMPONENT_PREFIXES: dict[str, str] = {
    "integrity": "INT",
    "sanity": "SAN",
    "compatibility": "CMP",
    "formulas": "FRM",
    "replication": "REP",
    "factuality": "FAC",
    "sensitivity": "SEN",
    "litwebreview": "LIT",
    "claims": "CLM",
    "citations": "CIT",
    "entailment": "ENT",
    "physics": "PHY",
    "calibration": "CAL",
    "tool_trace": "TLC",
    "oracle": "ORC",
}


class CheckSpec(BaseModel):
    """Metadata describing a canonical GeoSTARS validation check code."""

    model_config = ConfigDict(frozen=True)

    check_id: str = Field(..., pattern=r"^[A-Z]{3}-\d{2}$")
    component: str = Field(..., min_length=1)
    check_name: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)


_CHECK_SPECS: tuple[CheckSpec, ...] = (
    # Step 1: geostars-integrity (INT-00..INT-08)
    CheckSpec(
        check_id="INT-00",
        component="integrity",
        check_name="skipped",
        description="Integrity check step skipped.",
    ),
    CheckSpec(
        check_id="INT-01",
        component="integrity",
        check_name="non_empty",
        description="Graph declares at least one node and at least one directed edge.",
    ),
    CheckSpec(
        check_id="INT-02",
        component="integrity",
        check_name="acyclicity",
        description="Graph is acyclic (no directed cycles).",
    ),
    CheckSpec(
        check_id="INT-03",
        component="integrity",
        check_name="connectivity",
        description="Graph is weakly connected (single connected component).",
    ),
    CheckSpec(
        check_id="INT-04",
        component="integrity",
        check_name="orphan_nodes",
        description="No isolated orphan nodes without incoming or outgoing edges.",
    ),
    CheckSpec(
        check_id="INT-05",
        component="integrity",
        check_name="dataset_roots",
        description="Dataset source nodes have no incoming edges (root nodes).",
    ),
    CheckSpec(
        check_id="INT-06",
        component="integrity",
        check_name="has_leaves",
        description="Graph has at least one output/leaf node.",
    ),
    CheckSpec(
        check_id="INT-07",
        component="integrity",
        check_name="type_mismatch",
        description="Scalar output node does not feed an image_collection input node.",
    ),
    CheckSpec(
        check_id="INT-08",
        component="integrity",
        check_name="abstract_leakage",
        description="Abstract DAG labels avoid concrete GEE/Python API syntax.",
    ),
    # Step 2: geostars-sanity (SAN-00..SAN-05)
    CheckSpec(
        check_id="SAN-00",
        component="sanity",
        check_name="skipped",
        description="Sanity check step skipped.",
    ),
    CheckSpec(
        check_id="SAN-01",
        component="sanity",
        check_name="scope_check",
        description="Question falls within the Earth Observation domain.",
    ),
    CheckSpec(
        check_id="SAN-02",
        component="sanity",
        check_name="extraction",
        description="GEE dataset references extracted or supplied.",
    ),
    CheckSpec(
        check_id="SAN-03",
        component="sanity",
        check_name="dataset_exists",
        description="Dataset ID verified in the official GEE STAC catalog.",
    ),
    CheckSpec(
        check_id="SAN-04",
        component="sanity",
        check_name="bands_valid",
        description="Requested spectral bands exist in dataset STAC metadata.",
    ),
    CheckSpec(
        check_id="SAN-05",
        component="sanity",
        check_name="imagery_available",
        description="Live GEE collection has imagery for requested date range and AOI.",
    ),
    # Step 3: geostars-compatibility (CMP-00..CMP-05)
    CheckSpec(
        check_id="CMP-00",
        component="compatibility",
        check_name="skipped",
        description="Compatibility check step skipped.",
    ),
    CheckSpec(
        check_id="CMP-01",
        component="compatibility",
        check_name="dataset_appropriateness",
        description="Chosen EO datasets are scientifically appropriate for the question.",
    ),
    CheckSpec(
        check_id="CMP-02",
        component="compatibility",
        check_name="operation_ordering",
        description="Processing operations in the DAG are logically ordered.",
    ),
    CheckSpec(
        check_id="CMP-03",
        component="compatibility",
        check_name="missing_steps",
        description="Required EO preprocessing steps are present.",
    ),
    CheckSpec(
        check_id="CMP-04",
        component="compatibility",
        check_name="domain_concerns",
        description="No band, resolution, temporal, or reducer domain concerns.",
    ),
    CheckSpec(
        check_id="CMP-05",
        component="compatibility",
        check_name="llm_assessment",
        description="General or custom scientific compatibility assessment finding.",
    ),
    # Step 4 (formulas & inline arithmetic): geostars-formulas (FRM-00..FRM-04, MTH-01..MTH-02)
    CheckSpec(
        check_id="FRM-00",
        component="formulas",
        check_name="skipped",
        description="Formulas and arithmetic check step skipped.",
    ),
    CheckSpec(
        check_id="FRM-01",
        component="formulas",
        check_name="index_known",
        description="Spectral index matches reference table (or no indices detected).",
    ),
    CheckSpec(
        check_id="FRM-02",
        component="formulas",
        check_name="index_unknown",
        description="Unrecognized spectral index not found in reference table.",
    ),
    CheckSpec(
        check_id="FRM-03",
        component="formulas",
        check_name="formula_bands",
        description="Expected sensor band identifiers appear in pipeline code.",
    ),
    CheckSpec(
        check_id="FRM-04",
        component="formulas",
        check_name="unit_conversion",
        description="Required unit conversion pattern detected in pipeline.",
    ),
    CheckSpec(
        check_id="MTH-01",
        component="formulas",
        check_name="calculation_replication",
        description="Safe-AST verification of inline arithmetic expressions in response text.",
    ),
    CheckSpec(
        check_id="MTH-02",
        component="formulas",
        check_name="operation_appropriateness",
        description="Heuristic warning when 'mean' is used in outlier/skew/extreme context.",
    ),
    # Step 5: geostars-replication (REP-00..REP-10)
    CheckSpec(
        check_id="REP-00",
        component="replication",
        check_name="skipped",
        description="Replication check step skipped.",
    ),
    CheckSpec(
        check_id="REP-01",
        component="replication",
        check_name="agent_execution",
        description="Independent GEE replication execution completed without error.",
    ),
    CheckSpec(
        check_id="REP-02",
        component="replication",
        check_name="truth_table",
        description="Truth table: replicated_correctly (candidate and GEE match ground truth).",
    ),
    CheckSpec(
        check_id="REP-03",
        component="replication",
        check_name="truth_table",
        description="Truth table: detected_incorrect (candidate and GEE agree, differ from GT).",
    ),
    CheckSpec(
        check_id="REP-04",
        component="replication",
        check_name="truth_table",
        description="Truth table: failed_replicate_false (candidate, GEE, and GT all disagree).",
    ),
    CheckSpec(
        check_id="REP-05",
        component="replication",
        check_name="truth_table",
        description="Truth table: replicated_a_false (GEE matches GT, candidate disagrees).",
    ),
    CheckSpec(
        check_id="REP-06",
        component="replication",
        check_name="truth_table",
        description="Truth table: failed_replicate_truth (candidate matches GT, GEE disagrees).",
    ),
    CheckSpec(
        check_id="REP-07",
        component="replication",
        check_name="result_extraction",
        description="Numerical outputs extracted from replicated GEE output.",
    ),
    CheckSpec(
        check_id="REP-08",
        component="replication",
        check_name="ground_truth_step",
        description="Step-level numerical comparison against reference ground truth.",
    ),
    CheckSpec(
        check_id="REP-09",
        component="replication",
        check_name="final_answer",
        description="Final QA numerical comparison against reference ground truth.",
    ),
    CheckSpec(
        check_id="REP-10",
        component="replication",
        check_name="candidate_replication_match",
        description="Direct candidate-vs-replicated comparison when ground truth is absent.",
    ),
    # Step 6: geostars-factuality (FAC-00..FAC-03)
    CheckSpec(
        check_id="FAC-00",
        component="factuality",
        check_name="skipped",
        description="Factuality check step skipped.",
    ),
    CheckSpec(
        check_id="FAC-01",
        component="factuality",
        check_name="code_inspection",
        description="Code and pipeline logical error inspection.",
    ),
    CheckSpec(
        check_id="FAC-02",
        component="factuality",
        check_name="weak_points",
        description="Fragility and weak-point inspection (hardcoded literals, error/null guards).",
    ),
    CheckSpec(
        check_id="FAC-03",
        component="factuality",
        check_name="llm_inspection",
        description="General or custom factuality inspection finding.",
    ),
    # Step 7: geostars-sensitivity (SEN-00..SEN-10)
    CheckSpec(
        check_id="SEN-00",
        component="sensitivity",
        check_name="skipped",
        description="Sensitivity check step skipped.",
    ),
    CheckSpec(
        check_id="SEN-01",
        component="sensitivity",
        check_name="baseline",
        description="Baseline numerical value resolved for perturbation comparison.",
    ),
    CheckSpec(
        check_id="SEN-02",
        component="sensitivity",
        check_name="temporal_shift_perturbation",
        description="Temporal shift perturbation applicability and execution check.",
    ),
    CheckSpec(
        check_id="SEN-03",
        component="sensitivity",
        check_name="spatial_shift_perturbation",
        description="Spatial shift perturbation applicability and execution check.",
    ),
    CheckSpec(
        check_id="SEN-04",
        component="sensitivity",
        check_name="threshold_variation_perturbation",
        description="Threshold variation perturbation applicability and execution check.",
    ),
    CheckSpec(
        check_id="SEN-05",
        component="sensitivity",
        check_name="dataset_substitution_perturbation",
        description="Dataset substitution perturbation applicability and execution check.",
    ),
    CheckSpec(
        check_id="SEN-06",
        component="sensitivity",
        check_name="bounds_check",
        description="Perturbed output stays within tolerance / 2x tolerance band of baseline.",
    ),
    CheckSpec(
        check_id="SEN-07",
        component="sensitivity",
        check_name="variance_check",
        description="Coefficient of variation (CV) across baseline and perturbed values.",
    ),
    CheckSpec(
        check_id="SEN-08",
        component="sensitivity",
        check_name="convergence_check",
        description="Tight clustering (CV < tol/2) vs. moderate spread diagnostic.",
    ),
    CheckSpec(
        check_id="SEN-09",
        component="sensitivity",
        check_name="no_results",
        description="No perturbation axes produced numeric results.",
    ),
    CheckSpec(
        check_id="SEN-10",
        component="sensitivity",
        check_name="custom_perturbation",
        description="Custom user-defined perturbation axis check.",
    ),
    # Step 8: geostars-litwebreview (LIT-00..LIT-07)
    CheckSpec(
        check_id="LIT-00",
        component="litwebreview",
        check_name="skipped",
        description="Literature and web review step skipped.",
    ),
    CheckSpec(
        check_id="LIT-01",
        component="litwebreview",
        check_name="answer_comparability",
        description=(
            "Assesses whether retrieved external sources provide a direct, comparable answer "
            "vs. only partially comparable or contextual/non-comparable evidence (tracking "
            "spatial extent, temporal span, metric definition, and methodology mismatches)."
        ),
    ),
    CheckSpec(
        check_id="LIT-02",
        component="litwebreview",
        check_name="source_coverage",
        description=(
            "Breadth and authority diversity of external sources consulted "
            "(journals, arXiv, gov/space agencies, scientific communities, news/web)."
        ),
    ),
    CheckSpec(
        check_id="LIT-03",
        component="litwebreview",
        check_name="quantitative_concordance",
        description=(
            "Numeric comparison of candidate EO answer metrics against published values "
            "or ranges from external literature and authoritative reports, accounting for "
            "comparability limits."
        ),
    ),
    CheckSpec(
        check_id="LIT-04",
        component="litwebreview",
        check_name="qualitative_consensus",
        description=(
            "Alignment of direction, mechanism, and headline conclusions with scientific "
            "literature, official agency reports, and reputable media/community sources, "
            "bounded by source comparability."
        ),
    ),
    CheckSpec(
        check_id="LIT-05",
        component="litwebreview",
        check_name="validation_triangulation",
        description=(
            "Triangulation reconciling external evidence against Steps 1-7 validation "
            "outcomes, caveats, replication findings, and sensitivity bounds."
        ),
    ),
    CheckSpec(
        check_id="LIT-06",
        component="litwebreview",
        check_name="contradiction_flag",
        description=(
            "Material contradiction or major discrepancy between candidate answer and "
            "comparable authoritative external evidence."
        ),
    ),
    CheckSpec(
        check_id="LIT-07",
        component="litwebreview",
        check_name="source_verification",
        description=(
            "URL/DOI validity, deduplication, temporal relevance, and metadata integrity "
            "check on external citations (and custom literature review findings)."
        ),
    ),
    # Non-code component: claims (CLM-00..CLM-04)
    CheckSpec(
        check_id="CLM-00",
        component="claims",
        check_name="skipped",
        description="Claims and physical bounds check step skipped.",
    ),
    CheckSpec(
        check_id="CLM-01",
        component="claims",
        check_name="claim_extraction",
        description="Atomic quantitative and factual claims extracted from the candidate answer.",
    ),
    CheckSpec(
        check_id="CLM-02",
        component="claims",
        check_name="internal_consistency",
        description=(
            "Internal numerical consistency across the answer (conflicting figures for the same "
            "metric, percentage bounds, and part-vs-total consistency)."
        ),
    ),
    CheckSpec(
        check_id="CLM-03",
        component="claims",
        check_name="physical_bounds",
        description=(
            "Deterministic EO physical bounds check (spectral indices, albedo/emissivity, "
            "temperatures, non-negative areas/distances, and plausible calendar years)."
        ),
    ),
    CheckSpec(
        check_id="CLM-04",
        component="claims",
        check_name="scope_completeness",
        description=(
            "Checks whether numeric EO claims state spatial extent, temporal span, or method scope."
        ),
    ),
    # Non-code component: citations (CIT-00..CIT-04)
    CheckSpec(
        check_id="CIT-00",
        component="citations",
        check_name="skipped",
        description="Citation verification step skipped.",
    ),
    CheckSpec(
        check_id="CIT-01",
        component="citations",
        check_name="citation_extraction",
        description="DOIs, arXiv IDs, URLs, and author-year citations extracted from the answer.",
    ),
    CheckSpec(
        check_id="CIT-02",
        component="citations",
        check_name="doi_arxiv_verification",
        description=(
            "Verification of cited DOIs and arXiv IDs against CrossRef, OpenAlex, and arXiv "
            "(or deterministic syntax check in offline mode)."
        ),
    ),
    CheckSpec(
        check_id="CIT-03",
        component="citations",
        check_name="url_verification",
        description="URL format validation and optional live HTTP reachability check.",
    ),
    CheckSpec(
        check_id="CIT-04",
        component="citations",
        check_name="citation_metadata_integrity",
        description=(
            "Metadata integrity check comparing cited publication years/authors against resolved "
            "bibliographic records and flagging malformed or duplicate references."
        ),
    ),
    # Non-code component: entailment (ENT-00..ENT-04)
    CheckSpec(
        check_id="ENT-00",
        component="entailment",
        check_name="skipped",
        description="Claim-to-source entailment step skipped.",
    ),
    CheckSpec(
        check_id="ENT-01",
        component="entailment",
        check_name="claim_support",
        description=(
            "Cited sources genuinely support the specific figures and claims attributed to them."
        ),
    ),
    CheckSpec(
        check_id="ENT-02",
        component="entailment",
        check_name="scope_faithfulness",
        description=(
            "No unacknowledged spatial, temporal, or metric scope drift from cited sources."
        ),
    ),
    CheckSpec(
        check_id="ENT-03",
        component="entailment",
        check_name="misattribution_or_fabrication",
        description=(
            "No misattributed studies, conflated references, or ungrounded claims attached to "
            "real papers."
        ),
    ),
    CheckSpec(
        check_id="ENT-04",
        component="entailment",
        check_name="entailment_assessment",
        description="General or custom claim-to-source entailment finding.",
    ),
    # Non-code component: physics (PHY-00..PHY-04)
    CheckSpec(
        check_id="PHY-00",
        component="physics",
        check_name="skipped",
        description="EO mission and sensor physics check step skipped.",
    ),
    CheckSpec(
        check_id="PHY-01",
        component="physics",
        check_name="mission_temporal_validity",
        description=(
            "Dates associated with EO missions fall within each mission's operational timeframe "
            "(e.g., Sentinel-2 >= 2015, Landsat 9 >= 2021, SRTM = static Feb 2000)."
        ),
    ),
    CheckSpec(
        check_id="PHY-02",
        component="physics",
        check_name="sensor_capability_validity",
        description=(
            "Claimed sensor modalities match mission physics (e.g., no Sentinel-2 thermal LST "
            "band, no Sentinel-1 optical NDVI, no MODIS 10 m imagery)."
        ),
    ),
    CheckSpec(
        check_id="PHY-03",
        component="physics",
        check_name="band_wavelength_resolution",
        description=(
            "Mentioned spectral bands and spatial resolutions align with mission specifications."
        ),
    ),
    CheckSpec(
        check_id="PHY-04",
        component="physics",
        check_name="eo_physics_assessment",
        description="General or host-agent Earth Observation physics assessment finding.",
    ),
    # Non-code component: calibration (CAL-00..CAL-04)
    CheckSpec(
        check_id="CAL-00",
        component="calibration",
        check_name="skipped",
        description="Epistemic calibration check step skipped.",
    ),
    CheckSpec(
        check_id="CAL-01",
        component="calibration",
        check_name="uncertainty_disclosure",
        description=(
            "Discloses uncertainty bounds, method ranges, or approximations where warranted."
        ),
    ),
    CheckSpec(
        check_id="CAL-02",
        component="calibration",
        check_name="scope_caveat_transparency",
        description=(
            "Surfaces comparability mismatches, caveats, and data limitations transparently."
        ),
    ),
    CheckSpec(
        check_id="CAL-03",
        component="calibration",
        check_name="abstention_appropriateness",
        description=(
            "Evaluates honest abstention vs. overconfident guessing under missing or conflicting "
            "evidence."
        ),
    ),
    CheckSpec(
        check_id="CAL-04",
        component="calibration",
        check_name="calibration_assessment",
        description="General or custom epistemic calibration assessment finding.",
    ),
    # Non-code component: tool_trace (TLC-00..TLC-04)
    CheckSpec(
        check_id="TLC-00",
        component="tool_trace",
        check_name="skipped",
        description="Tool trace audit step skipped.",
    ),
    CheckSpec(
        check_id="TLC-01",
        component="tool_trace",
        check_name="tool_selection_adequacy",
        description=(
            "Invoked external/MCP tools match the physical and spatiotemporal domain of the "
            "question."
        ),
    ),
    CheckSpec(
        check_id="TLC-02",
        component="tool_trace",
        check_name="tool_parameter_sanity",
        description=(
            "Tool arguments have valid coordinates, bounding boxes, and chronological date "
            "intervals."
        ),
    ),
    CheckSpec(
        check_id="TLC-03",
        component="tool_trace",
        check_name="tool_output_faithfulness",
        description=(
            "Numbers and conclusions in the final narrative reconcile accurately with returned "
            "tool payloads."
        ),
    ),
    CheckSpec(
        check_id="TLC-04",
        component="tool_trace",
        check_name="silent_failure_masking",
        description=(
            "Flags errored, timed-out, or empty tool outputs masked by unhedged fabricated "
            "answers."
        ),
    ),
    # Optional cross-check component: oracle (ORC-00..ORC-03)
    CheckSpec(
        check_id="ORC-00",
        component="oracle",
        check_name="skipped",
        description="Independent GEE computational oracle cross-check skipped.",
    ),
    CheckSpec(
        check_id="ORC-01",
        component="oracle",
        check_name="computability_assessment",
        description=(
            "Assessment of whether the EO question can be empirically cross-checked via satellite "
            "data."
        ),
    ),
    CheckSpec(
        check_id="ORC-02",
        component="oracle",
        check_name="oracle_execution",
        description=(
            "Independent GEE oracle execution completed and returned structured <RESULT> outputs."
        ),
    ),
    CheckSpec(
        check_id="ORC-03",
        component="oracle",
        check_name="oracle_concordance",
        description=(
            "Unit-normalized numerical concordance between the non-code candidate answer and the "
            "independent GEE satellite measurement."
        ),
    ),
)

CHECK_CATALOG: dict[str, CheckSpec] = {spec.check_id: spec for spec in _CHECK_SPECS}

_BY_COMPONENT_AND_NAME: dict[tuple[str, str], str] = {
    ("integrity", "skipped"): "INT-00",
    ("integrity", "non_empty"): "INT-01",
    ("integrity", "acyclicity"): "INT-02",
    ("integrity", "connectivity"): "INT-03",
    ("integrity", "orphan_nodes"): "INT-04",
    ("integrity", "dataset_roots"): "INT-05",
    ("integrity", "has_leaves"): "INT-06",
    ("integrity", "type_mismatch"): "INT-07",
    ("integrity", "abstract_leakage"): "INT-08",
    ("sanity", "skipped"): "SAN-00",
    ("sanity", "scope_check"): "SAN-01",
    ("sanity", "extraction"): "SAN-02",
    ("sanity", "dataset_exists"): "SAN-03",
    ("sanity", "bands_valid"): "SAN-04",
    ("sanity", "imagery_available"): "SAN-05",
    ("compatibility", "skipped"): "CMP-00",
    ("compatibility", "dataset_appropriateness"): "CMP-01",
    ("compatibility", "operation_ordering"): "CMP-02",
    ("compatibility", "missing_steps"): "CMP-03",
    ("compatibility", "domain_concerns"): "CMP-04",
    ("compatibility", "llm_assessment"): "CMP-05",
    ("formulas", "skipped"): "FRM-00",
    ("formulas", "index_known"): "FRM-01",
    ("formulas", "no_indices"): "FRM-01",
    ("formulas", "index_unknown"): "FRM-02",
    ("formulas", "formula_bands"): "FRM-03",
    ("formulas", "unit_conversion"): "FRM-04",
    ("formulas", "calculation_replication"): "MTH-01",
    ("formulas", "operation_appropriateness"): "MTH-02",
    ("maths", "calculation_replication"): "MTH-01",
    ("maths", "operation_appropriateness"): "MTH-02",
    ("replication", "skipped"): "REP-00",
    ("replication", "agent_execution"): "REP-01",
    ("replication", "result_extraction"): "REP-07",
    ("replication", "ground_truth"): "REP-08",
    ("replication", "ground_truth_step"): "REP-08",
    ("replication", "final_answer"): "REP-09",
    ("replication", "candidate_replication_match"): "REP-10",
    ("factuality", "skipped"): "FAC-00",
    ("factuality", "code_inspection"): "FAC-01",
    ("factuality", "weak_points"): "FAC-02",
    ("factuality", "llm_inspection"): "FAC-03",
    ("sensitivity", "skipped"): "SEN-00",
    ("sensitivity", "baseline"): "SEN-01",
    ("sensitivity", "temporal_shift_perturbation"): "SEN-02",
    ("sensitivity", "spatial_shift_perturbation"): "SEN-03",
    ("sensitivity", "threshold_variation_perturbation"): "SEN-04",
    ("sensitivity", "dataset_substitution_perturbation"): "SEN-05",
    ("sensitivity", "bounds_check"): "SEN-06",
    ("sensitivity", "variance_check"): "SEN-07",
    ("sensitivity", "convergence_check"): "SEN-08",
    ("sensitivity", "no_results"): "SEN-09",
    ("litwebreview", "skipped"): "LIT-00",
    ("litwebreview", "answer_comparability"): "LIT-01",
    ("litwebreview", "source_coverage"): "LIT-02",
    ("litwebreview", "quantitative_concordance"): "LIT-03",
    ("litwebreview", "qualitative_consensus"): "LIT-04",
    ("litwebreview", "validation_triangulation"): "LIT-05",
    ("litwebreview", "contradiction_flag"): "LIT-06",
    ("litwebreview", "source_verification"): "LIT-07",
    ("claims", "skipped"): "CLM-00",
    ("claims", "claim_extraction"): "CLM-01",
    ("claims", "internal_consistency"): "CLM-02",
    ("claims", "physical_bounds"): "CLM-03",
    ("claims", "scope_completeness"): "CLM-04",
    ("citations", "skipped"): "CIT-00",
    ("citations", "citation_extraction"): "CIT-01",
    ("citations", "doi_arxiv_verification"): "CIT-02",
    ("citations", "url_verification"): "CIT-03",
    ("citations", "citation_metadata_integrity"): "CIT-04",
    ("entailment", "skipped"): "ENT-00",
    ("entailment", "claim_support"): "ENT-01",
    ("entailment", "scope_faithfulness"): "ENT-02",
    ("entailment", "misattribution_or_fabrication"): "ENT-03",
    ("entailment", "entailment_assessment"): "ENT-04",
    ("physics", "skipped"): "PHY-00",
    ("physics", "mission_temporal_validity"): "PHY-01",
    ("physics", "sensor_capability_validity"): "PHY-02",
    ("physics", "band_wavelength_resolution"): "PHY-03",
    ("physics", "eo_physics_assessment"): "PHY-04",
    ("calibration", "skipped"): "CAL-00",
    ("calibration", "uncertainty_disclosure"): "CAL-01",
    ("calibration", "scope_caveat_transparency"): "CAL-02",
    ("calibration", "abstention_appropriateness"): "CAL-03",
    ("calibration", "calibration_assessment"): "CAL-04",
    ("tool_trace", "skipped"): "TLC-00",
    ("tool_trace", "tool_selection_adequacy"): "TLC-01",
    ("tool_trace", "tool_parameter_sanity"): "TLC-02",
    ("tool_trace", "tool_output_faithfulness"): "TLC-03",
    ("tool_trace", "silent_failure_masking"): "TLC-04",
    ("oracle", "skipped"): "ORC-00",
    ("oracle", "computability_assessment"): "ORC-01",
    ("oracle", "oracle_execution"): "ORC-02",
    ("oracle", "oracle_concordance"): "ORC-03",
}

_COMPONENT_FALLBACKS: dict[str, str] = {
    "compatibility": "CMP-05",
    "factuality": "FAC-03",
    "sensitivity": "SEN-10",
    "litwebreview": "LIT-07",
    "claims": "CLM-04",
    "citations": "CIT-04",
    "entailment": "ENT-04",
    "physics": "PHY-04",
    "calibration": "CAL-04",
    "tool_trace": "TLC-03",
    "oracle": "ORC-03",
}


def get_check_spec(check_id: str) -> CheckSpec | None:
    """Look up a ``CheckSpec`` by canonical check ID (case-insensitive)."""
    return CHECK_CATALOG.get(check_id.strip().upper())


def list_checks(component: str | None = None) -> list[CheckSpec]:
    """List canonical ``CheckSpec`` definitions, optionally filtered by component name."""
    if component is None:
        return list(_CHECK_SPECS)
    norm = component.strip().lower()
    return [spec for spec in _CHECK_SPECS if spec.component == norm]


def resolve_check_id(
    component: str,
    check_name: str,
    *,
    explicit_id: str | None = None,
) -> str:
    """Resolve the canonical ``XXX-NN`` check ID for ``(component, check_name)``."""
    if explicit_id is not None and explicit_id.strip():
        candidate = explicit_id.strip().upper()
        if CHECK_ID_PATTERN.match(candidate):
            return candidate

    comp = component.strip().lower()
    name = check_name.strip().lower()

    direct = _BY_COMPONENT_AND_NAME.get((comp, name))
    if direct is not None:
        return direct

    if comp == "sensitivity" and name.endswith("_perturbation"):
        return "SEN-10"

    if name == "skipped":
        prefix = COMPONENT_PREFIXES.get(comp, "VAL")
        return f"{prefix}-00"

    fallback = _COMPONENT_FALLBACKS.get(comp)
    if fallback is not None:
        return fallback

    prefix = COMPONENT_PREFIXES.get(comp, "VAL")
    return f"{prefix}-00"
