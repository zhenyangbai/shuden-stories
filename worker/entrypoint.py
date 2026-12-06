"""Cloud Run Job entrypoint wrapping the unmodified Shuden Stories pipeline/.

Syncs required inputs from GCS into /app/pipeline/, runs the requested pipeline
action, uploads generated outputs back to GCS, and optionally logs QA metrics
to BigQuery.
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import sys
from typing import Iterable

from google.cloud import storage

PIPELINE_DIR = pathlib.Path(__file__).resolve().parent.parent / "pipeline"


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def _require_env(name: str) -> str:
    val = _env(name)
    if not val:
        raise RuntimeError(f"Required environment variable {name} is not set.")
    return val


def _download_prefix(bucket: storage.Bucket, prefix: str, local_root: pathlib.Path) -> int:
    count = 0
    for blob in bucket.list_blobs(prefix=prefix):
        if blob.name.endswith("/"):
            continue
        rel = blob.name[len(prefix):].lstrip("/")
        dest = local_root / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        blob.download_to_filename(str(dest))
        count += 1
    return count


def _upload_dir(bucket: storage.Bucket, local_root: pathlib.Path, gcs_prefix: str) -> list[str]:
    uploaded: list[str] = []
    if not local_root.exists():
        return uploaded
    for path in sorted(local_root.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(local_root).as_posix()
        blob_name = f"{gcs_prefix.rstrip('/')}/{rel}"
        bucket.blob(blob_name).upload_from_filename(str(path))
        uploaded.append(f"gs://{bucket.name}/{blob_name}")
    return uploaded


def _run(cmd: list[str]) -> None:
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=str(PIPELINE_DIR), check=True)


def _sync_common_inputs(bucket: storage.Bucket, ep_stem: str | None = None, refs_dir: str | None = None) -> None:
    local_pdir = PIPELINE_DIR / "portraits" / "final"
    n_portraits = _download_prefix(bucket, "portraits/final/", local_pdir)
    print(f"Synced {n_portraits} portrait files from GCS", flush=True)
    if ep_stem:
        import re as _re

        m_sid = _re.search(r"(s\d+)", ep_stem.lower())
        if m_sid:
            sid = m_sid.group(1)
            try:
                from google.cloud import bigquery

                project = _env("GOOGLE_CLOUD_PROJECT", "shuden-stories")
                ds = _env("BQ_DATASET", "shuden_stories")
                bq = bigquery.Client(project=project)
                for crow in bq.query(
                    f"SELECT name, portrait_gcs_uri FROM `{project}.{ds}.characters` WHERE @sid IN UNNEST(season_codes) AND portrait_gcs_uri IS NOT NULL",
                    job_config=bigquery.QueryJobConfig(query_parameters=[bigquery.ScalarQueryParameter("sid", "STRING", sid)]),
                ).result():
                    cslug = _re.sub(r"[^a-z0-9]+", "_", str(crow.name or "").strip().lower()).strip("_")
                    puri = str(crow.portrait_gcs_uri or "").strip()
                    dest_pf = local_pdir / f"{cslug}_front.png"
                    if cslug and not dest_pf.exists() and puri.startswith("gs://") and "/" in puri[5:]:
                        pb_name, pblob_name = puri[5:].split("/", 1)
                        pblob = bucket.client.bucket(pb_name).blob(pblob_name)
                        if pblob.exists():
                            local_pdir.mkdir(parents=True, exist_ok=True)
                            pblob.download_to_filename(str(dest_pf))
                            print(f"Synced BigQuery portrait for {crow.name} -> {dest_pf.name}", flush=True)
            except Exception as exc:
                print(f"BigQuery portrait fallback skipped: {exc}", flush=True)
    if refs_dir:
        n_refs = _download_prefix(bucket, f"refs/{refs_dir}/", PIPELINE_DIR / refs_dir)
        print(f"Synced {n_refs} ref files for {refs_dir}", flush=True)
    if ep_stem:
        n_out = _download_prefix(bucket, f"output/{ep_stem}/", PIPELINE_DIR / "output" / ep_stem)
        print(f"Synced {n_out} existing output files for {ep_stem}", flush=True)


def _load_episode(ep_rel: str, bucket: storage.Bucket | None = None) -> tuple[pathlib.Path, dict]:
    ep_path = PIPELINE_DIR / ep_rel
    if not ep_path.exists():
        # Dynamic seasons created in Writers' Room store specs in GCS episodes/<stem>.json
        try:
            bkt = bucket or storage.Client(project=_env("GOOGLE_CLOUD_PROJECT", "shuden-stories")).bucket(
                _env("GCS_BUCKET", "shuden-stories-media")
            )
            stem = pathlib.Path(ep_rel).stem
            for cand_blob_name in (ep_rel.lstrip("/"), f"episodes/{stem}.json", f"output/{stem}/episode_working.json"):
                b = bkt.blob(cand_blob_name)
                if b.exists():
                    ep_path.parent.mkdir(parents=True, exist_ok=True)
                    ep_path.write_text(b.download_as_text(encoding="utf-8"), encoding="utf-8")
                    print(f"Downloaded dynamic episode spec from gs://{bkt.name}/{cand_blob_name} -> {ep_path}", flush=True)
                    break
        except Exception as exc:
            print(f"GCS episode spec lookup failed for {ep_rel}: {exc}", flush=True)
    if not ep_path.exists():
        raise FileNotFoundError(f"Episode JSON not found: {ep_path}")
    return ep_path, json.loads(ep_path.read_text(encoding="utf-8"))


def _apply_working_override(ep_path: pathlib.Path) -> pathlib.Path:
    """If GCS synced an in-loop episode_working.json override, apply it onto ep_path."""
    override = PIPELINE_DIR / "output" / ep_path.stem / "episode_working.json"
    if override.exists():
        shutil.copy2(override, ep_path)
        print(f"Applied working episode override from {override}", flush=True)
    return ep_path


def handle_make_refs(bucket: storage.Bucket) -> list[str]:
    season = _require_env("SEASON_CODE")
    ep_nums = _require_env("EPISODE_NUMS").split(",")
    _sync_common_inputs(bucket)
    _run([sys.executable, "make_refs.py", season, *[e.strip() for e in ep_nums if e.strip()]])
    uploaded: list[str] = []
    for ref_dir in sorted(PIPELINE_DIR.glob(f"refs_{season}e*")):
        if ref_dir.is_dir():
            uploaded += _upload_dir(bucket, ref_dir, f"refs/{ref_dir.name}")
    return uploaded


def handle_prepare_keyframes(bucket: storage.Bucket) -> list[str]:
    """Pre-generate k0..kN keyframes with Nano Banana 2.1, upload to GCS refs/, and save patched working JSON."""
    ep_rel = _require_env("EPISODE_JSON")
    force = _env("FORCE", "0") == "1"
    force_k0 = _env("FORCE_K0", "0") == "1"
    only_kf = _env("ONLY_KF", "")
    kf_notes_raw = _env("KF_NOTES_JSON", "")
    ep_path, ep = _load_episode(ep_rel)
    refs_dir_name = str(ep.get("refs") or "").strip()
    _sync_common_inputs(bucket, ep_stem=ep_path.stem, refs_dir=refs_dir_name or None)
    _apply_working_override(ep_path)
    if kf_notes_raw:
        try:
            patched = json.loads(ep_path.read_text(encoding="utf-8"))
            patched["_kf_notes"] = json.loads(kf_notes_raw)
            ep_path.write_text(json.dumps(patched, indent=2, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass
    cmd = [sys.executable, "make_refs.py", "keyframes", ep_rel]
    if force:
        cmd.append("--force")
    if force_k0:
        cmd.append("--force-k0")
    if only_kf:
        cmd.extend(["--only-kf", only_kf])
    _run(cmd)
    uploaded: list[str] = []
    if refs_dir_name:
        uploaded += _upload_dir(bucket, PIPELINE_DIR / refs_dir_name, f"refs/{refs_dir_name}")
    # Save patched episode JSON (with first_frame/last_frame on every shot) to output/<stem>/episode_working.json
    working_blob = bucket.blob(f"output/{ep_path.stem}/episode_working.json")
    working_blob.upload_from_filename(str(ep_path), content_type="application/json")
    uploaded.append(f"gs://{bucket.name}/output/{ep_path.stem}/episode_working.json")
    return uploaded


def handle_render_takes(bucket: storage.Bucket) -> list[str]:
    ep_rel = _require_env("EPISODE_JSON")
    shot_num = _require_env("SHOT_NUM")
    takes = _env("TAKES", "3")
    isolated = _env("ISOLATED_SHOT", "0") == "1"
    ep_path, ep = _load_episode(ep_rel)
    _sync_common_inputs(bucket, ep_stem=ep_path.stem, refs_dir=ep.get("refs"))
    _apply_working_override(ep_path)
    flag = "--only" if isolated else "--shots"
    _run([sys.executable, "drama.py", ep_rel, flag, shot_num, "--takes", takes])
    out_root = PIPELINE_DIR / "output" / ep_path.stem
    if isolated:
        # Upload only this shot's takes + voiceovers so parallel workers never clobber sibling shots
        uploaded: list[str] = []
        sn = f"shot{int(shot_num):02d}"
        takes_dir = out_root / "takes"
        if takes_dir.exists():
            for p in sorted(takes_dir.glob(f"{sn}_take*.mp4")):
                blob_name = f"output/{ep_path.stem}/takes/{p.name}"
                bucket.blob(blob_name).upload_from_filename(str(p))
                uploaded.append(f"gs://{bucket.name}/{blob_name}")
        vo_dir = out_root / "voiceovers"
        if vo_dir.exists():
            uploaded += _upload_dir(bucket, vo_dir, f"output/{ep_path.stem}/voiceovers")
        return uploaded
    return _upload_dir(bucket, out_root, f"output/{ep_path.stem}")


def handle_inspect_take(bucket: storage.Bucket) -> list[str]:
    ep_rel = _require_env("EPISODE_JSON")
    take_rel = _require_env("TAKE_REL_PATH")  # e.g. output/<ep>/takes/shot01_take1.mp4
    ep_path, _ = _load_episode(ep_rel)
    _sync_common_inputs(bucket, ep_stem=ep_path.stem)
    qa_dir = PIPELINE_DIR / "output" / ep_path.stem / "qa"
    qa_dir.mkdir(parents=True, exist_ok=True)
    take_path = PIPELINE_DIR / take_rel
    lip_out = qa_dir / f"{take_path.stem}_lipcheck.jpg"
    _run(["bash", "scripts/lipcheck.sh", str(take_path), str(lip_out)])
    dirs_res = subprocess.run(
        [sys.executable, "dirs.py", str(take_path)],
        cwd=str(PIPELINE_DIR),
        capture_output=True,
        text=True,
        check=True,
    )
    (qa_dir / f"{take_path.stem}_dirs.txt").write_text(dirs_res.stdout, encoding="utf-8")
    return _upload_dir(bucket, qa_dir, f"output/{ep_path.stem}/qa")


def handle_select_take(bucket: storage.Bucket) -> list[str]:
    ep_rel = _require_env("EPISODE_JSON")
    shot_num = int(_require_env("SHOT_NUM"))
    take_rel = _require_env("TAKE_REL_PATH")
    ep_path, _ = _load_episode(ep_rel)
    _sync_common_inputs(bucket, ep_stem=ep_path.stem)
    src = PIPELINE_DIR / take_rel
    dest = PIPELINE_DIR / "output" / ep_path.stem / f"shot{shot_num:02d}.mp4"
    shutil.copy2(src, dest)
    return _upload_dir(bucket, PIPELINE_DIR / "output" / ep_path.stem, f"output/{ep_path.stem}")


def handle_stitch_nomusic(bucket: storage.Bucket) -> list[str]:
    ep_rel = _require_env("EPISODE_JSON")
    ep_path, ep = _load_episode(ep_rel)
    _sync_common_inputs(bucket, ep_stem=ep_path.stem, refs_dir=ep.get("refs"))
    _apply_working_override(ep_path)
    out_dir = PIPELINE_DIR / "output" / ep_path.stem
    n_shots = len(ep.get("shots", []))
    stitch_code = (
        "import pathlib, engine; "
        f"d = pathlib.Path({str(out_dir)!r}); "
        f"clips = [d / f'shot{{i:02d}}.mp4' for i in range(1, {n_shots + 1})]; "
        f"engine.stitch(clips, d / '{ep_path.stem}_nomusic.mp4')"
    )
    _run([sys.executable, "-c", stitch_code])
    return _upload_dir(bucket, out_dir, f"output/{ep_path.stem}")


def handle_music_options(bucket: storage.Bucket) -> list[str]:
    ep_rel = _require_env("EPISODE_JSON")
    ep_path, _ = _load_episode(ep_rel)
    _sync_common_inputs(bucket, ep_stem=ep_path.stem)
    _apply_working_override(ep_path)
    _run([sys.executable, "make_refs.py", "musicopts", ep_rel])
    return _upload_dir(bucket, PIPELINE_DIR / "output" / ep_path.stem, f"output/{ep_path.stem}")


def handle_select_music(bucket: storage.Bucket) -> list[str]:
    ep_rel = _require_env("EPISODE_JSON")
    option_key = _require_env("OPTION_KEY")
    music_volume = _env("MUSIC_VOLUME", "")
    ep_path, ep = _load_episode(ep_rel)
    _sync_common_inputs(bucket, ep_stem=ep_path.stem)
    out_dir = PIPELINE_DIR / "output" / ep_path.stem
    src = out_dir / "music_options" / f"opt_{option_key}.mp3"
    if not src.exists():
        raise FileNotFoundError(f"Music option track not found: {src}")
    dest = out_dir / f"{ep_path.stem}_music.mp3"
    shutil.copy2(src, dest)
    if music_volume:
        working = out_dir / "episode_working.json"
        data = json.loads(working.read_text(encoding="utf-8")) if working.exists() else ep
        data["music_volume"] = float(music_volume)
        working.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return _upload_dir(bucket, out_dir, f"output/{ep_path.stem}")


def handle_assemble_and_hook(bucket: storage.Bucket) -> list[str]:
    ep_rel = _require_env("EPISODE_JSON")
    runs = _env("VIEWER_RUNS", "3")
    ep_path, ep = _load_episode(ep_rel)
    _sync_common_inputs(bucket, ep_stem=ep_path.stem, refs_dir=ep.get("refs"))
    _apply_working_override(ep_path)
    _run([sys.executable, "drama.py", ep_rel])
    _run([sys.executable, "drama.py", ep_rel, "--review"])
    _run([sys.executable, "hook.py", ep_rel])
    hook_mp4 = PIPELINE_DIR / "output" / ep_path.stem / f"{ep_path.stem}_hook.mp4"
    if hook_mp4.exists():
        _run([sys.executable, "viewer_review.py", f"runs={runs}", str(hook_mp4)])
    uploaded = _upload_dir(bucket, PIPELINE_DIR / "output" / ep_path.stem, f"output/{ep_path.stem}")
    uploaded += _upload_dir(bucket, PIPELINE_DIR / "output" / "viewer_review", "output/viewer_review")
    return uploaded


def handle_lock_episode(bucket: storage.Bucket) -> list[str]:
    ep_rel = _require_env("EPISODE_JSON")
    season = _require_env("SEASON_CODE")
    ep_path, _ = _load_episode(ep_rel)
    _sync_common_inputs(bucket, ep_stem=ep_path.stem)
    _run([sys.executable, "series.py", "lock", ep_rel])
    uploaded = _upload_dir(bucket, PIPELINE_DIR / "output" / ep_path.stem, f"output/{ep_path.stem}")
    for suffix in ("_hook.mp4", ".srt"):
        candidate = PIPELINE_DIR / "output" / ep_path.stem / f"{ep_path.stem}{suffix}"
        if candidate.exists():
            dest_blob = f"final/{season}/{candidate.name}"
            bucket.blob(dest_blob).upload_from_filename(str(candidate))
            uploaded.append(f"gs://{bucket.name}/{dest_blob}")
    return uploaded


def handle_evaluate_signals(bucket: storage.Bucket) -> list[str]:
    """Run deterministic video_eval signal & evidence-sheet extraction for any gs:// video."""
    import tempfile
    from video_eval.schemas import EvalRequest, MouthROI
    from video_eval.signals import extract_all_signals
    from video_eval.storage import resolve_local_video

    video_uri = _require_env("VIDEO_GCS_URI")
    run_id = _require_env("EVAL_RUN_ID")
    mode = _env("EVAL_MODE", "general")
    expected_cuts = [float(x) for x in _env("EXPECTED_CUTS", "").split(",") if x.strip()]
    plugins = [p.strip() for p in _env("DOMAIN_PLUGINS", "").split(",") if p.strip()]
    raw_rois = _env("MOUTH_ROIS_JSON", "")
    mouth_rois = [MouthROI(**r) for r in json.loads(raw_rois)] if raw_rois else []

    req = EvalRequest(
        video_uri=video_uri,
        mode=mode if mode in {"take", "episode", "general"} else "general",  # type: ignore[arg-type]
        expected_cut_timestamps=expected_cuts,
        mouth_rois=mouth_rois,
        domain_plugins=plugins,
    )
    with tempfile.TemporaryDirectory(prefix=f"sig_{run_id[:8]}_") as tmp:
        tmp_path = pathlib.Path(tmp)
        local_video = resolve_local_video(video_uri, tmp_path / "media")
        out_dir = tmp_path / "evidence"
        signals = extract_all_signals(local_video, req, out_dir)
        (out_dir / "signals.json").write_text(signals.model_dump_json(indent=2), encoding="utf-8")
        return _upload_dir(bucket, out_dir, f"evals/{run_id}")


