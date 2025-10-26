# src/ebcom/application/ports.py
from abc import ABC, abstractmethod
from uuid import UUID
from typing import Dict, Any


class ReconciliationRepository(ABC):
    """Port for reconciliation data access"""

    @abstractmethod
    async def get_system_totals(self) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def get_user_breakdown(self) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def get_user_totals(self, user_id: UUID) -> Dict[str, Any]:
        pass
