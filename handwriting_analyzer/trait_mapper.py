"""
Psychological Trait Mapper

Maps extracted handwriting features to psychological personality traits using:
1. Big Five (OCEAN) personality model
2. Traditional graphology trait interpretations

Based on research:
- Gavrilescu & Vizireanu (2018): Handwriting -> Big Five neural network mapping
- Samsuryadi et al. (2023): ML classification framework for graphology
- Traditional graphology: Pulver zones, Klages rhythm, etc.

Important: Graphology is a projective technique, not a validated psychometric.
Results should be interpreted as personality hypotheses, not diagnoses.
"""

from dataclasses import dataclass, field
from handwriting_analyzer.feature_extractor import HandwritingFeatures


@dataclass
class BigFiveProfile:
    """Big Five (OCEAN) personality scores derived from handwriting."""
    openness: float = 0.5           # 0-1: Openness to Experience
    conscientiousness: float = 0.5  # 0-1: Conscientiousness
    extraversion: float = 0.5      # 0-1: Extraversion
    agreeableness: float = 0.5     # 0-1: Agreeableness
    neuroticism: float = 0.5       # 0-1: Neuroticism (Emotional Stability inverse)

    def as_dict(self):
        return {
            "Openness to Experience": self.openness,
            "Conscientiousness": self.conscientiousness,
            "Extraversion": self.extraversion,
            "Agreeableness": self.agreeableness,
            "Neuroticism": self.neuroticism,
        }


@dataclass
class GraphologyTraits:
    """Traditional graphology personality trait interpretations."""
    # Emotional
    emotional_expressiveness: float = 0.5  # 0-1
    emotional_stability: float = 0.5       # 0-1
    emotional_intensity: float = 0.5       # 0-1

    # Social
    social_orientation: str = "balanced"   # introverted, balanced, extroverted
    social_need_for_space: float = 0.5     # 0-1
    social_communication: str = "moderate" # reserved, moderate, expressive

    # Intellectual
    thinking_style: str = "balanced"       # intuitive, balanced, analytical
    creativity: float = 0.5               # 0-1
    attention_to_detail: float = 0.5      # 0-1

    # Drive & Energy
    energy_level: float = 0.5             # 0-1
    determination: float = 0.5            # 0-1
    ambition: float = 0.5                 # 0-1

    # Self-image
    self_confidence: float = 0.5          # 0-1
    self_discipline: float = 0.5          # 0-1

    # Mood
    optimism: float = 0.5                 # 0-1
    current_mood: str = "neutral"         # depressed, pessimistic, neutral, optimistic, enthusiastic

    # Adaptability
    adaptability: float = 0.5            # 0-1
    conventionality: float = 0.5         # 0-1: 0=unconventional, 1=very conventional

    def as_dict(self):
        return {
            "Emotional Expressiveness": self.emotional_expressiveness,
            "Emotional Stability": self.emotional_stability,
            "Emotional Intensity": self.emotional_intensity,
            "Social Orientation": self.social_orientation,
            "Need for Personal Space": self.social_need_for_space,
            "Communication Style": self.social_communication,
            "Thinking Style": self.thinking_style,
            "Creativity": self.creativity,
            "Attention to Detail": self.attention_to_detail,
            "Energy Level": self.energy_level,
            "Determination": self.determination,
            "Ambition": self.ambition,
            "Self-Confidence": self.self_confidence,
            "Self-Discipline": self.self_discipline,
            "Optimism": self.optimism,
            "Current Mood": self.current_mood,
            "Adaptability": self.adaptability,
            "Conventionality": self.conventionality,
        }


@dataclass
class PsychologicalProfile:
    """Complete psychological profile from handwriting analysis."""
    big_five: BigFiveProfile = field(default_factory=BigFiveProfile)
    traits: GraphologyTraits = field(default_factory=GraphologyTraits)
    key_observations: list = field(default_factory=list)
    warnings: list = field(default_factory=list)