def handle_extract_frame_strip(bucket: storage.Bucket) -> list[str]:
    """On-demand high-FPS zoom strip extraction for a specific [START_S, END_S] window."""
    import tempfile
    from video_eval.signals import extract_frame_strip
    from video_eval.storage import resolve_local_video

    video_uri = _require_env("VIDEO_GCS_URI")
    run_id = _require_env("EVAL_RUN_ID")
    start_s = float(_require_env("START_S"))
    end_s = float(_require_env("END_S"))
    fps = float(_env("FPS", "8.0"))
    crop_raw = _env("CROP_BOX", "")
    crop_box = tuple(int(v) for v in crop_raw.split(",")) if crop_raw else None

    with tempfile.TemporaryDirectory(prefix=f"zoom_{run_id[:8]}_") as tmp:
        tmp_path = pathlib.Path(tmp)
        local_video = resolve_local_video(video_uri, tmp_path / "media")
        out_dir = tmp_path / "zoom"
        out_name = f"zoom_{start_s:.2f}_{end_s:.2f}.jpg"
        strip = extract_frame_strip(
            local_video,
            start_s,
            end_s,
            out_dir / out_name,
            fps=fps,
            crop_box=crop_box if crop_box and len(crop_box) == 4 else None,
        )
        if not strip:
            return []
        return _upload_dir(bucket, out_dir, f"evals/{run_id}")


