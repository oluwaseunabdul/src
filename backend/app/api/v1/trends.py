"""
Trend Analysis API endpoints.

Provides publication velocity, citation impact analysis, and research priority scoring.
"""

from typing import List, Optional, Dict, Any
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.trend_engine import (
    TrendScoringEngine,
    PublicationTimeSeries,
    PriorityWeights,
    assess_research_priority,
)

router = APIRouter()


class TrendAnalysisRequest(BaseModel):
    """Request for trend analysis."""
    query_id: Optional[UUID] = None
    years: List[int] = Field(..., description="Years for time series")
    publication_counts: List[int] = Field(..., description="Publications per year")
    rct_counts: Optional[List[int]] = None
    sr_counts: Optional[List[int]] = None
    burden_score: float = Field(default=0.5, ge=0, le=1)
    lmic_percentage: float = Field(default=0, ge=0, le=100)


class TrendAnalysisResponse(BaseModel):
    """Trend analysis results."""
    velocity: float
    acceleration: float
    velocity_confidence: float
    priority_score: float
    trend_phase: str
    uncertainty_score: float
    feasibility_score: float
    equity_score: float
    forecast_1yr: Optional[int]
    forecast_3yr: Optional[int]
    forecast_5yr: Optional[int]


@router.post("/analyze", response_model=TrendAnalysisResponse, tags=["Trend Analysis"])
async def analyze_trends(request: TrendAnalysisRequest):
    """
    Analyze publication trends and calculate research priority score.
    
    Implements Cochrane methodology for evidence gap identification.
    """
    try:
        result = assess_research_priority(
            years=request.years,
            publication_counts=request.publication_counts,
            rct_counts=request.rct_counts,
            sr_counts=request.sr_counts,
            burden_score=request.burden_score,
            lmic_percentage=request.lmic_percentage,
        )
        
        return TrendAnalysisResponse(
            velocity=result.velocity,
            acceleration=result.acceleration,
            velocity_confidence=result.velocity_confidence,
            priority_score=result.priority_score,
            trend_phase=result.trend_phase.value,
            uncertainty_score=result.uncertainty_score,
            feasibility_score=0.0,  # Would calculate from RCT ratio
            equity_score=0.0,  # Would calculate from LMIC data
            forecast_1yr=result.forecast_1yr,
            forecast_3yr=result.forecast_3yr,
            forecast_5yr=result.forecast_5yr,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/priority-criteria", tags=["Trend Analysis"])
async def get_priority_criteria():
    """Get Cochrane priority criteria weights."""
    weights = PriorityWeights()
    return {
        "criteria": {
            "velocity": {"weight": weights.velocity, "description": "Publication acceleration"},
            "uncertainty": {"weight": weights.uncertainty, "description": "Lack of systematic reviews"},
            "burden": {"weight": weights.burden, "description": "Disease burden"},
            "feasibility": {"weight": weights.feasibility, "description": "RCT availability"},
            "equity": {"weight": weights.equity, "description": "LMIC representation"},
        }
    }
