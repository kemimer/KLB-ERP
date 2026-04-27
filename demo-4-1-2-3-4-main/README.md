# 订单记录 Demo

第一版只做四件事：

- 管理客户
- 管理产品和规格
- 创建订单
- 查看订单

## 1. 建数据库

先确认本机 MySQL 已启动，然后执行：

```bash
mysql -u root -p < schema.sql
```

如果你的账号不是 `root`，把命令里的用户名换成自己的。

## 2. 配置环境变量

复制 `.env.example` 里的内容，按你的 MySQL 信息设置环境变量。

PowerShell 示例：

```powershell
$env:MYSQL_HOST="127.0.0.1"
$env:MYSQL_PORT="3306"
$env:MYSQL_USER="root"
$env:MYSQL_PASSWORD="你的密码"
$env:MYSQL_DATABASE="order_demo"
```

## 3. 安装依赖

```bash
python -m pip install -r requirements.txt
```

如果你用的是当前 Codex 运行时，依赖已经安装在项目内 `.deps`，启动前需要设置：

```powershell
$env:PYTHONPATH="C:\Users\22743\Documents\Codex\2026-04-25\demo-4-1-2-3-4\.deps"
```

## 4. 启动

```bash
python app.py
```

浏览器打开：

```text
http://127.0.0.1:5000
```

## 5. 验收流程

1. 新建客户，例如：张三。
2. 新建产品，例如：牛津纺衬衫。
3. 给产品新建规格，例如：白色 / S、白色 / M、白色 / L、白色 / XL。
4. 在创建订单里选择客户、产品、颜色，填写各尺码数量并提交。
5. 在订单列表看到：客户名、产品、颜色、尺码分布、总数量、时间。

## API

| 方法 | 地址 | 说明 |
| --- | --- | --- |
| POST | `/customers` | 新建客户 |
| GET | `/customers` | 查询客户 |
| POST | `/products` | 新建产品 |
| GET | `/products` | 查询产品 |
| POST | `/skus` | 新建规格 |
| GET | `/skus?product_id=1` | 查询规格 |
| POST | `/orders` | 创建订单 |
| GET | `/orders` | 查询订单 |
