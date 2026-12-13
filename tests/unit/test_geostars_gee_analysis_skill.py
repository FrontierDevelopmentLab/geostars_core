"""Unit tests for the containerized skills/geostars-gee-analysis skill (no live GEE creds)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest

from geostars_core.installer import ComponentKind, load_container_manifest
from geostars_core.pipelines import ExecutionContext
from geostars_core.skills import validate_skill_dir

# Make skill package importable for unit tests
_SKILL_SRC = Path(__file__).resolve().parents[2] / "skills" / "geostars-gee-analysis" / "src"
if str(_SKILL_SRC) not in sys.path:
    sys.path.insert(0, str(_SKILL_SRC))

from geostars_gee_analysis import (  # noqa: E402
    analysis_ops,
    catalogue,
    dag,
    executor,
    records,
    sensitivity,
)
from geostars_gee_analysis.auth import (  # noqa: E402
    GEEAuthConfig,
    initialize_gee,
    reset_gee_init_state,
)
from geostars_gee_analysis.models import (  # noqa: E402
    ComputeIndexParams,
    DateRange,
    MaskByRasterParams,
    MultiPeriodParams,
    ThresholdAreaParams,
    ZonalStatsParams,
)


# ---------------------------------------------------------------------------
# Lightweight fake Earth Engine module for testing lazy DAG node pipelines
# ---------------------------------------------------------------------------
class _FakeValue:
    def __init__(self, value: Any) -> None:
        self._value = value

    def getInfo(self) -> Any:
        return self._value


class _FakeDict:
    def __init__(self, data: dict[str, Any]) -> None:
        self._data = data

    def get(self, key: str) -> _FakeValue:
        return _FakeValue(self._data.get(key))

    def getInfo(self) -> dict[str, Any]:
        return dict(self._data)


class _FakeGeometry:
    def __init__(self, kind: str, payload: Any) -> None:
        self.kind = kind
        self.payload = payload

    def buffer(self, dist: int) -> _FakeGeometry:
        return _FakeGeometry("buffer", (self.payload, dist))

    def area(self, maxError: int = 1) -> _FakeValue:
        return _FakeValue(2_000_000.0)

    def bounds(self) -> _FakeValue:
        return _FakeValue({"coordinates": [[[-1.0, -1.0], [1.0, -1.0], [1.0, 1.0], [-1.0, 1.0]]]})


class _FakeImage:
    def __init__(self, name: str = "img") -> None:
        self.name = name

    def normalizedDifference(self, bands: list[str]) -> _FakeImage:
        return _FakeImage(f"nd({','.join(bands)})")

    def expression(self, formula: str, band_map: dict[str, Any]) -> _FakeImage:
        return _FakeImage(f"expr({formula})")

    def rename(self, name: str) -> _FakeImage:
        return _FakeImage(name)

    def select(self, bands: Any) -> _FakeImage:
        return _FakeImage(f"{self.name}.sel({bands})")

    def bandNames(self) -> _FakeValue:
        return _FakeValue(["B2", "B3", "B4", "B8"])

    def updateMask(self, mask: Any) -> _FakeImage:
        return _FakeImage(f"{self.name}.masked")

    def And(self, other: Any) -> _FakeImage:
        return _FakeImage("mask_and")

    def gte(self, val: float) -> _FakeImage:
        return _FakeImage(f"gte({val})")

    def gt(self, val: float) -> _FakeImage:
        return _FakeImage(f"gt({val})")

    def lte(self, val: float) -> _FakeImage:
        return _FakeImage(f"lte({val})")

    def lt(self, val: float) -> _FakeImage:
        return _FakeImage(f"lt({val})")

    def eq(self, val: float) -> _FakeImage:
        return _FakeImage(f"eq({val})")

    def reduceRegion(self, **kwargs: Any) -> _FakeDict:
        if self.name.startswith("pixelArea"):
            return _FakeDict({"area": 500_000.0})
        return _FakeDict({f"{self.name}_mean": 0.42})

    def getDownloadURL(self, params: dict[str, Any]) -> str:
        return f"https://example.test/download/{self.name}.tif"


class _FakeCollection:
    def __init__(self, dataset: str, count: int = 3) -> None:
        self.dataset = dataset
        self._count = count

    def filterDate(self, start: str, end: str) -> _FakeCollection:
        return self

    def filterBounds(self, region: Any) -> _FakeCollection:
        return self

    def filter(self, flt: Any) -> _FakeCollection:
        return self

    def select(self, bands: Any) -> _FakeCollection:
        return self

    def map(self, fn: Any) -> _FakeCollection:
        fn(_FakeImage("item"))
        return self

    def size(self) -> _FakeValue:
        return _FakeValue(self._count)

    def median(self) -> _FakeImage:
        return _FakeImage("median")


class _FakeReducer:
    def __init__(self, name: str) -> None:
        self.name = name

    def combine(self, other: _FakeReducer, sharedInputs: bool = True) -> _FakeReducer:
        return _FakeReducer(f"{self.name}+{other.name}")


class _FakeEE:
    def __init__(self, count: int = 3) -> None:
        self._count = count
        self.init_calls: list[tuple[Any, Any]] = []

    class Geometry:
        @staticmethod
        def Point(coords: list[Any]) -> _FakeGeometry:
            return _FakeGeometry("Point", coords)

        @staticmethod
        def Polygon(coords: list[Any]) -> _FakeGeometry:
            return _FakeGeometry("Polygon", coords)

        def __new__(cls, geojson: dict[str, Any]) -> _FakeGeometry:  # type: ignore[misc]
            return _FakeGeometry("GeoJSON", geojson)

    class Filter:
        @staticmethod
        def lt(prop: str, val: float) -> tuple[str, str, float]:
            return ("lt", prop, val)

    class Reducer:
        @staticmethod
        def mean() -> _FakeReducer:
            return _FakeReducer("mean")

        @staticmethod
        def median() -> _FakeReducer:
            return _FakeReducer("median")

        @staticmethod
        def min() -> _FakeReducer:
            return _FakeReducer("min")

        @staticmethod
        def max() -> _FakeReducer:
            return _FakeReducer("max")

        @staticmethod
        def stdDev() -> _FakeReducer:
            return _FakeReducer("stdDev")

        @staticmethod
        def sum() -> _FakeReducer:
            return _FakeReducer("sum")

        @staticmethod
        def count() -> _FakeReducer:
            return _FakeReducer("count")

    class Image:
        def __new__(cls, dataset: str) -> _FakeImage:  # type: ignore[misc]
            return _FakeImage(dataset)

        @staticmethod
        def constant(val: int) -> _FakeImage:
            return _FakeImage(f"const({val})")

        @staticmethod
        def pixelArea() -> _FakeImage:
            return _FakeImage("pixelArea")

    def ImageCollection(self, dataset: str) -> _FakeCollection:
        return _FakeCollection(dataset, count=self._count)

    def ServiceAccountCredentials(self, email: str, key_path: str) -> dict[str, str]:
        return {"email": email, "key_path": key_path}

    def Initialize(self, credentials: Any = None, project: str | None = None) -> None:
        self.init_calls.append((credentials, project))


class _FakeBackend:
    def __init__(self, ee: _FakeEE) -> None:
        self.ee = ee

    def setup(self, context: ExecutionContext) -> None:
        context.set_resource("ee", self.ee)
        context.set_resource("gee_project", "fake-proj")

    def teardown(self, context: ExecutionContext) -> None:
        return None


# ---------------------------------------------------------------------------
# Skill packaging, manifest, and zero-LLM-dependency invariant tests
# ---------------------------------------------------------------------------
def test_geostars_gee_analysis_skill_passes_agentskills_and_manifest_and_has_no_llm_keys(
    repo_root: Path,
) -> None:
    skill_dir = repo_root / "skills" / "geostars-gee-analysis"
    skill = validate_skill_dir(skill_dir)
    assert skill.frontmatter.name == "geostars-gee-analysis"

    manifest = load_container_manifest(skill_dir, expected_kind=ComponentKind.SKILL)
    assert manifest.name == "geostars-gee-analysis"
    assert "gee" in manifest.commands
    assert "GOOGLE_APPLICATION_CREDENTIALS" in manifest.env_file_mounts
    mount_hosts = {m.host_path for m in manifest.mounts if m.optional and m.read_only}
    assert "~/.config/earthengine" in mount_hosts
    assert "~/.config/gcloud" in mount_hosts

    forbidden = ("GEMINI_API_KEY", "VERTEXAI_PROJECT", "VERTEXAI_LOCATION", "google-genai")
    for path in skill_dir.rglob("*"):
        if path.is_file() and "__pycache__" not in path.parts:
            text = path.read_text(encoding="utf-8")
            for token in forbidden:
                assert token not in text, f"Forbidden LLM dependency {token!r} found in {path}"


# ---------------------------------------------------------------------------
# Auth fallback tests
# ---------------------------------------------------------------------------
def test_initialize_gee_fallback_chain(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    reset_gee_init_state()
    fake_ee = _FakeEE()
    key_file = tmp_path / "sa.json"
    key_file.write_text(
        json.dumps({"client_email": "bot@proj.iam.gserviceaccount.com", "project_id": "p-key"}),
        encoding="utf-8",
    )

    # Level 1: explicit key file
    proj = initialize_gee(GEEAuthConfig(key_path=key_file), force=True, ee_module=fake_ee)
    assert proj == "p-key"
    assert fake_ee.init_calls[-1][1] == "p-key"

    # Level 2: environment variable key file
    monkeypatch.setenv("GOOGLE_APPLICATION_CREDENTIALS", str(key_file))
    monkeypatch.delenv("GEE_PROJECT", raising=False)
    monkeypatch.delenv("EARTHENGINE_PROJECT", raising=False)
    proj2 = initialize_gee(force=True, ee_module=fake_ee)
    assert proj2 == "p-key"

    # Level 3: default credentials with EARTHENGINE_PROJECT
    monkeypatch.delenv("GOOGLE_APPLICATION_CREDENTIALS", raising=False)
    monkeypatch.delenv("GEE_PRIVATE_KEY_PATH", raising=False)
    monkeypatch.setenv("EARTHENGINE_PROJECT", "p-default")
    proj3 = initialize_gee(force=True, ee_module=fake_ee)
    assert proj3 == "p-default"
    assert fake_ee.init_calls[-1] == (None, "p-default")

    # Level 2 with authorized_user ADC JSON reads quota_project_id without ServiceAccountCredentials
    adc_file = tmp_path / "adc.json"
    adc_file.write_text(
        json.dumps(
            {
                "type": "authorized_user",
                "client_id": "cid",
                "client_secret": "csec",
                "refresh_token": "tok",
                "quota_project_id": "p-adc-quota",
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.delenv("EARTHENGINE_PROJECT", raising=False)
    monkeypatch.setenv("GOOGLE_APPLICATION_CREDENTIALS", str(adc_file))
    proj4 = initialize_gee(force=True, ee_module=fake_ee)
    assert proj4 == "p-adc-quota"
    assert fake_ee.init_calls[-1] == (None, "p-adc-quota")

    # Level 3: ~/.config/earthengine/credentials["project"] wins over gcloud ADC quota_project_id
    monkeypatch.delenv("GOOGLE_APPLICATION_CREDENTIALS", raising=False)
    monkeypatch.delenv("GEE_PROJECT", raising=False)
    monkeypatch.delenv("EARTHENGINE_PROJECT", raising=False)
    fake_home = tmp_path / "fake_home"
    ee_dir = fake_home / ".config" / "earthengine"
    gcloud_dir = fake_home / ".config" / "gcloud"
    ee_dir.mkdir(parents=True)
    gcloud_dir.mkdir(parents=True)
    ee_cred = ee_dir / "credentials"
    ee_cred.write_text(
        json.dumps({"refresh_token": "tok-ee", "project": "480102689817"}),
        encoding="utf-8",
    )
    (gcloud_dir / "application_default_credentials.json").write_text(
        json.dumps({"type": "authorized_user", "quota_project_id": "p-other-gcloud"}),
        encoding="utf-8",
    )
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: fake_home))

    proj5 = initialize_gee(force=True, ee_module=fake_ee)
    assert proj5 == "480102689817"
    assert fake_ee.init_calls[-1] == (None, "480102689817")

    # Level 3 fallback when EE credentials file lacks project -> gcloud ADC quota_project_id
    ee_cred.write_text(json.dumps({"refresh_token": "tok-no-proj"}), encoding="utf-8")
    proj6 = initialize_gee(force=True, ee_module=fake_ee)
    assert proj6 == "p-other-gcloud"
    assert fake_ee.init_calls[-1] == (None, "p-other-gcloud")
    reset_gee_init_state()


# ---------------------------------------------------------------------------
# Parametric analyses via SyncInProcessDAGRunner
# ---------------------------------------------------------------------------
def test_parametric_analyses_via_dag_runner() -> None:
    backend = _FakeBackend(_FakeEE(count=4))

    idx_res = analysis_ops.compute_index(
        ComputeIndexParams(
            latitude=46.8,
            longitude=7.8,
            start_date="2023-01-01",
            end_date="2023-12-31",
            index_name="NDVI",
            download=True,
        ),
        backend=backend,
    )
    assert idx_res["index"] == "NDVI"
    assert idx_res["image_count_in_collection"] == 4
    assert idx_res["download_url"].endswith("NDVI.tif")

    zs_res = analysis_ops.zonal_statistics(
        ZonalStatsParams(
            bounding_box=[-1.0, -1.0, 1.0, 1.0],
            start_date="2023-01-01",
            end_date="2023-12-31",
            bands="B4,B8",
        ),
        backend=backend,
    )
    assert zs_res["region_area_m2"] == pytest.approx(2_000_000.0)

    mask_res = analysis_ops.mask_by_raster(
        MaskByRasterParams(
            latitude=46.8,
            longitude=7.8,
            start_date="2023-01-01",
            end_date="2023-12-31",
            mask_dataset="USGS/SRTMGL1_003",
            mask_band="elevation",
            mask_min=500.0,
            index_name="NDVI",
        ),
        backend=backend,
    )
    assert mask_res["mask_range"] == {"min": 500.0}

    area_res = analysis_ops.threshold_area(
        ThresholdAreaParams(
            latitude=46.8,
            longitude=7.8,
            start_date="2023-01-01",
            end_date="2023-12-31",
            index_name="NDVI",
            threshold=0.3,
            operator="gte",
        ),
        backend=backend,
    )
    assert area_res["area_km2"] == pytest.approx(0.5)
    assert area_res["fraction"] == pytest.approx(0.25)

    mp_res = analysis_ops.multi_period_analysis(
        MultiPeriodParams(
            latitude=46.8,
            longitude=7.8,
            periods=[
                DateRange(label="before", start_date="2022-01-01", end_date="2022-12-31"),
                DateRange(label="after", start_date="2023-01-01", end_date="2023-12-31"),
            ],
            analysis="threshold_area",
            index_name="NDVI",
            threshold=0.3,
        ),
        backend=backend,
    )
    assert mp_res["period_count"] == 2
    assert [r["label"] for r in mp_res["results"]] == ["before", "after"]


# ---------------------------------------------------------------------------
# Script check, execution, XML parsing, and HTML map export
# ---------------------------------------------------------------------------
def test_check_and_execute_gee_script_and_map_export(tmp_path: Path) -> None:
    bad_code = "import ee\ndef gee_main():\n    ee.Initialize(project='x')\n    return '', None\n"
    chk_bad = executor.check_gee_script(bad_code)
    assert chk_bad.valid is False
    assert any("ee.Initialize" in err for err in chk_bad.errors)

    good_code = """
