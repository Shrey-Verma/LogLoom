import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.auth.authenticate import authenticate
from app.auth.user_profile import (
    UserAuthProfileDep,
)
from app.projects.models import (
    Project,
)
from app.projects.project_repository import ProjectRepository
from app.users.dependencies import get_user_repository
from app.users.user_repository import UserRepository


class ProjectCreate(BaseModel):
    """Data needed to create a new project."""

    name: str
    websites_information: str | None = None
    document_information: dict[str, str] | None = None
    prompt_instructions_style: str | None = None


class ProjectUpdate(BaseModel):
    """Data that can be updated for an existing project. All fields are optional."""

    name: str | None = None
    websites_information: str | None = None
    document_information: dict[str, str] | None = None
    prompt_instructions_style: str | None = None


router = APIRouter(
    prefix="/projects",
    tags=["Projects"],
    dependencies=[Depends(authenticate)],  # Apply authentication to all routes in this router
)


# Dependency to provide an instance of ProjectRepository
def get_project_repository() -> ProjectRepository:
    """FastAPI dependency to get an instance of ProjectRepository."""
    return ProjectRepository()


@router.post("", response_model=Project, status_code=status.HTTP_201_CREATED)
async def create_project_endpoint(
    project_create_data: ProjectCreate,
    current_user: UserAuthProfileDep,
    user_repo: UserRepository = Depends(get_user_repository),
    repo: ProjectRepository = Depends(get_project_repository),
) -> Project:
    """Create a new project for the currently authenticated user."""
    project_id = uuid.uuid4()

    project_data_for_model = {
        "id": project_id,
        "created_at": datetime.now(UTC),  # Repository may overwrite this
        "name": project_create_data.name,
        "websites_information": project_create_data.websites_information,
        "document_information": project_create_data.document_information,
        "prompt_instructions_style": project_create_data.prompt_instructions_style,
    }

    project_to_create = Project(**project_data_for_model)

    created_project = await repo.create_project(project=project_to_create, user_id=current_user.id)
    if not created_project:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create project.",
        )

    await user_repo.user_onboarded(user_id=current_user.id)

    return created_project


@router.get("", response_model=list[Project])
async def get_projects_for_current_user_endpoint(
    current_user: UserAuthProfileDep,
    repo: ProjectRepository = Depends(get_project_repository),
) -> list[Project]:
    """Retrieve all projects associated with the currently authenticated user."""
    projects = await repo.get_projects_by_user(user_id=current_user.id)
    return projects


@router.get("/{project_id}", response_model=Project)
async def get_project_by_id_endpoint(
    project_id: uuid.UUID,
    current_user: UserAuthProfileDep,
    repo: ProjectRepository = Depends(get_project_repository),
) -> Project:
    """Retrieve a specific project by its ID.

    Ensures the project belongs to the currently authenticated user.
    """
    project = await repo.get_project(project_id=project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")

    if project.id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to access this project."
        )
    return project


@router.put("/{project_id}", response_model=Project)
async def update_project_endpoint(
    project_id: uuid.UUID,
    project_update_data: ProjectUpdate,
    current_user: UserAuthProfileDep,
    repo: ProjectRepository = Depends(get_project_repository),
) -> Project:
    """Update an existing project.

    Ensures the project belongs to the currently authenticated user before updating.
    """
    existing_project = await repo.get_project(project_id=project_id)
    if not existing_project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")

    if existing_project.id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to update this project."
        )

    update_data_dict = project_update_data.model_dump(exclude_unset=True)
    if not update_data_dict:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="No update data provided."
        )

    updated_project = await repo.update_project(project_id=project_id, update_data=update_data_dict)
    if not updated_project:
        # This could happen if the project was deleted between the check and the update,
        # or if the update operation itself failed.
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to update project."
        )
    return updated_project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project_endpoint(
    project_id: uuid.UUID,
    current_user: UserAuthProfileDep,
    repo: ProjectRepository = Depends(get_project_repository),
) -> None:
    """Delete a project by its ID.

    Ensures the project belongs to the currently authenticated user before deletion.
    """
    project_to_delete = await repo.get_project(project_id=project_id)
    if not project_to_delete:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")

    if project_to_delete.id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to delete this project."
        )

    deleted_successfully = await repo.delete_project(project_id=project_id)
    if not deleted_successfully:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found at the time of deletion or could not be deleted.",
        )