def _next_take_path(ep_stem: str, shot_num: int) -> pathlib.Path:
    import re as _re

    takes_dir = PIPELINE_DIR / "output" / ep_stem / "takes"
    takes_dir.mkdir(parents=True, exist_ok=True)
    sn = f"shot{int(shot_num):02d}"
    nums = [
        int(m.group(1))
        for p in takes_dir.glob(f"{sn}_take*.mp4")
        if (m := _re.search(r"_take(\d+)\.mp4$", p.name))
    ]
    nxt = (max(nums) if nums else 0) + 1
    return takes_dir / f"{sn}_take{nxt}.mp4"


def _resolve_local_source_take(bucket: storage.Bucket, ep_stem: str, source_uri_or_rel: str) -> pathlib.Path:
    if source_uri_or_rel.startswith("gs://"):
        _, blob_path = source_uri_or_rel[5:].split("/", 1)
        fname = pathlib.Path(blob_path).name
        dest = PIPELINE_DIR / "output" / ep_stem / "takes" / fname
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            bucket.blob(blob_path).download_to_filename(str(dest))
        return dest
    p = pathlib.Path(source_uri_or_rel)
    return p if p.is_absolute() else (PIPELINE_DIR / p)


def handle_revoice_take(bucket: storage.Bucket) -> list[str]:
    ep_rel = _require_env("EPISODE_JSON")
    shot_num = int(_require_env("SHOT_NUM"))
    src_take = _require_env("SOURCE_TAKE_URI")
    ep_path, ep = _load_episode(ep_rel)
    _sync_common_inputs(bucket, ep_stem=ep_path.stem, refs_dir=ep.get("refs"))
    _apply_working_override(ep_path)
    local_src = _resolve_local_source_take(bucket, ep_path.stem, src_take)
    dest_take = _next_take_path(ep_path.stem, shot_num)
    _run([sys.executable, "revoice.py", str(ep_path), str(shot_num), str(local_src), "-", str(dest_take)])
    blob_name = f"output/{ep_path.stem}/takes/{dest_take.name}"
    bucket.blob(blob_name).upload_from_filename(str(dest_take))
    return [f"gs://{bucket.name}/{blob_name}"]


