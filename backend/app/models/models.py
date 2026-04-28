"""
SQLAlchemy ORM models for the Publish or Perish application.

Models include:
- User: Authentication and user management
- Query: Saved search queries with filters
- SearchResult: Individual publication records from APIs
- Workspace: Collaborative research workspaces
- PicoSession: PICO/PECO builder sessions
- TrendMetric: Time-series metrics for trend analysis
- GapMatrix: Evidence gap matrix configurations
"""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional, List, Dict, Any

from sqlalchemy import (
    String,
    Integer,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    Text,
    JSON,
    Index,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.session import Base


class User(Base):
    """User model with role-based access control."""

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    institution: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    # Role-based access: guest, researcher, institutional, admin
    role: Mapped[str] = mapped_column(
        String(50), default="researcher", nullable=False
    )
    
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    
    # API keys stored encrypted (user-provided)
    openalex_api_key: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    pubmed_api_key: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    semantic_scholar_api_key: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
    last_login: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    queries: Mapped[List["Query"]] = relationship("Query", back_populates="user", cascade="all, delete-orphan")
    workspaces: Mapped[List["Workspace"]] = relationship("Workspace", back_populates="owner", cascade="all, delete-orphan")
    pico_sessions: Mapped[List["PicoSession"]] = relationship("PicoSession", back_populates="user", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index("ix_users_email", "email"),
        Index("ix_users_role", "role"),
    )


class Query(Base):
    """Saved search query with unified filters across multiple sources."""

    __tablename__ = "queries"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    workspace_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("workspaces.id", ondelete="SET NULL"), nullable=True, index=True
    )
    
    # Query metadata
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Search terms (PICO components)
    population: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    intervention: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    comparator: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    outcome: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    study_design: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Filters
    date_from: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    date_to: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    min_citations: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    publication_types: Mapped[Optional[List[str]]] = mapped_column(JSON, nullable=True)
    languages: Mapped[Optional[List[str]]] = mapped_column(JSON, nullable=True)
    
    # Data sources to query
    sources: Mapped[Optional[List[str]]] = mapped_column(JSON, nullable=True)
    
    # Search string (for export/reproduction)
    search_string: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
    last_executed: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="queries")
    results: Mapped[List["SearchResult"]] = relationship(
        "SearchResult", back_populates="query", cascade="all, delete-orphan"
    )
    
    __table_args__ = (
        Index("ix_queries_user_id", "user_id"),
        Index("ix_queries_created_at", "created_at"),
    )


class SearchResult(Base):
    """Individual publication record from external APIs."""

    __tablename__ = "search_results"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    query_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("queries.id", ondelete="CASCADE"), nullable=False, index=True
    )
    
    # Source identification
    source: Mapped[str] = mapped_column(
        String(50), nullable=False  # openalex, crossref, pubmed, etc.
    )
    source_id: Mapped[str] = mapped_column(String(255), nullable=False)  # External ID
    
    # DOI for deduplication across sources
    doi: Mapped[Optional[str]] = mapped_column(String(255), index=True, nullable=True)
    
    # Bibliographic data
    title: Mapped[str] = mapped_column(Text, nullable=False)
    abstract: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Authors (stored as JSON for flexibility)
    authors: Mapped[Optional[List[Dict[str, Any]]]] = mapped_column(JSONB, nullable=True)
    
    # Publication details
    journal: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    publisher: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    volume: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    issue: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    pages: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    # Temporal
    publication_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    
    # Citation metrics
    citation_count: Mapped[Optional[int]] = mapped_column(Integer, default=0, nullable=True)
    reference_count: Mapped[Optional[int]] = mapped_column(Integer, default=0, nullable=True)
    
    # Impact metrics (calculated or from source)
    fwci: Mapped[Optional[float]] = mapped_column(Float, nullable=True)  # Field-Weighted Citation Impact
    h_index: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    i10_index: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    
    # Journal quartile (if available)
    journal_quartile: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    
    # Study type classification
    study_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # RCT, meta-analysis, etc.
    is_rct: Mapped[bool] = mapped_column(Boolean, default=False, nullable=True)
    is_systematic_review: Mapped[bool] = mapped_column(Boolean, default=False, nullable=True)
    
    # Geographic data
    countries: Mapped[Optional[List[str]]] = mapped_column(JSONB, nullable=True)
    is_lmic_study: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    
    # Semantic clustering
    concepts: Mapped[Optional[List[str]]] = mapped_column(JSONB, nullable=True)
    mesh_terms: Mapped[Optional[List[str]]] = mapped_column(JSONB, nullable=True)
    
    # Full raw data from API (for debugging/reprocessing)
    raw_data: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    
    # Relationships
    query: Mapped["Query"] = relationship("Query", back_populates="results")
    
    __table_args__ = (
        UniqueConstraint("source", "source_id", name="uq_source_source_id"),
        Index("ix_search_results_doi", "doi"),
        Index("ix_search_results_year", "year"),
        Index("ix_search_results_publication_date", "publication_date"),
        Index("ix_search_results_citation_count", "citation_count"),
    )


class Workspace(Base):
    """Collaborative workspace for organizing queries and results."""

    __tablename__ = "workspaces"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    owner_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Collaboration settings
    is_public: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_collaborative: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    
    # Version control
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
    
    # Relationships
    owner: Mapped["User"] = relationship("User", back_populates="workspaces")
    queries: Mapped[List["Query"]] = relationship("Query", back_populates="workspace")
    members: Mapped[List["WorkspaceMember"]] = relationship(
        "WorkspaceMember", back_populates="workspace", cascade="all, delete-orphan"
    )
    
    __table_args__ = (
        Index("ix_workspaces_owner_id", "owner_id"),
        Index("ix_workspaces_is_public", "is_public"),
    )


