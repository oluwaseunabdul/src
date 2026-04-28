"""
Trend-Based Gap Scoring Engine for Cochrane-aligned research priority assessment.

This module implements the mathematical formulation for calculating research priority
scores based on publication velocity, citation impact, uncertainty, burden, feasibility,
and equity metrics - aligned with Cochrane priority criteria.

Mathematical Formulation:
-------------------------
Priority Score = w₁·Velocity + w₂·Uncertainty + w₃·Burden + w₄·Feasibility + w₅·Equity

Where:
- Velocity = d²(publications)/dt² (acceleration of publication count)
- Uncertainty = 1 - (systematic_reviews / primary_studies)
- Burden = normalized DALYs or prevalence data
- Feasibility = RCT_availability / total_studies
- Equity = LMIC_representation_score

Default weights (configurable):
- w₁ (Velocity) = 0.25
- w₂ (Uncertainty) = 0.30
- w₃ (Burden) = 0.20
- w₄ (Feasibility) = 0.15
- w₅ (Equity) = 0.10
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any
from enum import Enum

import numpy as np
from scipy import stats

logger = logging.getLogger(__name__)


class TrendPhase(Enum):
    """Phases of research trend evolution."""
    EMERGING = "emerging"  # Low volume, high acceleration
    GROWING = "growing"    # Increasing volume and velocity
    MATURING = "maturing"  # High volume, low acceleration
    DECLINING = "declining"  # Decreasing volume
    STABLE = "stable"      # Consistent output


@dataclass
class PublicationTimeSeries:
    """Time-series data for publication metrics."""
    years: List[int]
    publication_counts: List[int]
    rct_counts: List[int] = field(default_factory=list)
    systematic_review_counts: List[int] = field(default_factory=list)
    citation_counts: List[int] = field(default_factory=list)
    
    def validate(self) -> bool:
        """Validate time series data integrity."""
        if not self.years or not self.publication_counts:
            return False
        if len(self.years) != len(self.publication_counts):
            return False
        if len(self.years) < 3:  # Need minimum 3 points for trend analysis
            logger.warning("Time series has fewer than 3 data points; trends may be unreliable")
        return True


@dataclass
class TrendMetrics:
    """Calculated trend metrics with confidence scores."""
    # Velocity metrics
    velocity: float  # First derivative: d(publications)/dt
    acceleration: float  # Second derivative: d²(publications)/dt²
    velocity_confidence: float  # R² from linear regression
    
    # Citation metrics
    avg_citations: float
    citation_decay_rate: Optional[float]  # Negative = growing impact
    fwci_avg: Optional[float] = None
    
    # Study type ratios
    rct_ratio: float  # RCTs / total studies
    systematic_review_ratio: float  # SRs / total studies
    uncertainty_score: float  # 1 - SR_ratio (higher = more uncertainty)
    
    # Geographic/equity metrics
    lmic_percentage: Optional[float] = None
    country_diversity_index: Optional[float] = None
    
    # Forecasting
    forecast_1yr: Optional[int] = None
    forecast_3yr: Optional[int] = None
    forecast_5yr: Optional[int] = None
    forecast_confidence: Optional[float] = None
    
    # Overall scores
    priority_score: float  # Weighted combination
    trend_phase: TrendPhase
    
    # Metadata
    calculated_at: datetime = field(default_factory=datetime.utcnow)
    data_points: int = 0


@dataclass
class PriorityWeights:
    """Weights for priority score calculation (Cochrane-aligned)."""
    velocity: float = 0.25
    uncertainty: float = 0.30
    burden: float = 0.20
    feasibility: float = 0.15
    equity: float = 0.10
    
    def validate(self) -> bool:
        """Ensure weights sum to 1.0."""
        total = self.velocity + self.uncertainty + self.burden + self.feasibility + self.equity
        return abs(total - 1.0) < 0.01


class TrendScoringEngine:
    """
    Core engine for calculating research priority scores.
    
    Implements Cochrane methodology for evidence gap identification and
    research priority assessment.
    """
    
    def __init__(self, weights: Optional[PriorityWeights] = None):
        """
        Initialize the scoring engine.
        
        Args:
            weights: Custom priority weights. Uses defaults if not provided.
        """
        self.weights = weights or PriorityWeights()
        if not self.weights.validate():
            raise ValueError("Priority weights must sum to 1.0")
    
    def calculate_velocity(
        self,
        years: List[int],
        counts: List[int]
    ) -> Tuple[float, float, float]:
        """
        Calculate publication velocity and acceleration using linear regression.
        
        Args:
            years: List of years
            counts: Publication counts per year
            
        Returns:
            Tuple of (velocity, acceleration, confidence_R2)
            
        Methodology:
        - Velocity: Slope of linear regression (publications/year)
        - Acceleration: Change in slope over time (second derivative)
        - Confidence: R² value indicating fit quality
        """
        if len(years) < 2:
            return 0.0, 0.0, 0.0
        
        x = np.array(years)
        y = np.array(counts)
        
        # Normalize years to prevent numerical instability
        x_normalized = x - x.min()
        
        # Linear regression for velocity (first derivative)
        slope, intercept, r_value, p_value, std_err = stats.linregress(x_normalized, y)
        
        # Calculate acceleration using quadratic fit (second derivative)
        if len(years) >= 3:
            # Fit quadratic: y = ax² + bx + c
            coeffs = np.polyfit(x_normalized, y, 2)
            acceleration = 2 * coeffs[0]  # Second derivative of ax² + bx + c is 2a
        else:
            acceleration = 0.0
        
        velocity = slope
        confidence = r_value ** 2
        
        logger.debug(f"Velocity: {velocity:.2f}, Acceleration: {acceleration:.2f}, R²: {confidence:.2f}")
        
        return velocity, acceleration, confidence
    
    def calculate_uncertainty_score(
        self,
        total_studies: int,
        systematic_reviews: int,
        rcts: int
    ) -> float:
        """
        Calculate uncertainty score based on evidence hierarchy.
        
        Cochrane methodology: Higher uncertainty when few systematic reviews
        exist relative to primary studies.
        
        Args:
            total_studies: Total number of primary studies
            systematic_reviews: Number of systematic reviews/meta-analyses
            rcts: Number of randomized controlled trials
            
        Returns:
            Uncertainty score (0-1), where 1 = maximum uncertainty
        """
        if total_studies == 0:
            return 1.0  # Maximum uncertainty with no evidence
        
        # Ratio of systematic reviews to total studies
        sr_ratio = systematic_reviews / total_studies
        
        # Uncertainty is inverse of SR coverage
        # More SRs = less uncertainty about what we know
        uncertainty = 1.0 - min(sr_ratio, 1.0)
        
        logger.debug(f"Uncertainty score: {uncertainty:.2f} (SR ratio: {sr_ratio:.2f})")
        
        return uncertainty
    
    def calculate_feasibility_score(
        self,
        total_studies: int,
        rcts: int,
        registered_trials: int = 0
    ) -> float:
        """
        Calculate feasibility score for conducting new research.
        
        Higher feasibility when:
        - RCTs already exist (methodology established)
        - Trials are registered (research infrastructure)
        
        Args:
            total_studies: Total studies
            rcts: Number of RCTs
            registered_trials: Number of registered trials (optional)
            
        Returns:
            Feasibility score (0-1)
        """
        if total_studies == 0:
            return 0.0
        
        # Base feasibility from RCT availability
        rct_ratio = rcts / total_studies
        
        # Bonus for trial registration (research infrastructure)
        registration_bonus = 0.0
        if total_studies > 0 and registered_trials > 0:
            registration_bonus = min(registered_trials / total_studies, 0.2) * 0.5
        
        feasibility = min(rct_ratio + registration_bonus, 1.0)
        
        logger.debug(f"Feasibility score: {feasibility:.2f}")
        
        return feasibility
    
    def calculate_equity_score(
        self,
        lmic_studies: int,
        total_studies: int,
        country_diversity_index: Optional[float] = None
    ) -> float:
        """
        Calculate equity score based on LMIC representation.
        
        Cochrane equity criterion: Research should address global health needs,
        not just high-income country priorities.
        
        Args:
            lmic_studies: Studies conducted in Low/Middle-Income Countries
            total_studies: Total studies
            country_diversity_index: Shannon diversity index of countries (optional)
            
        Returns:
            Equity score (0-1)
        """
        if total_studies == 0:
            return 0.0
        
        # Base score from LMIC representation
        lmic_ratio = lmic_studies / total_studies
        
        # Ideal LMIC representation varies by topic, but 20-40% is often reasonable
        # Score peaks around 30% LMIC representation
        optimal_lmic_ratio = 0.30
        if lmic_ratio <= optimal_lmic_ratio:
            equity_base = lmic_ratio / optimal_lmic_ratio
        else:
            # Slight penalty for very high LMIC ratio (may indicate neglect elsewhere)
            equity_base = 1.0 - ((lmic_ratio - optimal_lmic_ratio) * 0.5)
        
        # Diversity bonus
        diversity_bonus = 0.0
        if country_diversity_index is not None:
            # Normalize diversity index (typically 0-3 for most topics)
            diversity_bonus = min(country_diversity_index / 3.0, 1.0) * 0.2
        
        equity = min(equity_base + diversity_bonus, 1.0)
        
        logger.debug(f"Equity score: {equity:.2f} (LMIC ratio: {lmic_ratio:.2f})")
        
        return equity
    
    def determine_trend_phase(
        self,
        velocity: float,
        acceleration: float,
        avg_publications: float
    ) -> TrendPhase:
        """
        Determine the phase of research trend evolution.
        
        Args:
            velocity: Publication velocity (studies/year)
            acceleration: Change in velocity
            avg_publications: Average annual publication count
            
        Returns:
            TrendPhase enum value
        """
        # Thresholds (configurable based on domain)
        low_volume = avg_publications < 10
        high_volume = avg_publications > 50
        
        if low_volume and acceleration > 2:
            return TrendPhase.EMERGING
        elif velocity > 0 and acceleration > 0:
            return TrendPhase.GROWING
        elif high_volume and abs(acceleration) < 1:
            return TrendPhase.MATURING
        elif velocity < 0:
            return TrendPhase.DECLINING
        else:
            return TrendPhase.STABLE
    
    def calculate_priority_score(
        self,
        velocity_normalized: float,
        uncertainty: float,
        burden: float,
        feasibility: float,
        equity: float
    ) -> float:
        """
        Calculate overall research priority score.
        
        Formula: Priority = w₁·Velocity + w₂·Uncertainty + w₃·Burden + w₄·Feasibility + w₅·Equity
        
        All inputs should be normalized to 0-1 scale.
        
        Args:
            velocity_normalized: Normalized velocity (0-1)
            uncertainty: Uncertainty score (0-1)
            burden: Disease burden score (0-1)
            feasibility: Feasibility score (0-1)
            equity: Equity score (0-1)
            
        Returns:
            Priority score (0-1)
        """
        priority = (
            self.weights.velocity * velocity_normalized +
            self.weights.uncertainty * uncertainty +
            self.weights.burden * burden +
            self.weights.feasibility * feasibility +
            self.weights.equity * equity
        )
        
        logger.info(f"Priority score: {priority:.3f}")
        logger.debug(f"  Velocity contrib: {self.weights.velocity * velocity_normalized:.3f}")
        logger.debug(f"  Uncertainty contrib: {self.weights.uncertainty * uncertainty:.3f}")
        logger.debug(f"  Burden contrib: {self.weights.burden * burden:.3f}")
        logger.debug(f"  Feasibility contrib: {self.weights.feasibility * feasibility:.3f}")
        logger.debug(f"  Equity contrib: {self.weights.equity * equity:.3f}")
        
        return priority
    
    def analyze_trend(
        self,
        time_series: PublicationTimeSeries,
        burden_score: float = 0.5,
        lmic_studies: int = 0,
        country_diversity_index: Optional[float] = None,
        registered_trials: int = 0
    ) -> TrendMetrics:
        """
        Perform comprehensive trend analysis.
        
        This is the main entry point for analyzing research trends and
        calculating priority scores.
        
        Args:
            time_series: Publication time-series data
            burden_score: External disease burden score (0-1)
            lmic_studies: Number of LMIC studies
            country_diversity_index: Country diversity metric
            registered_trials: Number of registered trials
            
        Returns:
            TrendMetrics with all calculated scores
        """
        if not time_series.validate():
            raise ValueError("Invalid time series data")
        
        # Calculate velocity and acceleration
        velocity, acceleration, velocity_confidence = self.calculate_velocity(
            time_series.years,
            time_series.publication_counts
        )
        
        # Calculate study type ratios
        total_studies = sum(time_series.publication_counts)
        total_rcts = sum(time_series.rct_counts) if time_series.rct_counts else 0
        total_srs = sum(time_series.systematic_review_counts) if time_series.systematic_review_counts else 0
        
        rct_ratio = total_rcts / total_studies if total_studies > 0 else 0
        sr_ratio = total_srs / total_studies if total_studies > 0 else 0
        uncertainty = self.calculate_uncertainty_score(total_studies, total_srs, total_rcts)
        
        # Calculate feasibility
        feasibility = self.calculate_feasibility_score(
            total_studies, total_rcts, registered_trials
        )
        
        # Calculate equity
        equity = self.calculate_equity_score(
            lmic_studies, total_studies, country_diversity_index
        )
        
        # Normalize velocity to 0-1 scale for scoring
        max_velocity = max(abs(velocity), 1)  # Avoid division by zero
        velocity_normalized = min((velocity + max_velocity) / (2 * max_velocity), 1.0)
        
        # Calculate priority score
        priority_score = self.calculate_priority_score(
            velocity_normalized,
            uncertainty,
            burden_score,
            feasibility,
            equity
        )
        
        # Determine trend phase
        avg_pubs = np.mean(time_series.publication_counts)
        trend_phase = self.determine_trend_phase(velocity, acceleration, avg_pubs)
        
        # Simple forecasting (linear extrapolation)
        last_count = time_series.publication_counts[-1]
        forecast_1yr = max(0, int(last_count + velocity))
        forecast_3yr = max(0, int(last_count + velocity * 3 + acceleration * 3))
        forecast_5yr = max(0, int(last_count + velocity * 5 + acceleration * 10))
        
        # Citation metrics
        avg_citations = np.mean(time_series.citation_counts) if time_series.citation_counts else 0
        
        return TrendMetrics(
            velocity=velocity,
            acceleration=acceleration,
            velocity_confidence=velocity_confidence,
            avg_citations=avg_citations,
            citation_decay_rate=None,  # Would need temporal citation data
            rct_ratio=rct_ratio,
            systematic_review_ratio=sr_ratio,
            uncertainty_score=uncertainty,
            lmic_percentage=(lmic_studies / total_studies * 100) if total_studies > 0 else None,
            country_diversity_index=country_diversity_index,
            forecast_1yr=forecast_1yr,
            forecast_3yr=forecast_3yr,
            forecast_5yr=forecast_5yr,
            forecast_confidence=velocity_confidence,
            priority_score=priority_score,
            trend_phase=trend_phase,
            data_points=len(time_series.years)
        )
    
    def detect_concept_drift(
        self,
        concepts_year_1: Dict[str, int],
        concepts_year_2: Dict[str, int]
    ) -> Tuple[float, List[str], List[str]]:
        """
        Detect concept drift between two time periods.
        
        Useful for identifying emerging subtopics or terminology shifts.
        
        Args:
            concepts_year_1: Concept frequencies in period 1
            concepts_year_2: Concept frequencies in period 2
            
        Returns:
            Tuple of (drift_score, emerging_concepts, declining_concepts)
        """
        all_concepts = set(concepts_year_1.keys()) | set(concepts_year_2.keys())
        
        if not all_concepts:
            return 0.0, [], []
        
        # Calculate cosine similarity between concept vectors
        vec1 = np.array([concepts_year_1.get(c, 0) for c in all_concepts])
        vec2 = np.array([concepts_year_2.get(c, 0) for c in all_concepts])
        
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        
        if norm1 == 0 or norm2 == 0:
            similarity = 0.0
        else:
            similarity = np.dot(vec1, vec2) / (norm1 * norm2)
        
        drift_score = 1.0 - similarity
        
        # Identify emerging and declining concepts
        emerging = []
        declining = []
        
        for concept in all_concepts:
            count1 = concepts_year_1.get(concept, 0)
            count2 = concepts_year_2.get(concept, 0)
            
            if count1 == 0 and count2 > 0:
                emerging.append(concept)
            elif count2 == 0 and count1 > 0:
                declining.append(concept)
            elif count1 > 0:
                change_rate = (count2 - count1) / count1
                if change_rate > 0.5:  # 50% increase
                    emerging.append(concept)
                elif change_rate < -0.5:  # 50% decrease
                    declining.append(concept)
        
        logger.info(f"Concept drift score: {drift_score:.2f}")
        logger.debug(f"Emerging concepts: {emerging}")
        logger.debug(f"Declining concepts: {declining}")
        
        return drift_score, emerging, declining


# Convenience function for quick priority assessment
def assess_research_priority(
    years: List[int],
    publication_counts: List[int],
    rct_counts: Optional[List[int]] = None,
    sr_counts: Optional[List[int]] = None,
    burden_score: float = 0.5,
    lmic_percentage: float = 0.0,
    weights: Optional[PriorityWeights] = None
) -> TrendMetrics:
    """
    Quick assessment of research priority.
    
    Args:
        years: List of years
        publication_counts: Publications per year
        rct_counts: RCTs per year (optional)
        sr_counts: Systematic reviews per year (optional)
        burden_score: Disease burden (0-1)
        lmic_percentage: Percentage of LMIC studies
        weights: Custom priority weights
        
    Returns:
        TrendMetrics with priority score
    """
    engine = TrendScoringEngine(weights)
    
    time_series = PublicationTimeSeries(
        years=years,
        publication_counts=publication_counts,
        rct_counts=rct_counts or [],
        systematic_review_counts=sr_counts or []
    )
    
    return engine.analyze_trend(
        time_series=time_series,
        burden_score=burden_score,
        lmic_studies=int(sum(publication_counts) * lmic_percentage / 100)
    )
