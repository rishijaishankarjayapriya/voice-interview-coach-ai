"""Typed errors. Subclassing built-ins keeps old callers working."""
class CoachError(Exception): """Base error."""
class UnknownTrackError(CoachError, ValueError): pass
class SessionNotFoundError(CoachError, KeyError): pass
class InvalidStateError(CoachError, ValueError): pass
class ValidationError(CoachError, ValueError): pass
class ConfigError(CoachError, ValueError): pass
