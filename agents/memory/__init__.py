"""Simple conversation memory store for assistant message history."""

from collections import defaultdict
from datetime import datetime, timezone
from typing import Dict, List


class ConversationMemory:
    def __init__(self) -> None:
        self._store: Dict[str, List[Dict[str, object]]] = defaultdict(list)

    def append(self, conversation_id: str, role: str, content: str, metadata: dict | None = None) -> None:
        self._store[conversation_id].append(
            {
                "role": role,
                "content": content,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "metadata": metadata or {},
            }
        )

    def get_history(self, conversation_id: str) -> List[Dict[str, object]]:
        return list(self._store.get(conversation_id, []))


conversation_memory = ConversationMemory()
