"""
PICO/PECO Builder Service for Cochrane-aligned systematic review question formulation.

This module provides:
- Structured PICO/PECO element parsing
- MeSH/Emtree term mapping
- Cochrane schema validation
- Search string generation for multiple databases
"""

import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum

logger = logging.getLogger(__name__)


class StudyType(Enum):
    """Types of studies for PICO formulation."""
    RCT = "randomized_controlled_trial"
    COHORT = "cohort_study"
    CASE_CONTROL = "case_control_study"
    CROSS_SECTIONAL = "cross_sectional_study"
    SYSTEMATIC_REVIEW = "systematic_review"
    META_ANALYSIS = "meta_analysis"
    QUALITATIVE = "qualitative_study"
    MIXED_METHODS = "mixed_methods"


@dataclass
class PicoElement:
    """Structured PICO element with controlled vocabulary mappings."""
    # Free-text description
    concept: str
    
    # Synonyms and related terms
    synonyms: List[str] = field(default_factory=list)
    
    # Controlled vocabulary
    mesh_terms: List[Dict[str, str]] = field(default_factory=list)  # [{id, descriptor}]
    emtree_terms: List[Dict[str, str]] = field(default_factory=list)
    
    # Exclusions (for search strategy)
    exclusions: List[str] = field(default_factory=list)
    
    # Filters (age, sex, etc.)
    filters: Dict[str, Any] = field(default_factory=dict)
    
    # Validation status
    is_validated: bool = False
    validation_notes: List[str] = field(default_factory=list)


@dataclass
class PicoSession:
    """Complete PICO/PECO session."""
    # Core PICO elements
    population: Optional[PicoElement] = None
    intervention: Optional[PicoElement] = None
    comparator: Optional[PicoElement] = None
    outcome: Optional[PicoElement] = None
    
    # For exposure studies (PECO)
    exposure: Optional[PicoElement] = None
    
    # Additional specifications
    study_designs: List[StudyType] = field(default_factory=list)
    time_frame: Optional[str] = None
    setting: Optional[str] = None
    
    # Generated search strings
    pubmed_search: Optional[str] = None
    embase_search: Optional[str] = None
    cochrane_search: Optional[str] = None
    scopus_search: Optional[str] = None
    
    # Validation
    is_complete: bool = False
    validation_errors: List[str] = field(default_factory=list)


