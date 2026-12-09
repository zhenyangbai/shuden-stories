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


def test_production_broadcast_deduplicates_completed_runs_per_episode() -> None:
    from production_broadcast import ProductionBroadcastHub

    assert ProductionBroadcastHub._canonical_episode_key({"episode_id": "lasttrain_s6e01_dingding"}) == "s6e01"
    assert ProductionBroadcastHub._canonical_episode_key({"episode_json": "bigquery:s6e01"}) == "s6e01"

    class _FakeBlob:
        def __init__(self, name: str, payload: dict) -> None:
            self.name = name
            self._payload = payload
            self.deleted = False

        def download_as_text(self, encoding: str = "utf-8") -> str:
            import json
            return json.dumps(self._payload)

        def upload_from_string(self, data: str, content_type: str = "") -> None:
            import json
            self._payload = json.loads(data)

        def delete(self) -> None:
            self.deleted = True

    old_ep1 = _FakeBlob(
        "production_runs/prod_20261204_155109_d9038b.json",
        {"run_id": "prod_20261204_155109_d9038b", "episode_id": "s6e01", "status": "FINAL_GATE", "events": [{}] * 51},
    )
    new_ep1 = _FakeBlob(
        "production_runs/prod_20261205_022837_426603.json",
        {"run_id": "prod_20261205_022837_426603", "episode_id": "lasttrain_s6e01_dingding", "status": "FINAL_GATE", "events": [{}] * 68},
    )
    failed_ep1 = _FakeBlob(
        "production_runs/prod_20261205_010000_aaaaaa.json",
        {"run_id": "prod_20261205_010000_aaaaaa", "episode_id": "s6e01", "status": "CANCELLED", "events": [{}] * 5},
    )

    class _FakeBucket:
        def list_blobs(self, prefix: str = ""):
            return [new_ep1, failed_ep1, old_ep1]

        def blob(self, path: str):
            return new_ep1 if "426603" in path else _FakeBlob(path, {})

    class _FakeStorageClient:
        def __init__(self, *a, **kw) -> None:
            pass

        def bucket(self, name: str):
            return _FakeBucket()

    hub = ProductionBroadcastHub()
    with patch("production_broadcast.storage.Client", _FakeStorageClient):
        listed = hub.list_recent_runs()
        run_ids = [r["run_id"] for r in listed["recent_runs"]]
        # Keeps newest completed s6e01 (68 events) + cancelled run (for Purge Failed), drops older 51-event s6e01
        assert run_ids == ["prod_20261205_022837_426603", "prod_20261205_010000_aaaaaa"]

        hub._persist_to_gcs(new_ep1._payload)
        assert old_ep1.deleted is True
        assert failed_ep1.deleted is False