def handle_vedit_take(bucket: storage.Bucket) -> list[str]:
    import tempfile

    ep_rel = _require_env("EPISODE_JSON")
    shot_num = int(_require_env("SHOT_NUM"))
    src_take = _require_env("SOURCE_TAKE_URI")
    instruction = _require_env("EDIT_INSTRUCTION")
    ep_path, ep = _load_episode(ep_rel)
    refs_dir_name = str(ep.get("refs") or "").strip()
    _sync_common_inputs(bucket, ep_stem=ep_path.stem, refs_dir=refs_dir_name or None)
    _apply_working_override(ep_path)
    local_src = _resolve_local_source_take(bucket, ep_path.stem, src_take)
    dest_take = _next_take_path(ep_path.stem, shot_num)
    ref_args: list[str] = []
    if refs_dir_name:
        for kf_name in (f"k{shot_num - 1}.png", "opening.png"):
            cand = PIPELINE_DIR / refs_dir_name / kf_name
            if cand.exists():
                ref_args.append(str(cand))
                break
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
        f.write(instruction)
        ins_path = f.name
    try:
        _run([sys.executable, "vedit.py", str(local_src), str(dest_take), ins_path, *ref_args])
    finally:
        pathlib.Path(ins_path).unlink(missing_ok=True)
    blob_name = f"output/{ep_path.stem}/takes/{dest_take.name}"
    bucket.blob(blob_name).upload_from_filename(str(dest_take))
    return [f"gs://{bucket.name}/{blob_name}"]


