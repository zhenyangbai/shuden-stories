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
