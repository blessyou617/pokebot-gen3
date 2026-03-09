# Core Module
# 统一框架核心

from .context import (
    RuntimeContext,
    AgentContext,
    RuntimeFlags,
    ActionRecord,
)

from .interfaces import (
    ProviderRegistry,
    StateProvider,
    ScreenshotProvider,
    DecisionProvider,
    ChatProvider,
    VoteProvider,
    GiftProvider,
    OverlayProvider,
    RecoveryProvider,
)

from .config import (
    Config,
    ConfigManager,
    get_config,
    load_config,
)

from .logging import (
    SessionLogger,
    LoggerManager,
    get_logger,
    start_session,
    end_session,
)

from .runtime import (
    RuntimeEngine,
    get_runtime,
    create_runtime,
)

# Providers
from .providers import (
    RealStateProvider,
    get_state_provider,
    RealDecisionProvider,
    get_decision_provider,
    RealChatProvider,
    get_chat_provider,
    RealVoteProvider,
    get_vote_provider,
    RealGiftProvider,
    get_gift_provider,
    RealRecoveryProvider,
    get_recovery_provider,
    MinimalOverlayProvider,
    get_overlay_provider,
)

__all__ = [
    # Context
    "RuntimeContext",
    "AgentContext", 
    "RuntimeFlags",
    "ActionRecord",
    
    # Interfaces
    "ProviderRegistry",
    "StateProvider",
    "ScreenshotProvider",
    "DecisionProvider",
    "ChatProvider",
    "VoteProvider",
    "GiftProvider",
    "OverlayProvider",
    "RecoveryProvider",
    
    # Config
    "Config",
    "ConfigManager",
    "get_config",
    "load_config",
    
    # Logging
    "SessionLogger",
    "LoggerManager",
    "get_logger",
    "start_session",
    "end_session",
    
    # Runtime
    "RuntimeEngine",
    "get_runtime",
    "create_runtime",
    
    # Providers
    "RealStateProvider",
    "get_state_provider",
    "RealDecisionProvider",
    "get_decision_provider",
    "RealChatProvider",
    "get_chat_provider",
    "RealVoteProvider",
    "get_vote_provider",
    "RealGiftProvider",
    "get_gift_provider",
    "RealRecoveryProvider",
    "get_recovery_provider",
    "MinimalOverlayProvider",
    "get_overlay_provider",
]