def test_production_broadcast_concurrent_parallel_redo_workers() -> None:
    from production_broadcast import ProductionBroadcastHub

    hub = ProductionBroadcastHub()
    hub._last_completed = {
        "run_id": "prod_20261205_034034_82c28c",
        "episode_id": "s6e02",
        "episode_json": "episodes/lasttrain_s6e02_lemontea.json",
        "title": "The Tram — Ep 2: Iced Lemon Tea",
        "status": "FINAL_GATE",
        "events": [{"type": "production_event", "stage": "init", "detail": "Original run"}],
        "result": {
            "type": "result",
            "status": "FINAL_GATE",
            "episode_id": "s6e02",
            "shots": [
                {"shot_number": 1, "score_0_10": 7.2, "flagged_warning": False},
                {"shot_number": 2, "score_0_10": 7.1, "flagged_warning": False},
                {"shot_number": 3, "score_0_10": 7.1, "flagged_warning": False},
                {"shot_number": 4, "score_0_10": 6.9, "flagged_warning": True},
            ],
            "flagged_shots": [4],
            "music": {"winner_option_key": "R2_refined", "score_0_10": 7.2},
        },
    }

    with patch.object(hub, "_persist_to_gcs"):
        r1 = hub.start_run(
            episode_id="s6e02",
            episode_json="bigquery:s6e02",
            title="The Tram — Ep 2",
            mode="cloud",
            append_to_existing=True,
            action_label="Redo Shot 1",
            human_note="drink from cup",
        )
        r4 = hub.start_run(
            episode_id="s6e02",
            episode_json="bigquery:s6e02",
            title="The Tram — Ep 2",
            mode="cloud",
            append_to_existing=True,
            action_label="Redo Shot 4",
            human_note="fix ending pose",
        )
        # Both parallel redos join the exact same active run_id
        assert r1 == "prod_20261205_034034_82c28c"
        assert r4 == "prod_20261205_034034_82c28c"

        # Worker 1 finishes Shot 1 early and calls finish_run -> run stays active for Worker 4
        hub.publish({"type": "redo_shot_done", "shots": [{"shot_number": 1, "score_0_10": 8.1, "flagged_warning": False}]})
        hub.finish_run("SHOT_PROMOTED")
        assert hub._active_run is not None

        # Worker 4 finishes Shot 4 + stitch -> final result preserves Shot 2, 3, updated Shot 1, updated Shot 4, and music
        final_ev = hub.publish(
            {
                "type": "result",
                "status": "FINAL_GATE",
                "episode_id": "s6e02",
                "shots": [
                    {"shot_number": 1, "score_0_10": 8.1, "flagged_warning": False},
                    {"shot_number": 4, "score_0_10": 7.6, "flagged_warning": False},
                ],
            }
        )
        hub.finish_run("FINAL_GATE")
        assert hub._active_run is None
        assert [s["score_0_10"] for s in final_ev["shots"]] == [8.1, 7.1, 7.1, 7.6]
        assert final_ev["flagged_shots"] == []
        assert final_ev["music"]["winner_option_key"] == "R2_refined"
        # Both Human Director notes were appended to the same run log
        details = [e.get("detail", "") for e in hub._last_completed["events"]]
        assert "Redo Shot 1: drink from cup" in details
        assert "Redo Shot 4: fix ending pose" in details


def test_production_episode_takes_endpoint_and_use_take_validation() -> None:
    with patch.object(
        web_app,
        "list_episode_takes",
        return_value={"episode_id": "s6e02", "shots": {"4": {"take_count": 29, "active_take_number": 28, "takes": []}}},
    ) as mock_takes:
        res = client.get("/api/production/episodes/s6e02/takes")
        assert res.status_code == 200
        assert res.json()["shots"]["4"]["take_count"] == 29
        mock_takes.assert_called_once_with("s6e02")

    # Missing take_uri on action='use_take' returns 400
    bad = client.post(
        "/api/production/run/stream",
        json={"episode_json": "bigquery:s6e02", "action": "use_take", "shot_number": 4},
    )
    assert bad.status_code == 400


