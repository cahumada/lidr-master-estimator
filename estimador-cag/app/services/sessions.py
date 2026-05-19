from __future__ import annotations

from dataclasses import dataclass, field
from threading import Lock
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class ProjectMetadata(BaseModel):
    project_name: str | None = None
    assumed_team_size: int | None = Field(default=None, ge=1)
    mentioned_technologies: list[str] = Field(default_factory=list)
    agreed_scope: str | None = None

    def to_prompt_block(self) -> str:
        lines = [
            f"project_name: {self.project_name or ''}",
            f"assumed_team_size: {self.assumed_team_size or ''}",
            "mentioned_technologies: "
            + (", ".join(self.mentioned_technologies) if self.mentioned_technologies else ""),
            f"agreed_scope: {self.agreed_scope or ''}",
        ]
        return "\n".join(lines)


class ConversationHistory:
    """Sliding-window history kept in-process for this exercise phase."""

    def __init__(self, max_turns: int = 6) -> None:
        self.max_turns = max_turns
        self._turns: list[dict[str, str]] = []

    def add_turn(self, user_message: str, assistant_message: str) -> None:
        self._turns.append({"role": "user", "content": user_message})
        self._turns.append({"role": "assistant", "content": assistant_message})
        overflow = len(self._turns) - (self.max_turns * 2)
        if overflow > 0:
            self._turns = self._turns[overflow:]

    def to_messages_list(
        self,
        *,
        system_prompt: str,
        latest_user_message: str | None = None,
    ) -> list[dict[str, str]]:
        messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]
        messages.extend(self._turns)
        if latest_user_message:
            messages.append({"role": "user", "content": latest_user_message})
        return messages

    @property
    def turn_count(self) -> int:
        return len(self._turns) // 2


@dataclass(slots=True)
class Session:
    """
    Session state is in-memory only for this training phase.
    Volatility across process restarts is accepted intentionally.
    """

    session_id: str
    history: ConversationHistory
    project_metadata: ProjectMetadata = field(default_factory=ProjectMetadata)


class SessionStore:
    def __init__(self, max_turns: int = 6) -> None:
        self.max_turns = max_turns
        self._sessions: dict[str, Session] = {}
        self._lock = Lock()

    def create_session(self) -> Session:
        with self._lock:
            session_id = str(uuid4())
            session = Session(
                session_id=session_id,
                history=ConversationHistory(max_turns=self.max_turns),
            )
            self._sessions[session_id] = session
            return session

    def get_session(self, session_id: str) -> Session | None:
        return self._sessions.get(session_id)

    def reset(self, max_turns: int | None = None) -> None:
        with self._lock:
            self._sessions.clear()
            if max_turns is not None:
                self.max_turns = max_turns

    def ensure_session(self, session_id: str) -> Session:
        session = self.get_session(session_id)
        if session is None:
            raise KeyError(session_id)
        return session

    def stats(self, session_id: str) -> dict[str, Any]:
        session = self.ensure_session(session_id)
        return {
            "session_id": session.session_id,
            "turn_count": session.history.turn_count,
            "max_turns": session.history.max_turns,
        }