class WorkspaceMember(Base):
    """Workspace membership for collaboration."""

    __tablename__ = "workspace_members"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    
    # Role within workspace: viewer, editor, admin
    role: Mapped[str] = mapped_column(String(50), default="viewer", nullable=False)
    
    # Timestamps
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    
    # Relationships
    workspace: Mapped["Workspace"] = relationship("Workspace", back_populates="members")
    user: Mapped["User"] = relationship("User")
    
    __table_args__ = (
        UniqueConstraint("workspace_id", "user_id", name="uq_workspace_user"),
    )


class PicoSession(Base):
    """PICO/PECO builder session with Cochrane schema validation."""

    __tablename__ = "pico_sessions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    query_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("queries.id", ondelete="SET NULL"), nullable=True, index=True
    )
    
    # PICO components (structured)
    population: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    intervention: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    comparator: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    outcome: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    
    # Additional PECO elements (for exposure studies)
    exposure: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    
    # MeSH/Emtree mappings
    mesh_terms: Mapped[Optional[List[Dict[str, str]]]] = mapped_column(JSONB, nullable=True)
    emtree_terms: Mapped[Optional[List[Dict[str, str]]]] = mapped_column(JSONB, nullable=True)
    
    # Validation status
    is_validated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    validation_errors: Mapped[Optional[List[str]]] = mapped_column(JSONB, nullable=True)
    
    # Generated search strings
    pubmed_search: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    embase_search: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    cochrane_search: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Cochrane priority criteria scores
    burden_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    uncertainty_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    feasibility_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    equity_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    priority_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
    
    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="pico_sessions")
    query: Mapped["Query"] = relationship("Query")
    
    __table_args__ = (
        Index("ix_pico_sessions_user_id", "user_id"),
        Index("ix_pico_sessions_priority_score", "priority_score"),
    )


class TrendMetric(Base):
    """Time-series metrics for trend analysis and forecasting."""

    __tablename__ = "trend_metrics"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    query_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("queries.id", ondelete="CASCADE"), nullable=False, index=True
    )
    pico_session_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("pico_sessions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    
    # Time period
    year: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    month: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    
    # Publication counts
    publication_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    rct_count: Mapped[int] = mapped_column(Integer, default=0, nullable=True)
    systematic_review_count: Mapped[int] = mapped_column(Integer, default=0, nullable=True)
    
    # Citation metrics
    total_citations: Mapped[int] = mapped_column(Integer, default=0, nullable=True)
    avg_citations: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    fwci_avg: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    
    # Velocity calculations (first and second derivatives)
    velocity: Mapped[Optional[float]] = mapped_column(Float, nullable=True)  # d(publications)/dt
    acceleration: Mapped[Optional[float]] = mapped_column(Float, nullable=True)  # d²(publications)/dt²
    
    # Concept drift indicators
    concept_drift_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    new_concepts_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    
    # Geographic distribution
    country_distribution: Mapped[Optional[Dict[str, int]]] = mapped_column(JSONB, nullable=True)
    lmic_percentage: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    
    # Forecasting (Prophet/LSTM predictions)
    forecast_1yr: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    forecast_3yr: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    forecast_5yr: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    forecast_confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
    
    __table_args__ = (
        UniqueConstraint("query_id", "year", "month", name="uq_query_year_month"),
        Index("ix_trend_metrics_year", "year"),
        Index("ix_trend_metrics_velocity", "velocity"),
    )


class GapMatrix(Base):
    """Evidence gap matrix configuration and results."""

    __tablename__ = "gap_matrices"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    query_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("queries.id", ondelete="CASCADE"), nullable=False, index=True
    )
    pico_session_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("pico_sessions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    
    # Matrix dimensions
    x_dimension: Mapped[str] = mapped_column(String(50), nullable=False)  # intervention, population, outcome
    y_dimension: Mapped[str] = mapped_column(String(50), nullable=False)
    
    # Matrix size
    x_categories: Mapped[Optional[List[str]]] = mapped_column(JSONB, nullable=True)
    y_categories: Mapped[Optional[List[str]]] = mapped_column(JSONB, nullable=True)
    
    # Cell data (study counts, citations, etc.)
    cell_data: Mapped[Optional[Dict[str, Dict[str, Any]]]] = mapped_column(JSONB, nullable=True)
    
    # Gap analysis
    underexplored_cells: Mapped[Optional[List[Dict[str, Any]]]] = mapped_column(JSONB, nullable=True)
    gap_scores: Mapped[Optional[Dict[str, float]]] = mapped_column(JSONB, nullable=True)
    
    # Visualization settings
    color_scheme: Mapped[Optional[str]] = mapped_column(String(50), default="viridis", nullable=True)
    threshold_low: Mapped[Optional[int]] = mapped_column(Integer, default=5, nullable=True)
    threshold_high: Mapped[Optional[int]] = mapped_column(Integer, default=20, nullable=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
    
    __table_args__ = (
        Index("ix_gap_matrices_query_id", "query_id"),
        Index("ix_gap_matrices_dimensions", "x_dimension", "y_dimension"),
    )


# Import all models to ensure they're registered with SQLAlchemy
__all__ = [
    "User",
    "Query",
    "SearchResult",
    "Workspace",
    "WorkspaceMember",
    "PicoSession",
    "TrendMetric",
    "GapMatrix",
]
