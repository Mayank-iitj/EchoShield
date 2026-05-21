from dataclasses import dataclass, field
from typing import Optional, Dict
import numpy as np

@dataclass
class RiskAssessment:
    verdict: str                     # SAFE / SUSPICIOUS / MALICIOUS
    confidence: float               # 0.0–1.0 final risk score
    threat_category: Optional[str]   # Dominant scam signal
    explanation: str
    component_scores: Dict[str, float]

class RiskScoreFuser:
    """
    Weighted combination of:
    - Deepfake score (audio)
    - Robocall score (audio)
    - Intent threat score (text)
    - NER impersonation score (text)
    """

    WEIGHTS = {
        "deepfake":       0.25,
        "robocall":       0.15,
        "intent":         0.40,
        "impersonation":  0.20
    }

    def fuse(
        self,
        audio_deepfake_score: float,    # 0-1, from CNN-BiLSTM
        robocall_heuristic: bool,       # from pyannote
        intent_scores: Dict[str, float],# {class: probability}
        impersonation_score: float,     # 0-1 from NER
        pitch_variance: float           # from audio features
    ) -> RiskAssessment:

        # Threat intent score = max non-SAFE class probability
        intent_threat = max(
            [prob for cls, prob in intent_scores.items() if cls != "SAFE"],
            default=0.0
        )

        # Fused score
        fused = (
            self.WEIGHTS["deepfake"] * audio_deepfake_score +
            self.WEIGHTS["robocall"] * (1.0 if robocall_heuristic else 0.0) +
            self.WEIGHTS["intent"]   * intent_threat +
            self.WEIGHTS["impersonation"] * impersonation_score
        )

        # Low pitch variance = likely synthetic — boost score
        if pitch_variance > 0 and pitch_variance < 500:
            fused = min(1.0, fused + 0.15)

        # Final verdict
        if fused >= 0.75:
            verdict = "MALICIOUS"
        elif fused >= 0.45:
            verdict = "SUSPICIOUS"
        else:
            verdict = "SAFE"

        # Dominant threat category
        non_safe_intents = {k: v for k, v in intent_scores.items() if k != "SAFE"}
        threat_category = max(
            non_safe_intents,
            key=non_safe_intents.get,
            default=None
        ) if verdict != "SAFE" else None

        # Generate explanation
        explanation = self._generate_explanation(verdict, audio_deepfake_score, robocall_heuristic, intent_threat, impersonation_score, threat_category)

        return RiskAssessment(
            verdict=verdict,
            confidence=round(fused, 4),
            threat_category=threat_category,
            explanation=explanation,
            component_scores={
                "audio_deepfake": round(audio_deepfake_score, 4),
                "robocall_heuristic": float(robocall_heuristic),
                "intent_threat": round(intent_threat, 4),
                "impersonation": round(impersonation_score, 4)
            }
        )

    def _generate_explanation(self, verdict, deepfake, robocall, intent, impersonation, category) -> str:
        if verdict == "SAFE":
            return "No significant threats detected in this call."
        
        reasons = []
        if deepfake > 0.6: reasons.append("synthetic voice artifacts detected")
        if robocall: reasons.append("suspiciously uniform speech patterns (robocall signature)")
        if intent > 0.6: reasons.append(f"high probability of {category.replace('_', ' ').lower()}")
        if impersonation > 0.6: reasons.append("impersonation of a known authority detected")
        
        return f"Call flagged as {verdict} due to: {', '.join(reasons)}."
