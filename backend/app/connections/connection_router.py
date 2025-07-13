from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth.authenticate import authenticate
from app.auth.user_profile import UserAuthProfileDep
from app.connections.connection_repository import ConnectionRepository
from app.connections.dependencies import get_connection_repository
from app.connections.models import UserConnection

router = APIRouter(
    prefix="/connections", tags=["connections"], dependencies=[Depends(authenticate)]
)


@router.get("")
async def get_user_connections(
    current_user: UserAuthProfileDep,
    connection_repo: ConnectionRepository = Depends(get_connection_repository),
) -> list[UserConnection]:
    """Get all connections for the current user.

    Args:
        current_user: The authenticated user
        connection_repo: The connection repository dependency

    Returns:
        List of user connections

    """
    return await connection_repo.get_connections_by_user(current_user.id)


@router.get("/{connection_id}")
async def get_connection(
    connection_id: UUID,
    current_user: UserAuthProfileDep,
    connection_repo: ConnectionRepository = Depends(get_connection_repository),
) -> UserConnection:
    """Get a specific connection by ID.

    Args:
        connection_id: The ID of the connection to retrieve
        current_user: The authenticated user
        connection_repo: The connection repository dependency

    Returns:
        The requested connection

    Raises:
        HTTPException: If connection not found or user doesn't have access

    """
    connection = await connection_repo.get_connection(connection_id)

    if not connection:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Connection not found")

    # Ensure the connection belongs to the current user
    if connection.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to this connection"
        )

    return connection


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_connection(
    connection_data: UserConnection,
    current_user: UserAuthProfileDep,
    connection_repo: ConnectionRepository = Depends(get_connection_repository),
) -> UserConnection:
    """Create a new connection for the current user.

    Args:
        connection_data: The connection data to create
        current_user: The authenticated user
        connection_repo: The connection repository dependency

    Returns:
        The created connection

    Raises:
        HTTPException: If connection creation fails

    """
    # Ensure the connection is associated with the current user
    connection_data.user_id = current_user.id

    created_connection = await connection_repo.create_connection(connection_data)

    if not created_connection:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to create connection"
        )

    return created_connection


@router.put("/{connection_id}")
async def update_connection(
    connection_id: UUID,
    connection_data: UserConnection,
    current_user: UserAuthProfileDep,
    connection_repo: ConnectionRepository = Depends(get_connection_repository),
) -> UserConnection:
    """Update an existing connection.

    Args:
        connection_id: The ID of the connection to update
        connection_data: The updated connection data
        current_user: The authenticated user
        connection_repo: The connection repository dependency

    Returns:
        The updated connection

    Raises:
        HTTPException: If connection not found, user doesn't have access, or update fails

    """
    existing_connection = await connection_repo.get_connection(connection_id)

    if not existing_connection:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Connection not found")

    if existing_connection.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to this connection"
        )

    update_data = connection_data.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="No update data provided"
        )

    update_data["user_id"] = str(current_user.id)

    updated_connection = await connection_repo.update_connection(connection_id, update_data)
    if not updated_connection:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to update connection"
        )

    return updated_connection


@router.delete("/{connection_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_connection(
    connection_id: UUID,
    current_user: UserAuthProfileDep,
    connection_repo: ConnectionRepository = Depends(get_connection_repository),
) -> None:
    """Delete a connection by ID.

    Args:
        connection_id: The ID of the connection to delete
        current_user: The authenticated user
        connection_repo: The connection repository dependency

    Raises:
        HTTPException: If connection not found or user doesn't have access

    """
    # First check if the connection exists and belongs to the user
    connection = await connection_repo.get_connection(connection_id)

    if not connection:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Connection not found")

    # Ensure the connection belongs to the current user
    if connection.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to this connection"
        )

    success = await connection_repo.delete_connection(connection_id)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to delete connection"
        )
