"""FastAPI TestClient tests for the Web UI Video Evaluator endpoints."""
from __future__ import annotations

import pathlib
import sys
from unittest.mock import patch

from fastapi.testclient import TestClient

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
WEB_UI_DIR = REPO_ROOT / "web_ui"
if str(WEB_UI_DIR) not in sys.path:
    sys.path.insert(0, str(WEB_UI_DIR))

import app as web_app  # noqa: E402

client = TestClient(web_app.app)


def test_list_eval_runs_endpoint() -> None:
    fake_runs = [
        {
            "run_id": "run-123",
            "source_app": "shuden_stories",
            "video_gcs_uri": "gs://shuden-stories-media/output/ep1/shot01.mp4",
            "mode": "take",
            "verdict": "PASS",
            "overall_score_0_10": 8.9,
            "confidence": 0.91,
        }
    ]
    with patch.object(web_app, "list_eval_runs", return_value=fake_runs):
        res = client.get("/api/eval/runs?limit=10")
        assert res.status_code == 200
        body = res.json()
        assert len(body["runs"]) == 1
        assert body["runs"][0]["run_id"] == "run-123"


def test_get_eval_run_detail_404_and_200() -> None:
    with patch.object(web_app, "get_eval_run_detail", return_value=None):
        res = client.get("/api/eval/runs/missing-id")
        assert res.status_code == 404

    fake_detail = {
        "run": {"run_id": "run-123", "verdict": "RETRY", "overall_score_0_10": 6.4},
        "video_signed_url": "https://storage.googleapis.com/signed-video",
        "evidence_signed_urls": {"contact_sheet": "https://storage.googleapis.com/signed-sheet"},
        "issues": [{"issue_id": "i1", "start_s": 2.0, "end_s": 3.0, "severity": "high", "title": "Lip drift"}],
    }
    with patch.object(web_app, "get_eval_run_detail", return_value=fake_detail):
        res = client.get("/api/eval/runs/run-123")
        assert res.status_code == 200
        assert res.json()["issues"][0]["title"] == "Lip drift"


def test_submit_eval_run_endpoint() -> None:
    fake_report = {
        "run_id": "run-999",
        "verdict": "PASS",
        "overall_score_0_10": 8.6,
        "confidence": 0.87,
    }
    with patch.object(web_app, "submit_video_eval", return_value=fake_report) as mock_sub:
        res = client.post(
            "/api/eval/run",
            json={
                "video_gcs_uri": "gs://shuden-stories-media/output/ep1/shot01.mp4",
                "mode": "take",
                "viewer_runs": 0,
            },
        )
        assert res.status_code == 200
        assert res.json()["report"]["run_id"] == "run-999"
        mock_sub.assert_called_once()


def test_public_readonly_blocks_posts_and_allows_owner_cookie(monkeypatch) -> None:
    import auth as web_auth

    monkeypatch.setenv("PUBLIC_READ_ONLY", "true")
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_ID", "test-client.apps.googleusercontent.com")

    # 1. Public visitor: GET /api/auth/status shows read-only, POSTs return 401
    st = client.get("/api/auth/status")
    assert st.status_code == 200
    assert st.json()["is_admin"] is False
    assert st.json()["public_mode"] is True

    for path, body in (
        ("/api/eval/run", {"video_gcs_uri": "gs://shuden-stories-media/a.mp4", "mode": "take"}),
        ("/api/production/run/stream", {"episode_json": "episodes/ep1.json"}),
        ("/api/ideation/season-pitch", {"concept": "A quiet train romance in Kyoto"}),
    ):
        r = client.post(path, json=body)
        assert r.status_code == 401, f"Expected 401 for public POST {path}, got {r.status_code}"

    # 2. Non-owner Google account -> 403 Forbidden
    with patch.object(
        web_auth.id_token,
        "verify_oauth2_token",
        return_value={"email": "stranger@gmail.com", "email_verified": True, "name": "Stranger"},
    ):
        r_bad = client.post("/api/auth/google", json={"credential": "x" * 30})
        assert r_bad.status_code == 403

    # 3. Allowlisted owner email -> sets HttpOnly session cookie & unlocks admin status
    for owner_email in ("zhenyang.bai@gmail.com", "admin@zhenyangbai.altostrat.com"):
        with patch.object(
            web_auth.id_token,
            "verify_oauth2_token",
            return_value={"email": owner_email, "email_verified": True, "name": "Owner"},
        ):
            r_ok = client.post("/api/auth/google", json={"credential": "y" * 30})
            assert r_ok.status_code == 200
            assert r_ok.json()["is_admin"] is True
            assert r_ok.json()["email"] == owner_email
            st_admin = client.get("/api/auth/status")
            assert st_admin.json()["is_admin"] is True
            client.post("/api/auth/logout")