def test_multi_episode_parallel_runs_are_isolated_and_targetable() -> None:
    import threading
    from production_broadcast import ProductionBroadcastHub

    hub = ProductionBroadcastHub()
    with patch.object(hub, "_persist_to_gcs"), patch("production_broadcast.storage.Client", side_effect=RuntimeError("offline")):
        # Episode 2 starts a redo while Episode 4 starts a fresh full run in parallel
        r_ep2 = hub.start_run(
            episode_id="s6e02",
            episode_json="bigquery:s6e02",
            title="The Tram — Ep 2: Iced Lemon Tea",
            mode="cloud",
            append_to_existing=True,
            action_label="Redo Shot 1",
            human_note="drink from cup",
        )
        r_ep4 = hub.start_run(
            episode_id="s6e04",
            episode_json="bigquery:s6e04",
            title="The Tram — Ep 4: The Pier",
            mode="cloud",
            append_to_existing=False,
        )
        assert r_ep2 != r_ep4

        # Publish events concurrently to both episodes
        hub.publish(
            {"type": "production_event", "stage": "shot_1", "status": "running", "detail": "Ep2 Shot 1 rendering"},
            episode_key="s6e02",
        )
        hub.publish(
            {"type": "production_event", "stage": "keyframes", "status": "running", "detail": "Ep4 locking k0-k4"},
            episode_key="s6e04",
        )

        # Both live runs appear in list_recent_runs()["active_runs"] without overwriting each other
        listed = hub.list_recent_runs()
        assert listed["active"] is True
        active_by_key = {r["episode_key"]: r for r in listed["active_runs"]}
        assert set(active_by_key.keys()) == {"s6e02", "s6e04"}
        assert active_by_key["s6e02"]["latest_detail"] == "Ep2 Shot 1 rendering"
        assert active_by_key["s6e04"]["latest_detail"] == "Ep4 locking k0-k4"

        # Targeted subscribe_live(episode_id="s6e04") yields ONLY s6e04 events, never s6e02's Shot 1
        sub_ep4 = hub.subscribe_live(episode_id="s6e04")
        meta_ep4 = next(sub_ep4)
        ev_ep4 = next(sub_ep4)
        assert meta_ep4["type"] == "run_meta"
        assert meta_ep4["episode_key"] == "s6e04"
        assert ev_ep4["episode_key"] == "s6e04"
        assert ev_ep4["detail"] == "Ep4 locking k0-k4"

        # Finishing s6e02 closes s6e02 while leaving s6e04 live
        hub.finish_run("FINAL_GATE", episode_key="s6e02")
        listed_after = hub.list_recent_runs()
        assert [r["episode_key"] for r in listed_after["active_runs"]] == ["s6e04"]

        # Finishing s6e04 emits run_closed to s6e04's live subscriber
        hub.finish_run("FINAL_GATE", episode_key="s6e04")
        closed_ev = next(sub_ep4)
        assert closed_ev["type"] == "run_closed"
        assert closed_ev["episode_key"] == "s6e04"
        sub_ep4.close()

    # Targeted POST /api/production/stop?episode_id=s6e04 cancels only s6e04, keeping s6e02 running
    ev_ep2 = threading.Event()
    ev_ep4 = threading.Event()
    with web_app._active_production_lock:
        web_app._active_cancel_events_by_ep["s6e02"] = [ev_ep2]
        web_app._active_cancel_events_by_ep["s6e04"] = [ev_ep4]
    try:
        with patch("subprocess.run") as mock_pkill:
            mock_pkill.return_value.returncode = 1
            res = client.post("/api/production/stop?episode_id=s6e04")
            assert res.status_code == 200
            body = res.json()
            assert body["episode_key"] == "s6e04"
            assert body["cancelled_runs"] == 1
            assert ev_ep4.is_set() is True
            assert ev_ep2.is_set() is False
    finally:
        with web_app._active_production_lock:
            web_app._active_cancel_events_by_ep.pop("s6e02", None)
            web_app._active_cancel_events_by_ep.pop("s6e04", None)


