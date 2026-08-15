from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class TranscriptSegment:
    start_sec: float
    end_sec: float
    text: str


@dataclass
class FrameResult:
    timestamp_sec: float
    frame_path: str
    score: float


@dataclass
class TranscriptResult:
    start_sec: float
    end_sec: float
    text: str
    score: float


@dataclass
class FusedResult:
    modality: str  # "frame" | "transcript"
    timestamp_sec: float
    rrf_score: float
    frame_path: str | None = None
    text: str | None = None
    end_sec: float | None = None

    def to_citation(self) -> dict:
        return {
            "modality": self.modality,
            "timestamp_sec": self.timestamp_sec,
            "frame_path": self.frame_path,
            "text": self.text,
            "end_sec": self.end_sec,
        }


@dataclass
class Video:
    id: str
    filename: str
    duration_sec: float | None
    status: str
    path: str | None = None


@dataclass
class ChatSession:
    id: str
    video_id: str
    title: str
    updated_at: datetime


@dataclass
class ChatMessage:
    role: str  # "user" | "assistant"
    content: str
    citations: list[dict] = field(default_factory=list)
