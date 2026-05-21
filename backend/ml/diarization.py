from pyannote.audio import Pipeline
import torch
import numpy as np
from typing import Dict, List

class Diarizer:
    """
    Handles speaker diarization and robocall detection heuristics.
    """
    def __init__(self, hf_token: str = None, device: str = "cpu"):
        self.device = torch.device(device if torch.cuda.is_available() else "cpu")
        self.hf_token = hf_token
        self.pipeline = None
        if hf_token:
            try:
                self.pipeline = Pipeline.from_pretrained(
                    "pyannote/speaker-diarization-3.1",
                    use_auth_token=hf_token
                )
                self.pipeline.to(self.device)
            except Exception as e:
                print(f"[Diarizer] Failed to load pipeline: {e}")

    def run(self, audio_path: str) -> Dict:
        """
        Returns speaker-segmented timeline and robocall heuristic flag.
        """
        if not self.pipeline:
            return {
                "segments": [],
                "robocall_heuristic": False,
                "num_speakers": 0,
                "error": "Pipeline not initialized (missing HF token?)"
            }

        diarization = self.pipeline(audio_path)

        segments = []
        for turn, _, speaker in diarization.itertracks(yield_label=True):
            segments.append({
                "speaker": speaker,
                "start": turn.start,
                "end": turn.end,
                "duration": turn.end - turn.start
            })

        # Robocall heuristic: suspiciously uniform segment durations
        if len(segments) > 2:
            durations = [s["duration"] for s in segments]
            variance = np.var(durations)
            robocall_heuristic_flag = variance < 0.05  # very uniform = likely automated
        else:
            robocall_heuristic_flag = False

        return {
            "segments": segments,
            "robocall_heuristic": robocall_heuristic_flag,
            "num_speakers": len(set(s["speaker"] for s in segments))
        }