def test_purge_unused_episode_takes_requires_locked_youtube_and_keeps_active() -> None:
    import services as svc

    # 1. Refuses (400) if episode is not locked or not pushed to YouTube
    unlocked_takes = {
        "episode_id": "s6e02",
        "title": "The Tram — Ep 2",
        "stem": "lasttrain_s6e02_lemontea",
        "status": "FINAL_GATE",
        "is_locked": False,
        "youtube_url": "",
        "shots": {},
    }
    with patch.object(svc, "list_episode_takes", return_value=unlocked_takes):
        bad = client.post("/api/production/episodes/s6e02/takes/purge-unused")
        assert bad.status_code == 400
        assert "locked" in bad.json()["detail"].lower()

    # 2. Refuses (409) if episode currently has an active production run
    web_app.production_hub._active_runs["s6e01"] = {"run": {"episode_id": "s6e01"}, "workers": 1, "subscribers": set()}
    try:
        conflict = client.post("/api/production/episodes/s6e01/takes/purge-unused")
        assert conflict.status_code == 409
    finally:
        web_app.production_hub._active_runs.pop("s6e01", None)

    # 3. Dry-run and actual purge keep active takes & unpromoted shots, deleting only unused old takes
    deleted_blobs: list[str] = []

    class _MockBlob:
        def __init__(self, path: str) -> None:
            self.path = path

        def exists(self) -> bool:
            return self.path.endswith(".mp4")

        def delete(self) -> None:
            deleted_blobs.append(self.path)

    class _MockBucket:
        def blob(self, path: str) -> _MockBlob:
            return _MockBlob(path)

    class _MockStorage:
        def __init__(self, *a, **kw) -> None:
            pass

        def bucket(self, name: str) -> _MockBucket:
            return _MockBucket()

    locked_yt_takes = {
        "episode_id": "s6e99",
        "title": "The Tram — Ep 99",
        "stem": "test_ep_nonexistent_s6e99",
        "status": "final",
        "is_locked": True,
        "youtube_url": "https://www.youtube.com/shorts/mBveAzWFJc8",
        "shots": {
            "1": {
                "shot_number": 1,
                "promoted_uri": "gs://shuden-stories-media/output/test_ep_nonexistent_s6e99/shot01.mp4",
                "active_take_uri": "gs://shuden-stories-media/output/test_ep_nonexistent_s6e99/takes/shot01_take2.mp4",
                "takes": [
                    {
                        "take_number": 2,
                        "name": "shot01_take2.mp4",
                        "uri": "gs://shuden-stories-media/output/test_ep_nonexistent_s6e99/takes/shot01_take2.mp4",
                        "size_bytes": 4_000_000,
                        "is_active": True,
                        "score_0_10": 7.8,
                    },
                    {
                        "take_number": 1,
                        "name": "shot01_take1.mp4",
                        "uri": "gs://shuden-stories-media/output/test_ep_nonexistent_s6e99/takes/shot01_take1.mp4",
                        "size_bytes": 3_500_000,
                        "is_active": False,
                        "score_0_10": 6.5,
                    },
                ],
            },
            # Shot 2 has no promoted_uri -> safety guard must NOT delete any of its takes
            "2": {
                "shot_number": 2,
                "promoted_uri": "",
                "active_take_uri": "",
                "takes": [
                    {
                        "take_number": 1,
                        "name": "shot02_take1.mp4",
                        "uri": "gs://shuden-stories-media/output/test_ep_nonexistent_s6e99/takes/shot02_take1.mp4",
                        "size_bytes": 3_000_000,
                        "is_active": False,
                        "score_0_10": 7.0,
                    }
                ],
            },
        },
    }

    with (
        patch.object(svc, "list_episode_takes", return_value=locked_yt_takes),
        patch.object(svc.storage, "Client", _MockStorage),
        patch.object(svc, "_bq") as mock_bq,
    ):
        # Unauthenticated Cloud Run visitor gets 401
        with patch.dict("os.environ", {"K_SERVICE": "shuden-web-ui", "PUBLIC_READ_ONLY": "true"}):
            unauth = client.post("/api/production/episodes/s6e99/takes/purge-unused")
            assert unauth.status_code == 401

        # Dry run deletes nothing
        prev = client.post("/api/production/episodes/s6e99/takes/purge-unused?dry_run=true")
        assert prev.status_code == 200
        pbody = prev.json()
        assert pbody["unused_count"] == 1
        assert pbody["unused_bytes"] == 3_500_000
        assert deleted_blobs == []

        # Actual purge deletes ONLY shot01_take1.mp4 and keeps shot01_take2.mp4 + shot02_take1.mp4
        mock_bq.return_value.query.return_value.num_dml_affected_rows = 1
        real = client.post("/api/production/episodes/s6e99/takes/purge-unused")
        assert real.status_code == 200
        rbody = real.json()
        assert rbody["deleted_count"] == 1
        assert rbody["deleted_bytes"] == 3_500_000
        assert deleted_blobs == ["output/test_ep_nonexistent_s6e99/takes/shot01_take1.mp4"]