class PicoMapper:
    """
    Maps PICO elements to controlled vocabulary and generates search strategies.
    
    Cochrane Handbook alignment:
    - Chapter 3: Defining the review question
    - Chapter 4: Searching for and selecting studies
    """
    
    # Common MeSH term mappings (simplified example - would use API in production)
    MESH_MAPPINGS = {
        "diabetes": {"id": "D003924", "descriptor": "Diabetes Mellitus"},
        "hypertension": {"id": "D006973", "descriptor": "Hypertension"},
        "cancer": {"id": "D009369", "descriptor": "Neoplasms"},
        "depression": {"id": "D003866", "descriptor": "Depression"},
        "obesity": {"id": "D009765", "descriptor": "Obesity"},
        "smoking": {"id": "D012822", "descriptor": "Smoking"},
        "exercise": {"id": "D005227", "descriptor": "Exercise"},
        "diet": {"id": "D003928", "descriptor": "Diet"},
    }
    
    # Study design filters for PubMed
    STUDY_DESIGN_FILTERS = {
        StudyType.RCT: '"randomized controlled trial"[Publication Type] OR "controlled clinical trial"[Publication Type] OR randomized[tiab] OR placebo[tiab]',
        StudyType.COHORT: '"cohort studies"[Mesh] OR cohort[tiab] OR longitudinal[tiab]',
        StudyType.CASE_CONTROL: '"case-control studies"[Mesh] OR "case control"[tiab] OR casecontrol[tiab]',
        StudyType.SYSTEMATIC_REVIEW: '"systematic review"[Publication Type] OR "meta-analysis"[Publication Type]',
        StudyType.META_ANALYSIS: '"meta-analysis"[Publication Type] OR "meta analysis"[tiab]',
    }
    
    def __init__(self):
        """Initialize the PICO mapper."""
        pass
    
    def map_to_mesh(self, concept: str) -> List[Dict[str, str]]:
        """
        Map a concept to MeSH terms.
        
        In production, this would call the MeSH API or use a local ontology.
        
        Args:
            concept: Free-text concept
            
        Returns:
            List of MeSH term dictionaries
        """
        concept_lower = concept.lower()
        matched_terms = []
        
        # Simple keyword matching (would be more sophisticated in production)
        for keyword, mesh_data in self.MESH_MAPPINGS.items():
            if keyword in concept_lower:
                matched_terms.append(mesh_data)
        
        if not matched_terms:
            logger.info(f"No MeSH terms found for concept: {concept}")
        
        return matched_terms
    
    def map_to_emtree(self, concept: str) -> List[Dict[str, str]]:
        """
        Map a concept to Emtree terms (Embase).
        
        In production, this would call the Emtree API.
        
        Args:
            concept: Free-text concept
            
        Returns:
            List of Emtree term dictionaries
        """
        # Placeholder - would integrate with Embase API
        logger.debug(f"Emtree mapping requested for: {concept}")
        return []
    
    def generate_synonyms(self, concept: str) -> List[str]:
        """
        Generate synonyms for a concept.
        
        In production, this could use:
        - UMLS Metathesaurus
        - WordNet
        - LLM-based expansion
        
        Args:
            concept: Free-text concept
            
        Returns:
            List of synonym strings
        """
        # Simple rules-based expansion (would be more sophisticated in production)
        synonyms = [concept]
        
        # Common expansions
        expansions = {
            "RCT": "randomized controlled trial",
            "MI": "myocardial infarction",
            "CVD": "cardiovascular disease",
            "T2DM": "type 2 diabetes mellitus",
        }
        
        for abbr, full in expansions.items():
            if abbr in concept.upper():
                synonyms.append(full)
        
        # Add plural/singular variants
        if concept.endswith("s"):
            synonyms.append(concept[:-1])
        elif not concept.endswith("s"):
            synonyms.append(concept + "s")
        
        return list(set(synonyms))  # Remove duplicates
    
    def validate_pico_element(
        self,
        element: PicoElement,
        element_type: str
    ) -> Tuple[bool, List[str]]:
        """
        Validate a PICO element against Cochrane schema.
        
        Args:
            element: PICO element to validate
            element_type: Type of element (population, intervention, etc.)
            
        Returns:
            Tuple of (is_valid, list of validation errors)
        """
        errors = []
        
        # Required field check
        if not element.concept or len(element.concept.strip()) < 2:
            errors.append(f"{element_type.capitalize()} concept is too short")
        
        # Check for controlled vocabulary mapping
        if not element.mesh_terms and element_type in ["population", "intervention"]:
            errors.append(f"No MeSH terms mapped for {element_type}")
        
        # Check for contradictions
        if element.exclusions:
            for exclusion in element.exclusions:
                if exclusion.lower() in element.concept.lower():
                    errors.append(f"Exclusion '{exclusion}' contradicts concept '{element.concept}'")
        
        is_valid = len(errors) == 0
        element.is_validated = is_valid
        element.validation_notes = errors
        
        return is_valid, errors
    
    def validate_pico_session(self, session: PicoSession) -> Tuple[bool, List[str]]:
        """
        Validate complete PICO session.
        
        Cochrane methodology requires:
        - Clearly defined population
        - Specified intervention/exposure
        - Defined outcomes
        - Appropriate study designs
        
        Args:
            session: PICO session to validate
            
        Returns:
            Tuple of (is_valid, list of validation errors)
        """
        errors = []
        
        # Population is required
        if not session.population:
            errors.append("Population must be specified")
        else:
            _, pop_errors = self.validate_pico_element(session.population, "population")
            errors.extend(pop_errors)
        
        # Intervention or exposure required
        if not session.intervention and not session.exposure:
            errors.append("Either intervention or exposure must be specified")
        else:
            if session.intervention:
                _, int_errors = self.validate_pico_element(session.intervention, "intervention")
                errors.extend(int_errors)
            if session.exposure:
                _, exp_errors = self.validate_pico_element(session.exposure, "exposure")
                errors.extend(exp_errors)
        
        # Outcomes recommended
        if not session.outcome:
            errors.append("Outcomes should be specified for systematic reviews")
        
        # At least one study design
        if not session.study_designs:
            errors.append("At least one study design should be specified")
        
        session.is_complete = len(errors) == 0
        session.validation_errors = errors
        
        return session.is_complete, errors
    
    def build_pubmed_search(self, session: PicoSession) -> str:
        """
        Build PubMed search string from PICO elements.
        
        Follows Cochrane search strategy guidelines:
        - Combine synonyms with OR
        - Combine PICO elements with AND
        - Apply study design filters
        
        Args:
            session: Validated PICO session
            
        Returns:
            PubMed search string
        """
        search_parts = []
        
        # Population block
        if session.population:
            pop_terms = [session.population.concept] + session.population.synonyms
            pop_mesh = [f'"{term["descriptor"]}"[Mesh]' for term in session.population.mesh_terms]
            pop_search = " OR ".join(pop_terms + pop_mesh)
            if pop_search:
                search_parts.append(f"({pop_search})")
        
        # Intervention block
        if session.intervention:
            int_terms = [session.intervention.concept] + session.intervention.synonyms
            int_mesh = [f'"{term["descriptor"]}"[Mesh]' for term in session.intervention.mesh_terms]
            int_search = " OR ".join(int_terms + int_mesh)
            if int_search:
                search_parts.append(f"({int_search})")
        
        # Outcome block (optional, often not included in search)
        if session.outcome and session.outcome.concept:
            out_terms = [session.outcome.concept] + session.outcome.synonyms
            out_search = " OR ".join(out_terms)
            if out_search:
                search_parts.append(f"({out_search})")
        
        # Study design filter
        if session.study_designs:
            design_filters = []
            for design in session.study_designs:
                if design in self.STUDY_DESIGN_FILTERS:
                    design_filters.append(self.STUDY_DESIGN_FILTERS[design])
            if design_filters:
                search_parts.append(f"({' OR '.join(design_filters)})")
        
        # Combine with AND
        pubmed_search = " AND ".join(search_parts)
        session.pubmed_search = pubmed_search
        
        logger.info(f"Generated PubMed search: {pubmed_search[:200]}...")
        
        return pubmed_search
    
    def build_embase_search(self, session: PicoSession) -> str:
        """
        Build Embase search string from PICO elements.
        
        Similar to PubMed but uses Emtree terms and Embase syntax.
        
        Args:
            session: PICO session
            
        Returns:
            Embase search string
        """
        # Placeholder - would implement Embase-specific syntax
        logger.debug("Building Embase search...")
        session.embase_search = "# Embase search would be generated here"
        return session.embase_search
    
    def build_cochrane_search(self, session: PicoSession) -> str:
        """
        Build Cochrane Central search string.
        
        Cochrane Central uses simplified syntax without field tags.
        
        Args:
            session: PICO session
            
        Returns:
            Cochrane Central search string
        """
        search_parts = []
        
        if session.population:
            search_parts.append(session.population.concept)
        if session.intervention:
            search_parts.append(session.intervention.concept)
        if session.outcome:
            search_parts.append(session.outcome.concept)
        
        cochrane_search = " AND ".join(search_parts)
        session.cochrane_search = cochrane_search
        
        return cochrane_search
    
    def create_pico_from_text(self, text: str) -> PicoSession:
        """
        Create PICO session from free-text research question.
        
        In production, this could use NLP or LLM to extract PICO elements.
        
        Args:
            text: Free-text research question
            
        Returns:
            PicoSession with extracted elements
        """
        session = PicoSession()
        
        # Simple heuristic extraction (would use NLP in production)
        text_lower = text.lower()
        
        # Detect population indicators
        pop_indicators = ["patients with", "adults with", "children with", "people with", "in patients"]
        for indicator in pop_indicators:
            if indicator in text_lower:
                # Extract concept after indicator
                idx = text_lower.find(indicator)
                concept = text[idx + len(indicator):].strip().split(".")[0]
                session.population = PicoElement(concept=concept)
                session.population.synonyms = self.generate_synonyms(concept)
                session.population.mesh_terms = self.map_to_mesh(concept)
                break
        
        # Detect intervention indicators
        int_indicators = ["treated with", "using", "intervention:", "received"]
        for indicator in int_indicators:
            if indicator in text_lower:
                idx = text_lower.find(indicator)
                concept = text[idx + len(indicator):].strip().split(".")[0].split(" compared")[0]
                session.intervention = PicoElement(concept=concept)
                session.intervention.synonyms = self.generate_synonyms(concept)
                session.intervention.mesh_terms = self.map_to_mesh(concept)
                break
        
        # Detect outcome indicators
        out_indicators = ["outcome:", "measured by", "assess", "evaluate"]
        for indicator in out_indicators:
            if indicator in text_lower:
                idx = text_lower.find(indicator)
                concept = text[idx + len(indicator):].strip().split(".")[0]
                session.outcome = PicoElement(concept=concept)
                session.outcome.synonyms = self.generate_synonyms(concept)
                break
        
        # Default to including RCTs and systematic reviews
        session.study_designs = [StudyType.RCT, StudyType.SYSTEMATIC_REVIEW, StudyType.META_ANALYSIS]
        
        # Validate
        self.validate_pico_session(session)
        
        # Generate search strings
        if session.is_complete:
            self.build_pubmed_search(session)
            self.build_embase_search(session)
            self.build_cochrane_search(session)
        
        return session


# Convenience function
def parse_research_question(question: str) -> PicoSession:
    """
    Parse a research question into structured PICO format.
    
    Args:
        question: Free-text research question
        
    Returns:
        PicoSession with parsed elements
    """
    mapper = PicoMapper()
    return mapper.create_pico_from_text(question)