class TraitMapper:
    """Maps handwriting features to psychological traits.

    Uses weighted feature-to-trait mapping based on graphology literature
    and Big Five personality research correlations.
    """

    def map(self, features: HandwritingFeatures) -> PsychologicalProfile:
        """Map extracted features to a complete psychological profile."""
        profile = PsychologicalProfile()

        self._map_big_five(features, profile)
        self._map_graphology_traits(features, profile)
        self._generate_observations(features, profile)

        # Standard disclaimer
        profile.warnings.append(
            "Graphology is a projective technique, not a validated psychometric test. "
            "Results should be treated as personality hypotheses for self-reflection, "
            "not as clinical diagnoses or definitive assessments."
        )

        return profile

    def _map_big_five(self, features: HandwritingFeatures, profile: PsychologicalProfile):
        """Map features to Big Five personality dimensions.

        Mapping is based on correlations found in:
        - Gavrilescu & Vizireanu (2018): >84% accuracy for O, E, N
        - Samsuryadi et al. (2023): Extraversion correlates with margins,
          Agreeableness with line spacing
        """
        bf = profile.big_five

        # --- Openness to Experience ---
        # Correlated with: large size, wide spacing, creative letter forms,
        # variable slant, upper zone dominance
        openness_signals = []
        if features.size_category == "large":
            openness_signals.append(0.7)
        elif features.size_category == "small":
            openness_signals.append(0.3)
        else:
            openness_signals.append(0.5)

        if features.spacing_category == "wide":
            openness_signals.append(0.65)
        elif features.spacing_category == "narrow":
            openness_signals.append(0.35)
        else:
            openness_signals.append(0.5)

        if features.slant_category == "variable":
            openness_signals.append(0.7)  # Flexibility in approach
        else:
            openness_signals.append(0.45)

        if features.zone_category == "upper_dominant":
            openness_signals.append(0.75)  # Intellectual, abstract
        elif features.zone_category == "lower_dominant":
            openness_signals.append(0.35)
        else:
            openness_signals.append(0.5)

        if features.connectivity_category == "disconnected":
            openness_signals.append(0.65)  # Intuitive, independent thinking
        elif features.connectivity_category == "connected":
            openness_signals.append(0.4)
        else:
            openness_signals.append(0.5)

        bf.openness = _clamp(sum(openness_signals) / len(openness_signals))

        # --- Conscientiousness ---
        # Correlated with: regularity, consistent slant, straight baseline,
        # balanced margins, small/medium size
        consc_signals = []
        consc_signals.append(features.regularity_score)

        if features.baseline_category == "straight":
            consc_signals.append(0.75)
        elif features.baseline_category == "wavy":
            consc_signals.append(0.25)
        else:
            consc_signals.append(0.5)

        if features.margin_category == "balanced":
            consc_signals.append(0.7)
        elif features.margin_category == "irregular":
            consc_signals.append(0.25)
        else:
            consc_signals.append(0.5)

        if features.size_category == "small":
            consc_signals.append(0.7)  # Detail-oriented
        elif features.size_category == "large":
            consc_signals.append(0.35)
        else:
            consc_signals.append(0.55)

        if features.slant_category in ("upright", "slightly_right"):
            consc_signals.append(0.65)  # Self-controlled
        elif features.slant_category == "variable":
            consc_signals.append(0.25)
        else:
            consc_signals.append(0.5)

        bf.conscientiousness = _clamp(sum(consc_signals) / len(consc_signals))

        # --- Extraversion ---
        # Correlated with: right slant, large size, heavy pressure,
        # wide margins (top), connected writing
        extrav_signals = []

        if features.slant_category in ("right", "slightly_right"):
            extrav_signals.append(0.75)
        elif features.slant_category in ("left", "slightly_left"):
            extrav_signals.append(0.25)
        else:
            extrav_signals.append(0.5)

        if features.size_category == "large":
            extrav_signals.append(0.75)
        elif features.size_category == "small":
            extrav_signals.append(0.25)
        else:
            extrav_signals.append(0.5)

        if features.pressure_category == "heavy":
            extrav_signals.append(0.7)
        elif features.pressure_category == "light":
            extrav_signals.append(0.3)
        else:
            extrav_signals.append(0.5)

        if features.connectivity_category == "connected":
            extrav_signals.append(0.7)  # Social, flowing thought
        elif features.connectivity_category == "disconnected":
            extrav_signals.append(0.3)
        else:
            extrav_signals.append(0.5)

        if features.spacing_category == "narrow":
            extrav_signals.append(0.65)  # Seeks closeness
        elif features.spacing_category == "wide":
            extrav_signals.append(0.35)
        else:
            extrav_signals.append(0.5)

        bf.extraversion = _clamp(sum(extrav_signals) / len(extrav_signals))

        # --- Agreeableness ---
        # Correlated with: rounded forms (medium pressure), adequate line spacing,
        # right slant, medium size, connected writing
        agree_signals = []

        if features.pressure_category == "medium":
            agree_signals.append(0.65)
        elif features.pressure_category == "heavy":
            agree_signals.append(0.35)  # Can indicate forcefulness
        else:
            agree_signals.append(0.5)

        if features.line_spacing_ratio > 0.5 and features.line_spacing_ratio < 1.5:
            agree_signals.append(0.65)
        else:
            agree_signals.append(0.4)

        if features.slant_category in ("slightly_right", "right"):
            agree_signals.append(0.65)  # Empathetic
        elif features.slant_category in ("left", "slightly_left"):
            agree_signals.append(0.35)
        else:
            agree_signals.append(0.5)

        if features.size_category == "medium":
            agree_signals.append(0.6)
        else:
            agree_signals.append(0.45)

        if features.regularity_score > 0.6:
            agree_signals.append(0.6)  # Cooperative, consistent
        else:
            agree_signals.append(0.4)

        bf.agreeableness = _clamp(sum(agree_signals) / len(agree_signals))

        # --- Neuroticism ---
        # Correlated with: variable pressure, variable slant, wavy baseline,
        # heavy pressure, irregular margins, descending baseline
        neuro_signals = []

        if features.pressure_category == "variable":
            neuro_signals.append(0.75)
        elif features.pressure_category == "heavy":
            neuro_signals.append(0.6)
        elif features.pressure_category == "light":
            neuro_signals.append(0.5)
        else:
            neuro_signals.append(0.35)

        if features.slant_category == "variable":
            neuro_signals.append(0.75)
        else:
            neuro_signals.append(0.4)

        if features.baseline_category == "wavy":
            neuro_signals.append(0.75)
        elif features.baseline_category == "descending":
            neuro_signals.append(0.65)
        elif features.baseline_category == "straight":
            neuro_signals.append(0.25)
        else:
            neuro_signals.append(0.45)

        if features.margin_category == "irregular":
            neuro_signals.append(0.65)
        else:
            neuro_signals.append(0.4)

        neuro_signals.append(1.0 - features.regularity_score)

        bf.neuroticism = _clamp(sum(neuro_signals) / len(neuro_signals))

    def _map_graphology_traits(self, features: HandwritingFeatures, profile: PsychologicalProfile):
        """Map features to traditional graphology personality traits."""
        traits = profile.traits

        # --- Emotional traits ---

        # Expressiveness: right slant + heavy pressure = high expressiveness
        if features.slant_category in ("right", "slightly_right"):
            traits.emotional_expressiveness = 0.7
        elif features.slant_category in ("left", "slightly_left"):
            traits.emotional_expressiveness = 0.3
        else:
            traits.emotional_expressiveness = 0.5

        # Stability: consistent slant + straight baseline + regular writing
        stability_factors = [features.regularity_score]
        if features.baseline_category == "straight":
            stability_factors.append(0.8)
        elif features.baseline_category == "wavy":
            stability_factors.append(0.2)
        else:
            stability_factors.append(0.5)
        traits.emotional_stability = _clamp(sum(stability_factors) / len(stability_factors))

        # Intensity: pressure
        pressure_map = {"light": 0.3, "medium": 0.5, "heavy": 0.8, "variable": 0.6}
        traits.emotional_intensity = pressure_map.get(features.pressure_category, 0.5)

        # --- Social traits ---

        # Social orientation from slant + size + spacing
        slant_social = {
            "left": -2, "slightly_left": -1, "upright": 0,
            "slightly_right": 1, "right": 2, "variable": 0
        }
        size_social = {"small": -1, "medium": 0, "large": 1, "variable": 0}
        spacing_social = {"narrow": 1, "normal": 0, "wide": -1}

        social_score = (
            slant_social.get(features.slant_category, 0) +
            size_social.get(features.size_category, 0) +
            spacing_social.get(features.spacing_category, 0)
        )

        if social_score >= 2:
            traits.social_orientation = "extroverted"
        elif social_score <= -2:
            traits.social_orientation = "introverted"
        else:
            traits.social_orientation = "balanced"

        # Need for space
        if features.spacing_category == "wide":
            traits.social_need_for_space = 0.8
        elif features.spacing_category == "narrow":
            traits.social_need_for_space = 0.2
        else:
            traits.social_need_for_space = 0.5

        # Communication style
        if features.size_category == "large" and features.slant_category in ("right", "slightly_right"):
            traits.social_communication = "expressive"
        elif features.size_category == "small" and features.slant_category in ("left", "slightly_left"):
            traits.social_communication = "reserved"
        else:
            traits.social_communication = "moderate"

        # --- Intellectual traits ---

        # Thinking style: connected = logical/systematic, disconnected = intuitive
        if features.connectivity_category == "connected":
            traits.thinking_style = "analytical"
        elif features.connectivity_category == "disconnected":
            traits.thinking_style = "intuitive"
        else:
            traits.thinking_style = "balanced"

        # Creativity: upper zone + variable forms + wide spacing
        creativity_signals = []
        if features.zone_category == "upper_dominant":
            creativity_signals.append(0.7)
        else:
            creativity_signals.append(0.45)
        if features.slant_category == "variable":
            creativity_signals.append(0.65)
        else:
            creativity_signals.append(0.45)
        if features.spacing_category == "wide":
            creativity_signals.append(0.6)
        else:
            creativity_signals.append(0.45)
        traits.creativity = _clamp(sum(creativity_signals) / len(creativity_signals))

        # Attention to detail: small size + high regularity
        detail_signals = []
        if features.size_category == "small":
            detail_signals.append(0.8)
        elif features.size_category == "large":
            detail_signals.append(0.3)
        else:
            detail_signals.append(0.55)
        detail_signals.append(features.regularity_score)
        traits.attention_to_detail = _clamp(sum(detail_signals) / len(detail_signals))

        # --- Drive & Energy ---

        # Energy level: pressure + size
        energy_signals = []
        if features.pressure_category == "heavy":
            energy_signals.append(0.8)
        elif features.pressure_category == "light":
            energy_signals.append(0.3)
        else:
            energy_signals.append(0.55)
        if features.size_category == "large":
            energy_signals.append(0.7)
        elif features.size_category == "small":
            energy_signals.append(0.35)
        else:
            energy_signals.append(0.5)
        traits.energy_level = _clamp(sum(energy_signals) / len(energy_signals))

        # Determination: heavy pressure + straight baseline
        det_signals = []
        if features.pressure_category == "heavy":
            det_signals.append(0.75)
        elif features.pressure_category == "light":
            det_signals.append(0.3)
        else:
            det_signals.append(0.5)
        if features.baseline_category in ("straight", "ascending"):
            det_signals.append(0.7)
        else:
            det_signals.append(0.35)
        traits.determination = _clamp(sum(det_signals) / len(det_signals))

        # Ambition: ascending baseline + upper zone + large size
        ambition_signals = []
        if features.baseline_category == "ascending":
            ambition_signals.append(0.75)
        elif features.baseline_category == "descending":
            ambition_signals.append(0.25)
        else:
            ambition_signals.append(0.5)
        if features.zone_category == "upper_dominant":
            ambition_signals.append(0.7)
        else:
            ambition_signals.append(0.45)
        if features.size_category == "large":
            ambition_signals.append(0.65)
        else:
            ambition_signals.append(0.45)
        traits.ambition = _clamp(sum(ambition_signals) / len(ambition_signals))

        # --- Self-image ---

        # Confidence: large size + heavy pressure + right slant + straight baseline
        conf_signals = []
        if features.size_category == "large":
            conf_signals.append(0.75)
        elif features.size_category == "small":
            conf_signals.append(0.3)
        else:
            conf_signals.append(0.5)
        if features.pressure_category == "heavy":
            conf_signals.append(0.7)
        elif features.pressure_category == "light":
            conf_signals.append(0.35)
        else:
            conf_signals.append(0.5)
        if features.slant_category in ("right", "slightly_right"):
            conf_signals.append(0.6)
        elif features.slant_category in ("left", "slightly_left"):
            conf_signals.append(0.35)
        else:
            conf_signals.append(0.5)
        traits.self_confidence = _clamp(sum(conf_signals) / len(conf_signals))

        # Self-discipline: regularity + straight baseline + balanced margins
        disc_signals = [features.regularity_score]
        if features.baseline_category == "straight":
            disc_signals.append(0.75)
        elif features.baseline_category == "wavy":
            disc_signals.append(0.2)
        else:
            disc_signals.append(0.5)
        if features.margin_category == "balanced":
            disc_signals.append(0.7)
        elif features.margin_category == "irregular":
            disc_signals.append(0.2)
        else:
            disc_signals.append(0.5)
        traits.self_discipline = _clamp(sum(disc_signals) / len(disc_signals))

        # --- Mood ---

        # Optimism from baseline
        baseline_mood = {
            "ascending": 0.8,
            "straight": 0.55,
            "descending": 0.25,
            "wavy": 0.4,
        }
        traits.optimism = baseline_mood.get(features.baseline_category, 0.5)

        # Current mood composite
        if features.baseline_category == "ascending" and features.pressure_category in ("medium", "heavy"):
            traits.current_mood = "enthusiastic"
        elif features.baseline_category == "ascending":
            traits.current_mood = "optimistic"
        elif features.baseline_category == "descending" and features.pressure_category == "light":
            traits.current_mood = "depressed"
        elif features.baseline_category == "descending":
            traits.current_mood = "pessimistic"
        else:
            traits.current_mood = "neutral"

        # --- Adaptability ---
        if features.slant_category == "variable" or features.size_category == "variable":
            traits.adaptability = 0.7  # Flexible but potentially inconsistent
        elif features.regularity_score > 0.7:
            traits.adaptability = 0.35  # Set in their ways
        else:
            traits.adaptability = 0.55

        # Conventionality: regularity + upright slant + balanced margins
        conv_signals = []
        conv_signals.append(features.regularity_score * 0.8)
        if features.slant_category == "upright":
            conv_signals.append(0.7)
        elif features.slant_category == "variable":
            conv_signals.append(0.25)
        else:
            conv_signals.append(0.5)
        if features.margin_category == "balanced":
            conv_signals.append(0.7)
        else:
            conv_signals.append(0.4)
        traits.conventionality = _clamp(sum(conv_signals) / len(conv_signals))

    def _generate_observations(self, features: HandwritingFeatures, profile: PsychologicalProfile):
        """Generate key observations and notable patterns."""
        obs = profile.key_observations

        # Slant observations
        slant_obs = {
            "right": "Strong rightward slant indicates an emotionally expressive, socially oriented personality. This writer reaches out to others and is guided by feelings.",
            "slightly_right": "Moderate rightward slant suggests warmth and sociability while maintaining some emotional reserve.",
            "upright": "Upright writing suggests a logical, independent thinker who controls emotions rationally. This person thinks before acting.",
            "slightly_left": "Slight leftward slant indicates emotional reserve and introspection. This person may appear outwardly calm but has rich inner life.",
            "left": "Strong leftward slant suggests emotional withdrawal and self-protection. This writer may be guarded in emotional expression.",
            "variable": "Variable slant indicates emotional responsiveness that shifts with mood. This person may experience inner conflict between reason and feeling.",
        }
        if features.slant_category in slant_obs:
            obs.append(slant_obs[features.slant_category])

        # Pressure observations
        pressure_obs = {
            "heavy": "Heavy writing pressure reveals strong emotional intensity, determination, and persistence. This writer has deep feelings and strong convictions.",
            "medium": "Moderate pressure indicates balanced emotional expression — neither suppressing nor overwhelming feelings.",
            "light": "Light pressure suggests sensitivity, gentleness, and adaptability. This writer is emotionally responsive and may prefer gentle persuasion.",
            "variable": "Variable pressure points to fluctuating emotional states. The writer may experience mood swings or be processing conflicting feelings.",
        }
        if features.pressure_category in pressure_obs:
            obs.append(pressure_obs[features.pressure_category])

        # Size observations
        size_obs = {
            "large": "Large writing suggests confidence, extroversion, and a need for recognition. This person thinks big and enjoys being noticed.",
            "medium": "Medium-sized writing indicates a balanced, adaptable personality comfortable in various social settings.",
            "small": "Small writing reveals concentration, introversion, and attention to detail. This person is focused, scholarly, and prefers depth over breadth.",
            "variable": "Variable letter sizes suggest an active, versatile mind that may struggle with consistency but excels at adaptability.",
        }
        if features.size_category in size_obs:
            obs.append(size_obs[features.size_category])

        # Baseline observations
        baseline_obs = {
            "ascending": "Rising baseline reflects optimism, enthusiasm, and forward momentum. This writer approaches life with positive energy.",
            "descending": "Falling baseline may indicate fatigue, discouragement, or temporary emotional lowness. Context matters — this could be situational.",
            "straight": "Straight baseline demonstrates self-discipline, emotional balance, and steady focus. This person maintains composure under pressure.",
            "wavy": "Wavy baseline suggests emotional ups and downs and a personality that responds strongly to circumstances. Inner stability may be a growth area.",
        }
        if features.baseline_category in baseline_obs:
            obs.append(baseline_obs[features.baseline_category])

        # Zone observations
        zone_obs = {
            "upper_dominant": "Dominant upper zone indicates strong intellectual drive, idealism, and interest in abstract or spiritual matters.",
            "middle_dominant": "Dominant middle zone suggests focus on daily life, social interactions, and practical concerns. This person is grounded in the present.",
            "lower_dominant": "Dominant lower zone reveals strong material drives, physical energy, and instinctual needs. This person is action-oriented and grounded.",
            "balanced": "Balanced zones suggest a well-rounded personality integrating intellectual, emotional, and physical aspects of life.",
        }
        if features.zone_category in zone_obs:
            obs.append(zone_obs[features.zone_category])

        # Connectivity observations
        conn_obs = {
            "connected": "Connected writing style indicates logical, systematic thinking. This person processes information sequentially and thinks things through.",
            "disconnected": "Disconnected writing suggests intuitive thinking and creativity. Ideas come in flashes rather than through linear reasoning.",
            "mixed": "Mixed connectivity indicates a versatile thinking style — able to switch between analytical and intuitive modes as needed.",
        }
        if features.connectivity_category in conn_obs:
            obs.append(conn_obs[features.connectivity_category])

        # Spacing observations
        spacing_obs = {
            "wide": "Wide spacing between words indicates a strong need for personal space, independence, and clear boundaries.",
            "narrow": "Narrow spacing suggests a need for closeness and social connection. This person may not enjoy being alone for long.",
            "normal": "Normal word spacing indicates healthy social boundaries — comfortable with both intimacy and independence.",
        }
        if features.spacing_category in spacing_obs:
            obs.append(spacing_obs[features.spacing_category])

        # Margin observations
        margin_obs = {
            "wide": "Wide margins suggest aesthetic sensibility, a need for order, and possibly a guarded approach to engaging with the environment.",
            "narrow": "Narrow margins indicate someone who fills their time and space fully — active, engaged, and possibly afraid of wasting resources.",
            "balanced": "Balanced margins reflect good organizational skills and a harmonious relationship with one's environment.",
            "irregular": "Irregular margins may suggest spontaneity, difficulty with planning, or an artistic temperament that resists structure.",
        }
        if features.margin_category in margin_obs:
            obs.append(margin_obs[features.margin_category])


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    """Clamp a value between low and high."""
    return max(low, min(high, value))
