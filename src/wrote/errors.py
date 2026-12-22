"""Domain-specific exceptions exposed by WROTE."""


class WroteError(Exception):
    """Base class for expected application errors."""


class ScenarioValidationError(WroteError, ValueError):
    """Raised when a scenario does not satisfy the input contract."""


class ScenarioInputError(WroteError):
    """Raised when a scenario file cannot be read or decoded."""


class InfeasibleScenarioError(WroteError):
    """Raised when the available fleet cannot serve every collection stop."""
