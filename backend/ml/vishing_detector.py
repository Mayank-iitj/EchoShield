import torch
import os
from typing import Dict, Optional
from backend.ml.risk_score_fusion import RiskScoreFuser, RiskAssessment

class VishingDetector:
    """
    End-to-end vishing/spam call detection orchestrator.
    Handles audio files, streams, or transcripts.
    Uses strict lazy-loading of heavy ML models to ensure fast startup.
    """

    def __init__(self, hf_token: Optional[str] = None, device: str = "cpu", use_mock: bool = False):
        self.device = "cuda" if torch.cuda.is_available() and device == "cuda" else "cpu"
        self.hf_token = hf_token or os.getenv("HF_TOKEN")
        self.use_mock = use_mock
        
        # Lazy initialization of models
        self._diarizer = None
        self._deepfake_detector = None
        self._transcriber = None
        self._intent_classifier = None
        self._ner_detector = None
        self._fuser = RiskScoreFuser()

    @property
    def diarizer(self):
        if self._diarizer is None:
            from backend.ml.diarization import Diarizer
            self._diarizer = Diarizer(hf_token=self.hf_token, device=self.device)
        return self._diarizer

    @property
    def deepfake_detector(self):
        if self._deepfake_detector is None:
            from backend.ml.deepfake_model import DeepfakeDetector
            self._deepfake_detector = DeepfakeDetector(device=self.device)
        return self._deepfake_detector

    @property
    def transcriber(self):
        if self._transcriber is None:
            from backend.ml.asr import MultilingualTranscriber
            # Use smaller model for faster testing if not in production
            model_size = "base" if self.use_mock else "large-v3"
            self._transcriber = MultilingualTranscriber(model_size=model_size, device=self.device)
        return self._transcriber

    @property
    def intent_classifier(self):
        if self._intent_classifier is None:
            from backend.ml.nlp_model import VishingIntentClassifier
            self._intent_classifier = VishingIntentClassifier(device=self.device)
        return self._intent_classifier

    @property
    def ner_detector(self):
        if self._ner_detector is None:
            from backend.ml.ner_model import ImpersonationDetector
            self._ner_detector = ImpersonationDetector(device=self.device)
        return self._ner_detector

    def analyze(self, audio_path: str = None, transcript: str = None) -> Dict:
        """
        Analyzes a call and returns a comprehensive threat assessment.
        """
        if self.use_mock and not transcript:
            # Return dummy results for testing without heavy models
            return self._generate_mock_result(audio_path)

        result = {}
        detected_lang = "en"

        if audio_path:
            # 1. Audio Path
            diarization_results = self.diarizer.run(audio_path)
            deepfake_prob, pitch_var = self.deepfake_detector.predict(audio_path)
            
            # 2. Transcription
            transcription = self.transcriber.transcribe(audio_path=audio_path)
            transcript = transcription["text"]
            detected_lang = transcription["language"]

            result["audio"] = {
                "deepfake_score": deepfake_prob,
                "robocall_heuristic": diarization_results.get("robocall_heuristic", False),
                "pitch_variance": pitch_var,
                "num_speakers": diarization_results.get("num_speakers", 0)
            }
        else:
            # Text-only path (simulated or pre-existing transcript)
            from langdetect import detect
            try:
                detected_lang = detect(transcript)
            except:
                detected_lang = "en"
            
            result["audio"] = {
                "deepfake_score": 0.0,
                "robocall_heuristic": False,
                "pitch_variance": 0.0,
                "num_speakers": None
            }

        # 3. Text Analysis
        intent_scores = self.intent_classifier.predict(transcript, detected_lang)
        impersonation_results = self.ner_detector.detect(transcript)

        # 4. Fusion
        assessment = self.fuser.fuse(
            audio_deepfake_score=result["audio"]["deepfake_score"],
            robocall_heuristic=result["audio"]["robocall_heuristic"],
            intent_scores=intent_scores,
            impersonation_score=impersonation_results["score"],
            pitch_variance=result["audio"]["pitch_variance"]
        )

        return {
            "verdict": assessment.verdict,
            "confidence": assessment.confidence,
            "threat_category": assessment.threat_category,
            "language_detected": detected_lang,
            "transcript": transcript,
            "impersonation": impersonation_results,
            "component_scores": assessment.component_scores,
            "explanation": assessment.explanation
        }

    def _generate_mock_result(self, audio_path: str) -> Dict:
        """Helper to generate consistent mock results for testing."""
        return {
            "verdict": "SUSPICIOUS",
            "confidence": 0.65,
            "threat_category": "OTP_REQUEST",
            "language_detected": "en",
            "transcript": "MOCK: Please share the OTP for verification purposes.",
            "impersonation": {"impersonation_detected": True, "claimed_orgs": ["MockBank"], "score": 0.8},
            "component_scores": {
                "audio_deepfake": 0.4,
                "robocall_heuristic": 0.0,
                "intent_threat": 0.85,
                "impersonation": 0.8
            },
            "explanation": "MOCK: Suspicious intent detected in transcript."
        }
