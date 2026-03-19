# Milvus 向量数据库（Standalone）安装与使用指南

本指南详细说明了如何使用 Docker 快速部署 Milvus 独立版（Standalone），并通过 Python 脚本验证其运行状态。
## 1. 部署环境准备

- **操作系统：** Windows (WSL2) 或 Linux 
    
- **必备工具：** * Docker & Docker Compose （需要安装）
    
    - Python 3.8+ (用于客户端测试)

### 1.1 安装 Docker 和 Docker Compose

#### Linux (Ubuntu/Debian) 系统

```bash
# 更新系统包
sudo apt update

# 安装必要的依赖
sudo apt install -y apt-transport-https ca-certificates curl gnupg lsb-release

# 添加 Docker 官方 GPG 密钥
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg

# 添加 Docker 仓库
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# 更新包索引并安装 Docker
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin

# 启动 Docker 服务
sudo systemctl start docker

# 将当前用户添加到 docker 组（避免每次使用 sudo）
sudo usermod -aG docker $USER

# 重新登录或运行以下命令使组权限生效
newgrp docker

# 验证安装
docker --version
docker compose version
```

#### Windows (WSL2) 系统

1. 下载并安装 Docker Desktop for Windows
2. 在 Docker Desktop 设置中启用 WSL 2 集成
3. 重启 WSL 2 终端

### 1.2 Docker 镜像加速 (国内环境必看)

由于网络原因，直接拉取 Docker Hub 镜像可能会超时。建议在安装后立即配置加速器。

#### 操作步骤：

创建或编辑 Docker 配置文件：

```bash
sudo mkdir -p /etc/docker
```

写入加速镜像源（推荐使用多个源备用）：

```bash
sudo tee /etc/docker/daemon.json <<-'EOF'
{
  "registry-mirrors": [
    "https://docker.m.daocloud.io",
    "https://dockerproxy.com",
    "https://hub-mirror.c.163.com",
    "https://docker.mirrors.ustc.edu.cn",
    "https://registry.docker-cn.com"
  ]
}
EOF
```

重启 Docker 服务：

```bash
sudo systemctl daemon-reload
sudo systemctl restart docker
```

验证是否生效：

```bash
docker info | grep "Registry Mirrors" -A 5
```

如果看到配置的镜像源列表，说明配置成功。
        

## 2. 安装 Milvus (Docker 方式)

由于直接下载脚本可能存在网络连接超时的问题，建议直接手动创建配置文件。

### 步骤 A：创建工作目录

在适合的目录（如 `/home/ubuntu/AI-code/Milvus`）下创建目录：

```
mkdir milvus && cd milvus
```

### 步骤 B：创建 docker-compose.yml

Milvus 官方推荐使用 Docker Compose。创建一个名为 `docker-compose.yml` 的文件，内容如下（Standalone 模式）：

```
version: '3.5'

services:
  etcd:
    container_name: milvus-etcd
    image: quay.io/coreos/etcd:v3.5.5
    environment:
      - ETCD_AUTO_COMPACTION_RETENTION_RENDER_BY_HOUR=1
      - ETCD_AUTO_COMPACTION_RETENTION=1
    volumes:
      - ./volumes/etcd:/etcd
    command: etcd -advertise-client-urls http://127.0.0.1:2379 -listen-client-urls http://0.0.0.0:2379 --data-dir /etcd

  minio:
    container_name: milvus-minio
    image: minio/minio:RELEASE.2023-03-20T20-16-18Z
    environment:
      - MINIO_ACCESS_KEY=minioadmin
      - MINIO_SECRET_KEY=minioadmin
    volumes:
      - ./volumes/minio:/bin/data
    command: server /bin/data
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:9000/minio/health/live"]
      interval: 30s
      timeout: 20s
      retries: 3

  standalone:
    container_name: milvus-standalone
    image: milvusdb/milvus:v2.4.0
    command: ["milvus", "run", "standalone"]
    environment:
      - ETCD_ENDPOINTS=etcd:2379
      - MINIO_ADDRESS=minio:9000
    volumes:
      - ./volumes/milvus:/var/lib/milvus
    ports:
      - "19530:19530"
      - "9091:9091"
    depends_on:
      - "etcd"
      - "minio"
```

### 步骤 C：启动服务

在当前目录下运行：

```bash
docker compose up -d
```

_首次启动会拉取镜像，请耐心等待。如果遇到网络问题，请参考第 1.2 节配置 Docker 镜像加速。_

## 3. 验证安装状态

### 方式一：查看容器状态

```
docker ps
```

你应该能看到 `milvus-standalone`、`milvus-etcd` 和 `milvus-minio` 三个容器都在 `Up` 状态。

### 方式三：管理服务

```bash
# 停止服务
docker-compose down

# 重启服务
docker-compose restart

# 查看服务日志
docker-compose logs -f standalone
```

### 方式二：检查端口监听

Milvus 默认使用 **19530** 端口。

```
# 在 Linux 或 WSL 中运行（二选一）
netstat -nlp | grep 19530  # 可能需要 sudo
# 或
ss -nlp | grep 19530
```

## 4. Python 客户端测试

在正式开发前，我们需要通过 Python 脚本确认数据库是否可以正常连接并创建库。

### 步骤 A：安装依赖

#### 创建 Python 虚拟环境（推荐）

为了避免系统包冲突，建议使用虚拟环境：