def test_update_episode_story_spec_via_prompt_and_manual_json() -> None:
    import json
    import pathlib
    import services as svc

    # 1. Invalid JSON string returns 400
    bad_json = client.post("/api/production/episodes/s6e04/spec", json={"spec_json": "{not valid json"})
    assert bad_json.status_code == 400

    # 2. Empty instruction + no spec returns 400
    empty_req = client.post("/api/production/episodes/s6e04/spec", json={})
    assert empty_req.status_code == 400

    uploaded_blobs: dict[str, str] = {}

    class _MockBlob:
        def __init__(self, path: str) -> None:
            self.path = path

        def upload_from_string(self, data: str, content_type: str = "") -> None:
            uploaded_blobs[self.path] = data

    class _MockBucket:
        def blob(self, path: str) -> _MockBlob:
            return _MockBlob(path)

    class _MockStorage:
        def __init__(self, *a, **kw) -> None:
            pass

        def bucket(self, name: str) -> _MockBucket:
            return _MockBucket()

    prior_bundle = {
        "episode_id": "s6e99",
        "title": "The Tram — Ep 99: Old Title",
        "spec_path": "bigquery:shuden-stories.shuden_stories.episodes/s6e99",
        "is_working_copy": False,
        "spec_json": "{}",
        "spec": {
            "episode_id": "s6e99",
            "season_id": "s6",
            "title": "The Tram — Ep 99: Old Title",
            "refs": "refs_s6e99",
            "refs_gcs_prefix": "gs://shuden-stories-media/refs/refs_s6e99/",
            "source_json": "episodes/test_nonexistent_s6e99.json",
            "hook": {"text": "Old hook", "start": 0, "end": 3.6},
            "shots": [
                {"prompt": "Old shot 1", "mute": True, "first_frame": "refs_s6e99/k0.png", "last_frame": "refs_s6e99/k1.png"},
                {"prompt": "Old shot 2", "speaker": "Aoi only", "line": "古いセリフ", "caption": "Old line", "mute": False, "first_frame": "refs_s6e99/k1.png", "last_frame": "refs_s6e99/k2.png"},
            ],
        },
        "ref_images": [],
        "refs_dir": "gs://shuden-stories-media/refs/refs_s6e99/",
        "hook_text": "Old hook",
        "shots_preview": [],
        "source": "bigquery",
    }

    class _FakeResp:
        text = json.dumps(
            {
                "change_summary": "Updated Shot 2 dialogue to warm egg tart exchange and refreshed hook.",
                "spec": {
                    "title": "The Tram — Ep 99: Egg Tart",
                    "hook": {"text": "Still warm from the oven.", "start": 0, "end": 3.6},
                    "shots": [
                        {"prompt": "Old shot 1", "mute": True},
                        {"prompt": "Aoi hands Kohei a warm egg tart.", "speaker": "Aoi only", "line": "まだ温かいよ。", "caption": "It's still warm.", "mute": False},
                    ],
                },
            },
            ensure_ascii=False,
        )

    class _FakeGenAI:
        def __init__(self, *a, **kw) -> None:
            self.models = self

        def generate_content(self, **kw) -> _FakeResp:
            return _FakeResp()

    try:
        with (
            patch.object(svc, "get_bq_episode_spec", side_effect=lambda k: json.loads(json.dumps(prior_bundle))),
            patch.object(svc, "_bq"),
            patch.object(svc.storage, "Client", _MockStorage),
            patch("google.genai.Client", _FakeGenAI),
        ):
            res = client.post(
                "/api/production/episodes/s6e99/spec",
                json={"instruction": "Have Aoi hand Kohei a warm egg tart in Shot 2 and update the hook"},
            )
            assert res.status_code == 200
            body = res.json()
            assert "egg tart" in body["change_summary"].lower()

            # Verify both GCS working copy and canonical episodes/*.json were written with preserved keyframe anchors
            saved_working = json.loads(uploaded_blobs["output/test_nonexistent_s6e99/episode_working.json"])
            assert saved_working["episode_id"] == "s6e99"
            assert saved_working["refs"] == "refs_s6e99"
            assert saved_working["shots"][1]["caption"] == "It's still warm."
            assert saved_working["shots"][1]["first_frame"] == "refs_s6e99/k1.png"
            assert "episodes/test_nonexistent_s6e99.json" in uploaded_blobs
    finally:
        p_root = pathlib.Path(svc.__file__).resolve().parent.parent / "pipeline"
        (p_root / "episodes" / "test_nonexistent_s6e99.json").unlink(missing_ok=True)


