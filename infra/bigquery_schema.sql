-- BigQuery schema for Shuden Stories Agent Factory
-- Project: shuden-stories | Dataset: shuden_stories | Location: asia-southeast1

CREATE TABLE IF NOT EXISTS `shuden-stories.shuden_stories.seasons` (
  season_code STRING NOT NULL,
  title STRING NOT NULL,
  tag_label STRING,
  theme STRING,
  arc_summary STRING,
  default_music STRING,
  status STRING NOT NULL,
  cover_gcs_uri STRING,
  youtube_video_id STRING,
  youtube_url STRING,
  youtube_title STRING,
  youtube_description STRING,
  youtube_playlist_id STRING,
  youtube_playlist_url STRING,
  youtube_playlist_title STRING,
  youtube_playlist_description STRING,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP(),
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP()
);

CREATE TABLE IF NOT EXISTS `shuden-stories.shuden_stories.characters` (
  character_id STRING NOT NULL,
  name STRING NOT NULL,
  season_codes ARRAY<STRING>,
  age INT64,
  visual_description STRING,
  voice_profile STRING,
  portrait_gcs_uri STRING,
  relationships_json JSON,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP(),
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP()
);

CREATE TABLE IF NOT EXISTS `shuden-stories.shuden_stories.episodes` (
  episode_id STRING NOT NULL,
  season_code STRING NOT NULL,
  ep_number INT64 NOT NULL,
  slug STRING NOT NULL,
  title STRING NOT NULL,
  synopsis STRING,
  location STRING,
  hook_text STRING,
  state STRING NOT NULL,
  pr_url STRING,
  music_pick STRING,
  music_volume FLOAT64,
  final_gcs_uri STRING,
  cover_gcs_uri STRING,
  cover_subtitle STRING,
  youtube_video_id STRING,
  youtube_url STRING,
  youtube_title STRING,
  youtube_description STRING,
  youtube_published_at TIMESTAMP,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP(),
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP()
);

CREATE TABLE IF NOT EXISTS `shuden-stories.shuden_stories.shots` (
  episode_id STRING NOT NULL,
  shot_number INT64 NOT NULL,
  action_prompt STRING,
  speaker STRING,
  japanese_line STRING,
  english_caption STRING,
  rules_applied ARRAY<STRING>,
  retry_count INT64 DEFAULT 0,
  winning_take_gcs_uri STRING,
  status STRING NOT NULL,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP()
);

CREATE TABLE IF NOT EXISTS `shuden-stories.shuden_stories.qa_runs` (
  run_id STRING NOT NULL,
  episode_id STRING NOT NULL,
  shot_number INT64,
  take_gcs_uri STRING,
  review_type STRING NOT NULL,
  score_out_of_10 FLOAT64,
  hook_avg FLOAT64,
  overall_avg FLOAT64,
  median_swipe_s FLOAT64,
  decision STRING,
  issues_json JSON,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP()
);

-- Standalone evidence-grounded Video Evaluation Agent (`video_eval`) telemetry tables
CREATE TABLE IF NOT EXISTS `shuden-stories.shuden_stories.video_eval_runs` (
  run_id STRING NOT NULL,
  source_app STRING NOT NULL,
  entity_id STRING,
  shot_number INT64,
  video_gcs_uri STRING NOT NULL,
  mode STRING NOT NULL,
  verdict STRING NOT NULL,
  verdict_reason STRING,
  overall_score_0_10 FLOAT64,
  confidence FLOAT64,
  dimension_scores_json JSON,
  calibrated_gates_json JSON,
  calibrated_scores_json JSON,
  signals_json JSON,
  transcript_json JSON,
  evidence_uris_json JSON,
  rewrite_instructions_json JSON,
  calibration_backend STRING,
  report_gcs_uri STRING,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP()
);

CREATE TABLE IF NOT EXISTS `shuden-stories.shuden_stories.video_eval_issues` (
  issue_id STRING NOT NULL,
  run_id STRING NOT NULL,
  start_s FLOAT64,
  end_s FLOAT64,
  dimension STRING NOT NULL,
  severity STRING NOT NULL,
  title STRING,
  description STRING,
  evidence_uri STRING,
  suggested_fix STRING,
  confirmed_by_zoom BOOL DEFAULT FALSE,
  corroborated_by_signal BOOL DEFAULT FALSE,
  source_specialist STRING,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP()
);
