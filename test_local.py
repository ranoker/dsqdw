from models.manager import ModelManager


manager = ModelManager()
try:
    for mode in ("fast", "deep"):
        print(f"\n========== {mode.upper()} ==========")
        manager.start_session(
            provider="local",
            model="Qwen3.5-9B Q4_K_M",
            mode=mode,
        )
        manager.new_conversation()
        try:
            answer = manager.generate(
                "Phân tích tại sao vật liệu silicon được sử dụng phổ biến "
                "trong sản xuất bán dẫn, xét về tính chất vật lý và kinh tế."
            )
            print(answer)
        finally:
            manager.stop_session()
finally:
    manager.stop_session()
