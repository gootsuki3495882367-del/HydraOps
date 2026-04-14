from data_processor import transform_data

def trigger():
    print("Service starting...")
    # 修正：传入符合预期的字典列表
    test_data = [{"value": 10}, {"value": 25}, {"value": 50}]
    result = transform_data(test_data)
    print(f"Transformation Result: {result}")

if __name__ == "__main__":
    trigger()
