"""BigQuery tools for reading/writing the Shuden Stories storyline bible and QA telemetry."""
from __future__ import annotations

import json
import uuid
from typing import Any

from google.cloud import bigquery

from ..config import BQ_DATASET, GCP_REGION, PROJECT_ID


def _client() -> bigquery.Client:
    return bigquery.Client(project=PROJECT_ID, location=GCP_REGION)


def _table(name: str) -> str:
    return f"`{PROJECT_ID}.{BQ_DATASET}.{name}`"


def get_season_context(season_code: str) -> dict[str, Any]:
    """Fetch season metadata, active characters, and episodes from BigQuery."""
    client = _client()
    params = [bigquery.ScalarQueryParameter("season_code", "STRING", season_code)]
    cfg = bigquery.QueryJobConfig(query_parameters=params)

    season_rows = [
        dict(r)
        for r in client.query(
            f"SELECT * FROM {_table('seasons')} WHERE season_id = @season_code",
            job_config=cfg,
        ).result()
    ]
    char_rows = [
        dict(r)
        for r in client.query(
            f"SELECT * FROM {_table('characters')} WHERE season_id = @season_code",
            job_config=cfg,
        ).result()
    ]
    ep_rows = [
        dict(r)
        for r in client.query(
            f"SELECT * FROM {_table('episodes')} WHERE season_id = @season_code ORDER BY episode_number",
            job_config=cfg,
        ).result()
    ]
    return {
        "season": season_rows[0] if season_rows else None,
        "characters": char_rows,
        "episodes": ep_rows,
    }


def upsert_episode_state(
    episode_id: str,
    season_code: str,
    ep_number: int,
    slug: str,
    title: str,
    state: str,
    synopsis: str = "",
    hook_text: str = "",
    pr_url: str = "",
    final_gcs_uri: str = "",
    music_pick: str = "",
    music_volume: float | None = None,
) -> dict[str, Any]:
    """Insert or update an episode's production state in BigQuery (aligned with live episodes schema)."""
    client = _client()
    sql = f"""
    MERGE {_table('episodes')} T
    USING (SELECT @episode_id AS episode_id) S
    ON T.episode_id = S.episode_id
    WHEN MATCHED THEN
      UPDATE SET
        title = IF(@title != '', @title, T.title),
        status = @state,
        style_text = IF(@synopsis != '', @synopsis, T.style_text),
        hook_text = IF(@hook_text != '', @hook_text, T.hook_text),
        final_gcs_uri = IF(@final_gcs_uri != '', @final_gcs_uri, T.final_gcs_uri),
        music_prompt = IF(@music_pick != '', @music_pick, T.music_prompt),
        music_volume = IF(@music_volume IS NOT NULL, @music_volume, T.music_volume),
        updated_at = CURRENT_TIMESTAMP()
    WHEN NOT MATCHED THEN
      INSERT (episode_id, season_id, episode_number, slug, title, style_text, hook_text, status, final_gcs_uri, music_prompt, music_volume)
      VALUES (@episode_id, @season_code, @ep_number, @slug, @title, @synopsis, @hook_text, @state, @final_gcs_uri, @music_pick, @music_volume)
    """
    cfg = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("episode_id", "STRING", episode_id),
            bigquery.ScalarQueryParameter("season_code", "STRING", season_code),
            bigquery.ScalarQueryParameter("ep_number", "INT64", ep_number),
            bigquery.ScalarQueryParameter("slug", "STRING", slug),
            bigquery.ScalarQueryParameter("title", "STRING", title),
            bigquery.ScalarQueryParameter("synopsis", "STRING", synopsis),
            bigquery.ScalarQueryParameter("hook_text", "STRING", hook_text),
            bigquery.ScalarQueryParameter("state", "STRING", state),
            bigquery.ScalarQueryParameter("final_gcs_uri", "STRING", final_gcs_uri),
            bigquery.ScalarQueryParameter("music_pick", "STRING", music_pick),
            bigquery.ScalarQueryParameter("music_volume", "FLOAT64", music_volume),
        ]
    )
    client.query(sql, job_config=cfg).result()
    return {"episode_id": episode_id, "state": state, "final_gcs_uri": final_gcs_uri}


def log_qa_run(
    episode_id: str,
    review_type: str,
    decision: str,
    shot_number: int | None = None,
    take_gcs_uri: str = "",
    score_out_of_10: float | None = None,
    hook_avg: float | None = None,
    overall_avg: float | None = None,
    median_swipe_s: float | None = None,
    issues: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Record a QA or viewer_review run into shuden_stories.qa_runs."""
    client = _client()
    run_id = str(uuid.uuid4())
    row = {
        "run_id": run_id,
        "episode_id": episode_id,
        "shot_number": shot_number,
        "take_gcs_uri": take_gcs_uri or None,
        "review_type": review_type,
        "score_out_of_10": score_out_of_10,
        "hook_avg": hook_avg,
        "overall_avg": overall_avg,
        "median_swipe_s": median_swipe_s,
        "decision": decision,
        "issues_json": json.dumps(issues or [], ensure_ascii=False),
    }
    errors = client.insert_rows_json(f"{PROJECT_ID}.{BQ_DATASET}.qa_runs", [row])
    if errors:
        raise RuntimeError(f"BigQuery insert failed: {errors}")
    return {"run_id": run_id, "episode_id": episode_id, "decision": decision}


def get_top_hooks(limit: int = 10) -> list[dict[str, Any]]:
    """Return top-performing episode hooks ranked by viewer_review hook_avg."""
    client = _client()
    sql = f"""
    SELECT e.episode_id, e.season_code, e.title, e.hook_text,
           q.hook_avg, q.overall_avg, q.median_swipe_s
    FROM {_table('qa_runs')} q
    JOIN {_table('episodes')} e USING (episode_id)
    WHERE q.review_type = 'viewer_review' AND q.hook_avg IS NOT NULL
    ORDER BY q.hook_avg DESC, q.overall_avg DESC
    LIMIT @limit
    """
    cfg = bigquery.QueryJobConfig(
        query_parameters=[bigquery.ScalarQueryParameter("limit", "INT64", limit)]
    )
    return [dict(r) for r in client.query(sql, job_config=cfg).result()]