def handle_trim_extend_take(bucket: storage.Bucket) -> list[str]:
    ep_rel = _require_env("EPISODE_JSON")
    shot_num = int(_require_env("SHOT_NUM"))
    src_take = _require_env("SOURCE_TAKE_URI")
    trim_s = float(_env("TRIM_S", "5.8"))
    ep_path, ep = _load_episode(ep_rel)
    _sync_common_inputs(bucket, ep_stem=ep_path.stem, refs_dir=ep.get("refs"))
    _apply_working_override(ep_path)
    local_src = _resolve_local_source_take(bucket, ep_path.stem, src_take)
    dest_take = _next_take_path(ep_path.stem, shot_num)
    _run([sys.executable, "extend.py", str(ep_path), str(shot_num), str(local_src), str(dest_take), "--trim-to", f"{trim_s:.2f}"])
    blob_name = f"output/{ep_path.stem}/takes/{dest_take.name}"
    bucket.blob(blob_name).upload_from_filename(str(dest_take))
    return [f"gs://{bucket.name}/{blob_name}"]


HANDLERS = {
    "make_refs": handle_make_refs,
    "prepare_keyframes": handle_prepare_keyframes,
    "render_takes": handle_render_takes,
    "revoice_take": handle_revoice_take,
    "vedit_take": handle_vedit_take,
    "trim_extend_take": handle_trim_extend_take,
    "inspect_take": handle_inspect_take,
    "select_take": handle_select_take,
    "stitch_nomusic": handle_stitch_nomusic,
    "music_options": handle_music_options,
    "select_music": handle_select_music,
    "assemble_and_hook": handle_assemble_and_hook,
    "lock_episode": handle_lock_episode,
    "evaluate_signals": handle_evaluate_signals,
    "extract_frame_strip": handle_extract_frame_strip,
}


def main(argv: Iterable[str] | None = None) -> None:
    _ = list(argv or sys.argv[1:])
    action = _require_env("JOB_ACTION")
    project = _require_env("GOOGLE_CLOUD_PROJECT")
    bucket_name = _env("GCS_BUCKET", "shuden-stories-media")

    if action not in HANDLERS:
        raise ValueError(f"Unknown JOB_ACTION={action!r}. Supported: {sorted(HANDLERS)}")

    client = storage.Client(project=project)
    bucket = client.bucket(bucket_name)
    uploaded = HANDLERS[action](bucket)
    print(json.dumps({"action": action, "uploaded_count": len(uploaded), "uploaded": uploaded}, indent=2))


if __name__ == "__main__":
    main()
