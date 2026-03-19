from pymilvus import connections, db

def test_milvus_connection():
    # 1. 连接 Milvus 服务器
    print("正在连接 Milvus...")
    try:
        connections.connect("default", host="localhost", port="19530")
        print("✅ 连接成功!")
        
        # 2. 创建一个测试数据库
        db_name = "test_database"
        if db_name not in db.list_database():
            db.create_database(db_name)
            print(f"✅ 成功创建数据库: {db_name}")
        else:
            print(f"ℹ️ 数据库 {db_name} 已存在")
        
        # 3. 打印当前所有数据库
        databases = db.list_database()
        print(f"当前数据库列表: {databases}")

        # 4. 切换到测试数据库
        db.using_database(db_name)
        print(f"✅ 已切换到数据库: {db_name}")
        
        # 5. 测试集合操作
        from pymilvus import Collection, FieldSchema, CollectionSchema, DataType, utility
        collection_name = "test_collection"
        fields = [
            FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
            FieldSchema(name="vector", dtype=DataType.FLOAT_VECTOR, dim=128)
        ]
        schema = CollectionSchema(fields=fields, description="Test collection")
        
        if not utility.has_collection(collection_name):
            collection = Collection(name=collection_name, schema=schema)
            print(f"✅ 成功创建集合: {collection_name}")
        else:
            collection = Collection(name=collection_name)
            print(f"ℹ️ 集合 {collection_name} 已存在")
        
        # 6. 打印集合信息
        print(f"集合 {collection_name} 信息: {collection}")

    except Exception as e:
        print(f"❌ 发生错误: {e}")

if __name__ == "__main__":
    test_milvus_connection()