def test_final_gate_unified_feedback_router() -> None:
    import json

    # 1. Fast-path presets (zero LLM call needed)
    r_mix = client.post(
        "/api/production/route-feedback",
        json={"note": "reduce background ambient sound while keeping spoken dialogue clear, increase the sound of the music"},
    )
    assert r_mix.status_code == 200
    assert r_mix.json()["action"] == "post_process"

    r_new_music = client.post(
        "/api/production/route-feedback",
        json={"note": "generate a new Lyria music score with warmer understated instrumentation"},
    )
    assert r_new_music.status_code == 200
    assert r_new_music.json()["action"] == "redo_music"

    r_redo_all = client.post(
        "/api/production/route-feedback",
        json={"note": "deny this cut and redo all from scratch including starting frame and k0-k4"},
    )
    assert r_redo_all.status_code == 200
    assert r_redo_all.json()["action"] == "redo_all"

    # 2. Gemini 4 Neon classification for nuanced natural-language notes + offline fallback
    class _FakeRouterResp:
        text = json.dumps(
            {
                "action": "redo_shot",
                "shot_number": 3,
                "reason": "Re-rendering Shot 3 so characters stay facing the harbour.",
            }
        )

    class _FakeGenAI:
        def __init__(self, *a, **kw) -> None:
            self.models = self

        def generate_content(self, **kw) -> _FakeRouterResp:
            return _FakeRouterResp()

    with patch("google.genai.Client", _FakeGenAI):
        r_shot = client.post(
            "/api/production/route-feedback",
            json={"note": "in shot 3 keep both characters looking out over Victoria Harbour without turning"},
        )
        assert r_shot.status_code == 200
        assert r_shot.json()["action"] == "redo_shot"
        assert r_shot.json()["shot_number"] == 3

    # 3. Heuristic fallback when Vertex AI is unavailable
    with patch("google.genai.Client", side_effect=RuntimeError("offline")):
        assert client.post("/api/production/route-feedback", json={"note": "softer solo felt piano at 60 BPM"}).json()["action"] == "redo_music"
        assert client.post("/api/production/route-feedback", json={"note": "duck music slightly when Aoi speaks"}).json()["action"] == "post_process"
        shot_fb = client.post("/api/production/route-feedback", json={"note": "redo shot 2 with closed mouth"}).json()
        assert shot_fb["action"] == "redo_shot" and shot_fb["shot_number"] == 2
        assert client.post("/api/production/route-feedback", json={"note": "start over and regenerate keyframes"}).json()["action"] == "redo_all"


def test_production_broadcast_async_checkpoint_never_overwrites_finished_run() -> None:
    import json
    import time
    from production_broadcast import ProductionBroadcastHub

    store: dict[str, str] = {}

    class _MemBlob:
        def __init__(self, name: str) -> None:
            self.name = name

        def exists(self) -> bool:
            return self.name in store

        def download_as_text(self, encoding: str = "utf-8") -> str:
            return store[self.name]

        def upload_from_string(self, data: str, content_type: str = "") -> None:
            # Delay active checkpoint writes slightly to simulate the GCS race against finish_run()
            if '"status": "RUNNING"' in data:
                time.sleep(0.08)
            store[self.name] = data

        def delete(self) -> None:
            store.pop(self.name, None)

    class _MemBucket:
        def blob(self, name: str) -> _MemBlob:
            return _MemBlob(name)

        def list_blobs(self, prefix: str = ""):
            return [_MemBlob(k) for k in sorted(store) if k.startswith(prefix)]

    class _MemStorage:
        def __init__(self, *a, **kw) -> None:
            pass

        def bucket(self, name: str) -> _MemBucket:
            return _MemBucket()

    hub = ProductionBroadcastHub()
    with patch("production_broadcast.storage.Client", _MemStorage):
        run_id = hub.start_run(
            episode_id="s7e02",
            episode_json="episodes/lasttrain_s7e02_the_tissue_packet.json",
            title="The Viaduct — Ep 2: The Tissue Packet",
            mode="cloud",
        )
        # Milestone event spawns async _write_gcs() with status=RUNNING
        hub.publish(
            {"type": "production_event", "stage": "final_gate", "status": "done", "detail": "Ready at FINAL_GATE"},
            episode_key="s7e02",
        )
        # Immediately publish result + finish_run synchronously
        hub.publish(
            {"type": "result", "status": "FINAL_GATE", "episode_id": "s7e02", "final_uri": "gs://b/out.mp4"},
            episode_key="s7e02",
        )
        hub.finish_run(status="FINAL_GATE", episode_key="s7e02")
        time.sleep(0.15)  # let background checkpoint thread finish

        saved = json.loads(store[f"production_runs/{run_id}.json"])
        assert saved["status"] == "FINAL_GATE"
        assert f"production_runs/active/s7e02.json" not in store
        listed = hub.list_recent_runs()
        assert any(r["run_id"] == run_id and r["status"] == "FINAL_GATE" for r in listed["recent_runs"])


