"""Central model registry for SQLAlchemy & Alembic metadata discovery."""

from app.db.base import Base
from app.modules.ai_providers.models import AIModel, AIProvider, WorkspaceProviderCredential
from app.modules.assets.models import Asset
from app.modules.billing.models import CreditLedgerEntry, WorkspaceCreditBalance
from app.modules.characters.models import Character
from app.modules.generation_jobs.models import GenerationJob
from app.modules.projects.models import Project
from app.modules.storyboards.models import Storyboard, StoryboardScene
from app.modules.users.models import User
from app.modules.workflows.models import WorkflowRun
from app.modules.workspaces.models import Workspace, WorkspaceMember

__all__ = [
    "AIModel",
    "AIProvider",
    "Asset",
    "Base",
    "Character",
    "CreditLedgerEntry",
    "GenerationJob",
    "Project",
    "Storyboard",
    "StoryboardScene",
    "User",
    "WorkflowRun",
    "Workspace",
    "WorkspaceCreditBalance",
    "WorkspaceMember",
    "WorkspaceProviderCredential",
]
