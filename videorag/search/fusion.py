from videorag.models import FrameResult, FusedResult, TranscriptResult

DEFAULT_RRF_K = 60


def reciprocal_rank_fusion(
    frame_results: list[FrameResult],
    transcript_results: list[TranscriptResult],
    k: int = DEFAULT_RRF_K,
) -> list[FusedResult]:
    """Merge two independently-ranked result lists by rank position (not raw score),
    since CLIP-space and text-embedding-space cosine similarities aren't on comparable
    scales. Frame and transcript hits are kept as separate rows rather than merged by
    timestamp, so a query with signal in only one modality still surfaces cleanly."""
    fused: list[FusedResult] = []

    for rank, r in enumerate(frame_results, start=1):
        fused.append(
            FusedResult(
                modality="frame",
                timestamp_sec=r.timestamp_sec,
                rrf_score=1 / (k + rank),
                frame_path=r.frame_path,
            )
        )

    for rank, r in enumerate(transcript_results, start=1):
        fused.append(
            FusedResult(
                modality="transcript",
                timestamp_sec=r.start_sec,
                rrf_score=1 / (k + rank),
                text=r.text,
                end_sec=r.end_sec,
            )
        )

    fused.sort(key=lambda x: x.rrf_score, reverse=True)
    return fused
