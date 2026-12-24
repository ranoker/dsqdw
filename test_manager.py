from models.manager import ModelManager


manager = ModelManager()
try:
    manager.start_session(
        provider="local",
        model="Qwen3.5-9B Q4_K_M",
        mode="fast",
    )
    manager.new_conversation()
    answer = manager.generate("Giải thích ngắn gọn định luật Newton thứ nhất.")
    print("\nAURORA:")
    print(answer)
finally:
    manager.stop_session()