def test_cloud_run_local_media_fallback_and_gcs_portrait_priority(monkeypatch, tmp_path) -> None:
    from fastapi import Response

    AGENTS_DIR = REPO_ROOT / "agents"
    if str(AGENTS_DIR) not in sys.path:
        sys.path.insert(0, str(AGENTS_DIR))
    from shuden_factory import production_loop as pl

    # 1. On Cloud Run (K_SERVICE set), /api/local-media proxies pipeline paths to GCS and 404s non-pipeline paths
    monkeypatch.setenv("K_SERVICE", "shuden-web-ui")
    proxied_uris: list[str] = []

    def _fake_proxy_media(request, uri: str) -> Response:
        proxied_uris.append(uri)
        return Response(content=b"FAKE_PNG", media_type="image/png")

    with patch.object(web_app, "api_proxy_media", side_effect=_fake_proxy_media):
        r_portrait = client.get(
            "/api/local-media",
            params={"path": "/Users/dev/Documents/agent factory/pipeline/portraits/final/aoi_front.png"},
        )
        assert r_portrait.status_code == 200
        assert r_portrait.content == b"FAKE_PNG"

        r_ref = client.get(
            "/api/local-media",
            params={"path": "/Users/dev/Documents/agent factory/pipeline/refs_s6e08/opening.png"},
        )
        assert r_ref.status_code == 200

        r_bad = client.get("/api/local-media", params={"path": "/tmp/veval_123/zoom.jpg"})
        assert r_bad.status_code == 404

        r_traversal = client.get("/api/local-media", params={"path": "portraits/../../etc/passwd"})
        assert r_traversal.status_code == 404

    assert proxied_uris == [
        "gs://shuden-stories-media/portraits/final/aoi_front.png",
        "gs://shuden-stories-media/refs/refs_s6e08/opening.png",
    ]
    monkeypatch.delenv("K_SERVICE", raising=False)

    # 2. collect_episode_visuals prefers gs:// portraits over local PIPELINE_DIR/portraits/final files
    fake_pipeline = tmp_path / "pipeline"
    (fake_pipeline / "portraits" / "final").mkdir(parents=True)
    (fake_pipeline / "portraits" / "final" / "aoi_front.png").write_bytes(b"local_aoi")
    (fake_pipeline / "portraits" / "final" / "kohei_front.png").write_bytes(b"local_kohei")

    class _FakeBlob:
        def __init__(self, name: str) -> None:
            self.name = name

    class _FakeStorageClient:
        def __init__(self, *a, **kw) -> None:
            pass

        def list_blobs(self, bucket_name: str, prefix: str = "", delimiter: str = ""):
            if prefix == "refs/refs_s6e08/":
                return [_FakeBlob("refs/refs_s6e08/opening.png"), _FakeBlob("refs/refs_s6e08/k0.png")]
            if prefix == "portraits/final/":
                return [
                    _FakeBlob("portraits/final/aoi_front.png"),
                    _FakeBlob("portraits/final/kohei_front.png"),
                ]
            return []

    monkeypatch.setattr(pl, "PIPELINE_DIR", fake_pipeline)
    with patch("google.cloud.storage.Client", _FakeStorageClient), patch(
        "google.cloud.bigquery.Client", side_effect=RuntimeError("skip bq")
    ):
        vis = pl.collect_episode_visuals(
            {
                "episode_id": "s6e08",
                "refs": "refs_s6e08",
                "cast": "AOI and KOHEI on the rooftop",
                "shots": [{"prompt": "Shot 1"}],
            }
        )

    assert vis["ref_images"] == [
        {"name": "opening.png", "uri": "gs://shuden-stories-media/refs/refs_s6e08/opening.png", "kind": "scene"},
        {"name": "Aoi (portrait)", "uri": "gs://shuden-stories-media/portraits/final/aoi_front.png", "kind": "portrait"},
        {"name": "Kohei (portrait)", "uri": "gs://shuden-stories-media/portraits/final/kohei_front.png", "kind": "portrait"},
    ]
    assert vis["shots_preview"][0]["first_frame_uri"] == "gs://shuden-stories-media/refs/refs_s6e08/k0.png"


