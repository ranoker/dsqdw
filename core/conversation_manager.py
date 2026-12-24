import json
import uuid
import math

from pathlib import Path
from datetime import datetime, timezone


BASE_DIR = Path(__file__).resolve().parent.parent

CONVERSATION_DIR = BASE_DIR / "data" / "conversations"

# 12K context: giữ khoảng 9K token cho lịch sử và nội dung đầu vào.
MAX_HISTORY_TOKENS = 9000


class ConversationManager:

    def __init__(self):
        CONVERSATION_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        self.active_id = None
        self.active_data = None

    def _now(self):
        return datetime.now(timezone.utc).isoformat()

    def _file_path(self, conversation_id):
        return CONVERSATION_DIR / f"{conversation_id}.json"

    def _estimate_tokens(self, messages):
        """
        Conservative approximation, not an exact tokenizer.
        UTF-8 byte count helps avoid underestimating Vietnamese text.
        """

        total = 0

        for message in messages:
            content = message.get("content", "")

            total += math.ceil(
                len(content.encode("utf-8")) / 3
            )

            total += 8  # Message formatting overhead

        return total

    def create_conversation(self, title="New conversation"):

        conversation_id = str(uuid.uuid4())

        data = {
            "id": conversation_id,
            "title": title,
            "created_at": self._now(),
            "updated_at": self._now(),
            "messages": [],
        }

        self.active_id = conversation_id
        self.active_data = data

        self._save()

        return conversation_id

    def _save(self):

        if self.active_data is None:
            raise RuntimeError(
                "No active conversation."
            )

        path = self._file_path(self.active_id)

        temporary_path = path.with_suffix(".tmp")

        with open(
            temporary_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                self.active_data,
                file,
                ensure_ascii=False,
                indent=2,
            )

        temporary_path.replace(path)

    def list_conversations(self):

        conversations = []

        for path in CONVERSATION_DIR.glob("*.json"):

            try:
                with open(path, "r", encoding="utf-8") as file:
                    data = json.load(file)

                conversations.append({
                    "id": data["id"],
                    "title": data["title"],
                    "updated_at": data["updated_at"],
                })

            except (OSError, ValueError, KeyError):
                continue

        return sorted(
            conversations,
            key=lambda item: item["updated_at"],
            reverse=True,
        )

    def load_conversation(self, conversation_id):

        path = self._file_path(conversation_id)

        if not path.is_file():
            raise FileNotFoundError(
                "Conversation not found."
            )

        with open(path, "r", encoding="utf-8") as file:
            data = json.load(file)

        if data.get("id") != conversation_id:
            raise ValueError(
                "Conversation ID mismatch."
            )

        if not isinstance(data.get("messages"), list):
            raise ValueError(
                "Invalid conversation history."
            )

        self.active_id = conversation_id
        self.active_data = data

        return data

    def add_turn(self, user_message, assistant_message):

        if self.active_data is None:
            raise RuntimeError(
                "Create or load a conversation first."
            )

        messages = self.active_data["messages"]

        messages.append({
            "role": "user",
            "content": user_message,
        })

        messages.append({
            "role": "assistant",
            "content": assistant_message,
        })

        # Set title from the first user request.
        if self.active_data["title"] == "New conversation":
            title = user_message.strip().replace("\n", " ")

            self.active_data["title"] = (
                title[:60] + "..."
                if len(title) > 60
                else title
            )

        self.active_data["updated_at"] = self._now()

        self._save()

    def get_context_messages(self):

        if self.active_data is None:
            raise RuntimeError(
                "No active conversation."
            )

        messages = self.active_data["messages"]

        selected = []
        token_count = 0

        # Preserve the newest complete user/assistant turns.
        for index in range(len(messages) - 2, -1, -2):

            turn = messages[index:index + 2]

            if (
                len(turn) != 2
                or turn[0].get("role") != "user"
                or turn[1].get("role") != "assistant"
            ):
                continue

            turn_tokens = self._estimate_tokens(turn)

            if token_count + turn_tokens > MAX_HISTORY_TOKENS:
                break

            selected.insert(0, turn)
            token_count += turn_tokens

        return [
            message
            for turn in selected
            for message in turn
        ]

    def get_active_info(self):

        if self.active_data is None:
            return None

        return {
            "id": self.active_id,
            "title": self.active_data["title"],
            "message_count": len(
                self.active_data["messages"]
            ),
        }
