"""Arabic dubbing and timing services owned by the dubbing department."""

from .arabic_segment import (
    ArabicSegmentEmbeddingError,
    embed_arabic_segment,
)
from .project_voice_master import (
    ProjectVoiceMasterError,
    generate_project_voice_master,
    inspect_project_voice_master,
    load_project_voice_master,
)
from .seedance_speech_gate import (
    SeedanceSpeechGateError,
    audit_seedance_character_speech,
)

__all__ = [
    "ArabicSegmentEmbeddingError",
    "SeedanceSpeechGateError",
    "ProjectVoiceMasterError",
    "audit_seedance_character_speech",
    "embed_arabic_segment",
    "generate_project_voice_master",
    "inspect_project_voice_master",
    "load_project_voice_master",
]