def test_music_options_endpoints_and_labels() -> None:
    import app as web_app
    import services
    from fastapi.testclient import TestClient

    assert services._pretty_music_option_label("opt_A_wanchai_groove") == "Option A · Wanchai Groove"
    assert services._pretty_music_option_label("R2_refined") == "Round 2 · Refined"
    assert services._pretty_music_option_label("B_lofi") == "Option B · Lofi"

    client = TestClient(web_app.app)
    fake_opts = {
        "episode_id": "s6e05",
        "stem": "lasttrain_s6e05_friday",
        "available": True,
        "active_option_key": "opt_B_neon_citypop",
        "current_volume": 0.28,
        "critic_winner_key": "opt_B_neon_citypop",
        "critic_overall_score": 7.3,
        "critic_verdict": "PASS",
        "critic_rationale": "Smooth groove with clear dialogue.",
        "options": [
            {
                "option_key": "opt_B_neon_citypop",
                "label": "Option B · Neon Citypop",
                "is_active": True,
                "is_critic_winner": True,
                "overall_score_0_10": 7.3,
            }
        ],
    }
    with patch.object(web_app, "get_episode_music_options", return_value=fake_opts) as mock_get:
        res = client.get("/api/production/episodes/s6e05/music-options")
        assert res.status_code == 200
        assert res.json()["active_option_key"] == "opt_B_neon_citypop"
        mock_get.assert_called_once_with("s6e05")

    with patch.object(
        web_app,
        "select_episode_music_option",
        return_value={"status": "OK", "episode_id": "s6e05", "active_option_key": "opt_A_wanchai_groove", "music_volume": 0.26},
    ) as mock_sel:
        res2 = client.post(
            "/api/production/episodes/s6e05/music-options/select",
            json={"option_key": "opt_A_wanchai_groove", "music_volume": 0.26},
        )
        assert res2.status_code == 200
        assert res2.json()["active_option_key"] == "opt_A_wanchai_groove"
        mock_sel.assert_called_once_with("s6e05", option_key="opt_A_wanchai_groove", music_volume=0.26)

    with patch.object(
        web_app,
        "select_episode_shot_take",
        return_value={"status": "OK", "episode_id": "s6e07", "shot_number": 4, "take_name": "shot04_take4.mp4"},
    ) as mock_take_sel:
        res3 = client.post(
            "/api/production/episodes/s6e07/takes/select",
            json={"shot_number": 4, "take_uri": "gs://shuden-stories-media/output/lasttrain_s6e07_whatarewe/takes/shot04_take4.mp4"},
        )
        assert res3.status_code == 200
        assert res3.json()["take_name"] == "shot04_take4.mp4"
        mock_take_sel.assert_called_once_with(
            "s6e07",
            shot_number=4,
            take_uri="gs://shuden-stories-media/output/lasttrain_s6e07_whatarewe/takes/shot04_take4.mp4",
        )
