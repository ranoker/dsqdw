
from models.manager import ModelManager

manager = ModelManager()

manager.start_session(
    provider="local",
    model="Qwen3.5-9B",
    mode="fast",
)

answer = manager.generate(
    "Giải thích ngắn gọn định luật Newton thứ nhất."
)

print("\nAURORA:")
print(answer)
