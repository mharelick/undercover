"""Tells the backend whether the agent can use the model."""

from collections.abc import Callable
from http import HTTPStatus

import openai
from langchain.agents.middleware import AgentMiddleware, ModelRequest, ModelResponse

from agent.api import Backend

PROBLEMS_BY_STATUS_CODE = {
    401: "Key rejected",
    402: "No credit left",
    403: "Access refused",
    404: "Model not available",
    429: "Usage limit reached",
}


class ModelUnavailable(Exception):
    """The agent cannot use the model, so no claim can be worked."""


def connection_problem(error: openai.APIError) -> str | None:
    """Return the status message for an error, or None if only one claim failed."""
    if isinstance(error, openai.APIConnectionError):
        return "Network error"
    if not isinstance(error, openai.APIStatusError):
        return None
    if error.status_code >= HTTPStatus.INTERNAL_SERVER_ERROR:
        return "Model service error"
    if (
        error.status_code == HTTPStatus.BAD_REQUEST
        and "valid model" in str(error).lower()
    ):
        return "Model not available"
    return PROBLEMS_BY_STATUS_CODE.get(error.status_code)


class ConnectionStatus(AgentMiddleware):
    """Sets the agent status from the result of each model call."""

    def __init__(self, api: Backend) -> None:
        super().__init__()
        self.api = api

    def wrap_model_call(
        self,
        request: ModelRequest,
        handler: Callable[[ModelRequest], ModelResponse],
    ) -> ModelResponse:
        """Make the model call and report whether the model could be used."""
        try:
            response = handler(request)
        except openai.APIError as error:
            problem = connection_problem(error)
            if problem is None:
                raise
            self.api.set_agent_status("cant_connect", problem)
            raise ModelUnavailable(problem) from error
        self.api.set_agent_status("connected")
        return response
