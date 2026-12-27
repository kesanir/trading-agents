"""Research-only VWAP alpha package. No broker or order-routing dependencies."""
from .vwap_calculator import calculate_vwap_features
__all__ = ["calculate_vwap_features"]
