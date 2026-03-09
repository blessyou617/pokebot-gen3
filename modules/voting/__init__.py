# Voting Module

from .detector import (
    CriticalDecisionDetector,
    CriticalTriggerType,
    CriticalContext,
    get_critical_detector,
)

from .system import (
    VotingSystem,
    VoteState,
    VoteOption,
    VoteResult,
    get_voting_system,
)

from .candidates import (
    CandidateGenerator,
    VoteCandidate,
    create_vote_options,
)

from .integration import (
    VotingIntegration,
    get_voting_integration,
)

__all__ = [
    # Detector
    "CriticalDecisionDetector",
    "CriticalTriggerType", 
    "CriticalContext",
    "get_critical_detector",
    
    # System
    "VotingSystem",
    "VoteState",
    "VoteOption",
    "VoteResult",
    "get_voting_system",
    
    # Candidates
    "CandidateGenerator",
    "VoteCandidate",
    "create_vote_options",
    
    # Integration
    "VotingIntegration",
    "get_voting_integration",
]