class _DummyMap:
    def to_html(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            f.write("<html><body>map</body></html>")

def gee_main(factor: float = 2.0):
    val = 10.0 * factor
    xml = f'''<RESULT>
      <VARIABLE_NAME>flooded_area</VARIABLE_NAME>
      <VALUE>{val}</VALUE>
      <UNITS>km^2</UNITS>
    </RESULT>'''
    return xml, _DummyMap()
"""
    chk_good = executor.check_gee_script(good_code)
    assert chk_good.valid is True
    assert chk_good.gee_main_params == ["factor"]

    map_path = tmp_path / "out.html"
    exec_res = executor.execute_gee_python(
        good_code,
        params={"factor": 3.5},
        save_map_path=map_path,
        strict_results=True,
        init_gee=False,
    )
    assert exec_res.status == "ok"
    assert len(exec_res.parsed_results) == 1
    assert exec_res.parsed_results[0].variable_name == "flooded_area"
    assert exec_res.parsed_results[0].value == pytest.approx(35.0)
    assert map_path.is_file()


# ---------------------------------------------------------------------------
# Sensitivity sampling, AST rewriting, sweep, and plotting (zero LLM calls)
# ---------------------------------------------------------------------------
def test_sensitivity_kwarg_and_ast_sweep_generates_artifacts(tmp_path: Path) -> None:
    pts = sensitivity.distribute_points(0.0, 100.0, 20.0, 3)
    assert len(pts) == 3
    assert all(0.0 < p < 100.0 for p in pts)

    script_with_both = """
def gee_main(cloud_pct: float = 20.0):
    ndvi_cutoff: float = 0.30
    area = 100.0 - cloud_pct * 0.5 - ndvi_cutoff * 50.0
    xml = (
        "<RESULT>"
        "<VARIABLE_NAME>forest_area</VARIABLE_NAME>"
        f"<VALUE>{area:.4f}</VALUE>"
        "<UNITS>km^2</UNITS>"
        "</RESULT>"
    )
    return xml, None
"""
    rewritten, count = sensitivity.rewrite_numeric_assignment(script_with_both, "ndvi_cutoff", 0.55)
    assert count == 1
    assert "0.55" in rewritten

    spec = sensitivity.SensitivitySpec.model_validate(
        {
            "variables": [
                {
                    "name": "cloud_pct",
                    "value": 20.0,
                    "type": "float",
                    "value_range": [0.0, 60.0],
                    "explanation": "Cloud percentage threshold",
                    "estimated_impact": "HIGH",
                },
                {
                    "name": "ndvi_cutoff",
                    "value": 0.30,
                    "type": "float",
                    "value_range": [0.1, 0.7],
                    "explanation": "Vegetation NDVI cutoff",
                    "estimated_impact": "MEDIUM",
                },
            ],
            "output_meanings": {"forest_area": "Estimated forested area."},
        }
    )

    out_dir = tmp_path / "sens_out"
    summary = sensitivity.run_sensitivity_sweep(
        script_with_both,
        spec,
        output_dir=out_dir,
        n_samples=2,
        question="Estimate forest area.",
        init_gee=False,
    )
    assert summary["errors"] == []
    assert "forest_area" in summary["sensitivity"]
    assert len(summary["sensitivity"]["forest_area"]["cloud_pct"]["samples"]) == 3
    assert len(summary["sensitivity"]["forest_area"]["ndvi_cutoff"]["samples"]) == 3
    assert (out_dir / "sensitivity_results.json").is_file()
    assert (out_dir / "sensitivity_report.md").is_file()
    png_bytes = (out_dir / "sensitivity_plot.png").read_bytes()
    assert png_bytes.startswith(b"\x89PNG\r\n\x1a\n")


# ---------------------------------------------------------------------------
# DAG STAC check, Markdown metadata extraction, and QuestionRecord persistence
# ---------------------------------------------------------------------------
def test_dag_dataset_check_catalogue_parser_and_records(tmp_path: Path) -> None:
    mermaid_text = (
        'flowchart TD\n'
        '  A["Load MODIS/061/MOD13A3"] --> B["Load FAKE/MISSING/DS"]\n'
    )
    dag_res = dag.validate_dag(
        mermaid_text,
        check_abstract=True,
        check_datasets=True,
        stac_fetcher=lambda ds: {"id": ds, "title": "MODIS NDVI"} if "MODIS" in ds else None,
    )
    assert dag_res["valid"] is True
    assert dag_res["dataset_checks"]["MODIS/061/MOD13A3"]["found_in_stac"] is True
    assert dag_res["dataset_checks"]["FAKE/MISSING/DS"]["found_in_stac"] is False

    md = (
        "# Dataset\n\n## Page summary\n"
        "Dataset Availability : 2020-01-01\u20132024-12-31\n\n"
        "\nCadence : 5 days\n\n"
        "## Bands\n**Pixel Size** 10 meters **Bands**\n"
    )
    extracted = catalogue.extract_dataset_metadata_from_markdown(md)
    assert extracted["pixel_size"] == "10 meters"
    assert extracted["availability_start_date"] == "2020-01-01"
    assert extracted["availability_end_date"] == "2024-12-31"
    assert extracted["cadence"] == "5 days"

    rec_path = tmp_path / "q0001.json"
    rec = records.init_record(rec_path, "What is the mean NDVI?")
    assert rec.python_code_status == "not_run"
    updated = records.update_record(
        rec_path,
        {"abstract_graph": mermaid_text, "python_code_status": "success"},
    )
    assert updated.python_code_status == "success"
    assert records.load_record(rec_path).abstract_graph == mermaid_text
