"""init

Revision ID: b89cdb390572
Revises:
Create Date: 2025-10-25 06:24:46.751889

"""

from typing import Sequence, Union


# revision identifiers, used by Alembic.
revision: str = "b89cdb390572"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