def test_assets_endpoints_and_validation() -> None:
    fake_scopes = {
        "seasons": [{"season_id": "s6", "season_number": 6, "title": "The Tram", "status": "in_production"}],
        "episodes": [{"episode_id": "s6e01", "season_id": "s6", "episode_number": 1, "title": "The Ding Ding"}],
        "bucket": "shuden-stories-media",
        "dataset": "shuden-stories.shuden_stories",
    }
    with patch.object(web_app, "list_asset_scopes", return_value=fake_scopes):
        res = client.get("/api/assets/scopes")
        assert res.status_code == 200
        assert res.json()["seasons"][0]["season_id"] == "s6"

    # Missing both season_id and episode_id -> 400
    assert client.get("/api/assets").status_code == 400

    fake_snapshot = {
        "scope": {"type": "season", "season_id": "s6", "episode_id": None},
        "summary": {"gcs_count": 1, "gcs_total_bytes": 1024, "bq_total_rows": 2, "category_counts": {"ideation": 1}},
        "gcs_assets": [
            {
                "gcs_uri": "gs://shuden-stories-media/ideation/s6/bg.png",
                "blob_path": "ideation/s6/bg.png",
                "name": "bg.png",
                "category": "ideation",
                "media_type": "image",
                "size_bytes": 1024,
            }
        ],
        "bq_tables": [{"table": "episodes", "key_columns": ["episode_id"], "count": 2, "rows": []}],
    }
    with patch.object(web_app, "list_scoped_assets", return_value=fake_snapshot):
        res = client.get("/api/assets?season_id=s6")
        assert res.status_code == 200
        assert res.json()["summary"]["gcs_count"] == 1

    # Delete endpoint rejects empty payload
    assert client.post("/api/assets/delete", json={}).status_code == 400

    with patch.object(
        web_app,
        "delete_assets",
        return_value={"deleted_gcs_count": 1, "deleted_gcs": ["gs://shuden-stories-media/ideation/s6/bg.png"], "deleted_bq": [], "errors": []},
    ) as mock_del:
        res = client.post(
            "/api/assets/delete",
            json={"gcs_uris": ["gs://shuden-stories-media/ideation/s6/bg.png"], "clean_bq_refs": True},
        )
        assert res.status_code == 200
        assert res.json()["deleted_gcs_count"] == 1
        mock_del.assert_called_once()

    # Purge endpoint passes through ValueError as 400 (mismatched confirm_text)
    with patch.object(web_app, "purge_scoped_assets", side_effect=ValueError("Confirmation text must exactly match 's6'.")):
        res = client.post(
            "/api/assets/purge",
            json={"season_id": "s6", "target": "ideation_only", "confirm_text": "wrong"},
        )
        assert res.status_code == 400


def test_public_readonly_blocks_all_asset_endpoints(monkeypatch) -> None:
    monkeypatch.setenv("PUBLIC_READ_ONLY", "true")
    assert client.get("/api/assets/scopes").status_code == 401
    assert client.get("/api/assets?season_id=s6").status_code == 401
    assert client.post("/api/assets/delete", json={"gcs_uris": ["gs://shuden-stories-media/ideation/s6/bg.png"]}).status_code == 401
    assert client.post("/api/assets/purge", json={"season_id": "s6", "target": "ideation_only", "confirm_text": "s6"}).status_code == 401


def test_season_playlist_metadata_and_endpoints(monkeypatch) -> None:
    import ideation as ideation_mod
    import youtube_publisher as yp

    meta = yp.build_season_playlist_metadata(
        {
            "season_id": "s6",
            "season_number": 6,
            "title": "The Tram",
            "title_ja": "路面電車",
            "theme": "Far from Tokyo, two Japanese expats keep crossing paths on Hong Kong's late-night double-decker trams and rain-soaked streets.",
            "episode_count": 10,
        }
    )
    assert meta["playlist_title"] == "The Tram (路面電車) — Season 6"
    assert meta["playlist_description"] == (
        "Far from Tokyo, two Japanese expats keep crossing paths on Hong Kong's late-night double-decker trams and rain-soaked streets. "
        "Season 6 of 終電 Last Train Stories: a 10-episode Japanese short drama. Japanese with English subtitles. Made with AI."
    )

    # Ideation pitch normalization keeps playlist_title synced when title/title_ja changes
    pitch = ideation_mod._ensure_pitch_playlist_fields(
        {
            "season_id": "s7",
            "season_number": 7,
            "title": "The Night Ferry",
            "title_ja": "夜行フェリー",
            "playlist_title": "Old Draft (旧題) — Season 7",
            "theme": "Every Friday night, two passengers share instant noodles on an overnight ferry across the Seto Inland Sea",
            "episodes": [{}] * 10,
        }
    )
    assert pitch["playlist_title"] == "The Night Ferry (夜行フェリー) — Season 7"
    assert "Season 7 of 終電 Last Train Stories: a 10-episode Japanese short drama." in pitch["playlist_description"]

    # Admin-only guard in public mode
    monkeypatch.setenv("PUBLIC_READ_ONLY", "true")
    assert client.post("/api/seasons/s6/youtube-playlist", json={}).status_code == 401
    monkeypatch.delenv("PUBLIC_READ_ONLY", raising=False)

    # Save pitch forwards playlist parameters cleanly
    with patch.object(
        web_app,
        "save_pitch_to_bigquery",
        return_value={"season_id": "s7", "youtube_playlist_url": "https://www.youtube.com/playlist?list=PL123"},
    ) as mock_save:
        res = client.post(
            "/api/ideation/save-to-bigquery",
            json={
                "pitch": {"season_id": "s7", "title": "The Night Ferry"},
                "create_youtube_playlist": True,
                "playlist_title": "The Night Ferry (夜行フェリー) — Season 7",
                "playlist_description": "Test desc",
                "playlist_privacy": "public",
            },
        )
        assert res.status_code == 200
        assert res.json()["youtube_playlist_url"] == "https://www.youtube.com/playlist?list=PL123"
        mock_save.assert_called_once_with(
            pitch={"season_id": "s7", "title": "The Night Ferry"},
            create_youtube_playlist=True,
            playlist_title="The Night Ferry (夜行フェリー) — Season 7",
            playlist_description="Test desc",
            playlist_privacy="public",
        )
