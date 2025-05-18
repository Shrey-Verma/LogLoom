import logging
from collections.abc import Callable, Coroutine
from typing import Any, TypeVar

T = TypeVar("T")
logger = logging.getLogger(__name__)


async def run_safe(
    operation: Callable[[], Coroutine[Any, Any, T]],
    on_error: Callable[[Exception], T] | None = None,
) -> T:
    """Run an async operation safely, handling any exceptions.

    Args:
    ----
        operation: The async operation to execute
        on_error: Optional error handler to call if operation fails

    Returns:
    -------
        The result of the operation or error handler

    """
    try:
        return await operation()
    except Exception as e:
        logger.error("async_run_safe Error executing operation: %s", str(e))
        if on_error:
            return on_error(e)
        raise e