```bash
# 安装 Python 虚拟环境工具（如果尚未安装）
sudo apt install -y python3.12-venv

# 创建虚拟环境
python3 -m venv venv

# 激活虚拟环境
source venv/bin/activate  # Linux/WSL
# 或
venv\Scripts\activate  # Windows

# 安装 pymilvus
pip install pymilvus
```

#### 直接安装（不推荐）

如果不想使用虚拟环境，可以使用以下命令（需要管理员权限）：

```bash
pip install pymilvus --break-system-packages
```

### 步骤 B：编写测试脚本 `test_milvus.py`

```python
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
```

### 步骤 C：运行测试脚本

```bash
# 确保虚拟环境已激活
source venv/bin/activate

# 运行测试脚本
python test_milvus.py
```

#### 预期输出：

```
正在连接 Milvus...
✅ 连接成功!
✅ 成功创建数据库: test_database
当前数据库列表: ['default', 'test_database']
✅ 已切换到数据库: test_database
✅ 成功创建集合: test_collection
集合 test_collection 信息: <Collection>:
-------------
<name>: test_collection
<description>: Test collection
<schema>: {'auto_id': True, 'description': 'Test collection', 'fields': [{'name': 'id', 'description': '', 'type': <DataType.INT64: 5>, 'is_primary': True, 'auto_id': True}, {'name': 'vector', 'description': '', 'type': <DataType.FLOAT_VECTOR: 101>, 'params': {'dim': 128}}], 'enable_dynamic_field': False, 'enable_namespace': False}
```

## 5. 常见问题 (FAQ)

1. **连接超时：** 确保 Docker 容器已完全启动，且防火墙允许 19530 端口。
    
2. **空间不足：** Milvus 会存储大量向量数据。请确保 `volumes` 映射的磁盘空间充足（建议不要放在 C 盘）。
    
3. **内存占用：** Milvus 及其组件（MinIO, etcd）较为消耗内存，建议分配至少 8GB 内存给 Docker/WSL。

4. **服务启动失败：** 检查 Docker 日志以获取详细错误信息：
   ```bash
   docker compose logs standalone
   ```

5. **如何升级 Milvus：** 
   - 停止服务：`docker compose down`
   - 修改 `docker-compose.yml` 中的 Milvus 镜像版本
   - 重新启动：`docker compose up -d`

6. **数据备份：** 定期备份 `volumes` 目录中的数据，特别是生产环境。

7. **Docker 镜像拉取失败：** 
   - 检查网络连接
   - 配置 Docker 镜像加速（参考第 1.2 节）
   - 尝试使用不同的镜像源

8. **Python 环境问题：** 
   - 推荐使用虚拟环境避免包冲突
   - 确保 Python 版本 >= 3.8
   - 使用 `pip install pymilvus` 安装客户端

9. **容器状态异常：** 
   ```bash
   # 查看所有容器状态
   docker ps -a
   
   # 查看特定容器日志
   docker logs milvus-standalone
   docker logs milvus-etcd
   docker logs milvus-minio
   
   # 重启特定容器
   docker restart milvus-standalone
   ```

10. **端口冲突：** 如果 19530 端口被占用，可以在 `docker-compose.yml` 中修改端口映射：
    ```yaml
    ports:
      - "19531:19530"  # 将主机端口改为 19531
      - "9091:9091"
    ```

## 6. 实用命令参考

### Docker Compose 命令

```bash
# 启动服务
docker compose up -d

# 停止服务
docker compose down

# 重启服务
docker compose restart

# 查看服务状态
docker compose ps

# 查看服务日志
docker compose logs -f

# 查看特定服务日志
docker compose logs -f standalone

# 停止并删除所有数据（谨慎使用）
docker compose down -v
```

### Docker 容器管理

```bash
# 查看运行中的容器
docker ps

# 查看所有容器（包括停止的）
docker ps -a

# 查看容器资源使用情况
docker stats

# 进入容器内部
docker exec -it milvus-standalone bash

# 查看容器详细信息
docker inspect milvus-standalone
```

### 网络和端口检查

```bash
# 检查端口监听状态
ss -nlp | grep 19530

# 测试 Milvus 连接
telnet localhost 19530

# 查看 Docker 网络
docker network ls

# 查看 Milvus 相关网络
docker network inspect milvus_default
```

## 7. 性能优化建议

1. **资源配置：** 
   - 根据数据量调整 Docker 内存限制
   - 使用 SSD 存储 `volumes` 目录
   - 确保足够的 CPU 和内存资源

2. **索引优化：** 
   - 根据查询需求选择合适的索引类型
   - 定期重建索引以保持性能

3. **数据分片：** 
   - 大数据集考虑使用分片策略
   - 合理设置分片数量

## 8. 安全建议

1. **修改默认密码：** 
   - 修改 MinIO 的默认访问密钥
   - 使用强密码保护数据库

2. **网络安全：** 
   - 限制 Milvus 端口的访问范围
   - 使用防火墙规则保护服务
   - 生产环境考虑使用 TLS 加密

3. **数据安全：** 
   - 定期备份数据
   - 加密敏感数据
   - 实施访问控制策略

## 9. 学习资源

- **官方文档：** [Milvus 官方文档](https://milvus.io/docs)
- **GitHub 仓库：** [Milvus GitHub](https://github.com/milvus-io/milvus)
- **社区支持：** [Milvus 社区](https://milvus.io/community)
- **教程示例：** [Milvus Bootcamp](https://github.com/milvus-io/bootcamp)

---

**注意：** 本指南基于 Milvus 2.4.0 版本编写，不同版本可能存在细微差异。如遇到问题，请参考官方文档或社区支持。