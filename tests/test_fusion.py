from videorag.models import FrameResult, TranscriptResult
from videorag.search.fusion import reciprocal_rank_fusion


def test_visual_only_query_surfaces_frame_hit_first():
    frame_results = [FrameResult(timestamp_sec=12.0, frame_path="f1.jpg", score=0.9)]
    transcript_results: list[TranscriptResult] = []

    fused = reciprocal_rank_fusion(frame_results, transcript_results)

    assert fused[0].modality == "frame"
    assert fused[0].timestamp_sec == 12.0


def test_transcript_only_query_surfaces_transcript_hit_first():
    frame_results: list[FrameResult] = []
    transcript_results = [
        TranscriptResult(start_sec=5.0, end_sec=8.0, text="pricing objection", score=0.8)
    ]

    fused = reciprocal_rank_fusion(frame_results, transcript_results)

    assert fused[0].modality == "transcript"
    assert fused[0].timestamp_sec == 5.0


def test_top_ranked_hits_from_both_modalities_outrank_lower_ranked_hits():
    frame_results = [
        FrameResult(timestamp_sec=1.0, frame_path="a.jpg", score=0.9),
        FrameResult(timestamp_sec=2.0, frame_path="b.jpg", score=0.5),
    ]
    transcript_results = [
        TranscriptResult(start_sec=10.0, end_sec=12.0, text="first", score=0.9),
        TranscriptResult(start_sec=20.0, end_sec=22.0, text="second", score=0.5),
    ]

    fused = reciprocal_rank_fusion(frame_results, transcript_results)

    top_two_timestamps = {fused[0].timestamp_sec, fused[1].timestamp_sec}
    assert top_two_timestamps == {1.0, 10.0}


def test_results_stay_separate_rows_not_merged_by_timestamp():
    frame_results = [FrameResult(timestamp_sec=5.0, frame_path="a.jpg", score=0.9)]
    transcript_results = [
        TranscriptResult(start_sec=5.0, end_sec=6.0, text="same time", score=0.9)
    ]

    fused = reciprocal_rank_fusion(frame_results, transcript_results)

    assert len(fused) == 2
    assert {r.modality for r in fused} == {"frame", "transcript"}
