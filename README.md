# 🛒 Olist E-commerce Batch Data Pipeline

**Apache Airflow** điều phối quy trình ELT từ CSV đến **PostgreSQL**. **dbt Core** biến đổi và kiểm tra dữ liệu trước khi người dùng làm mới báo cáo trong **Power BI**.

## Tổng quan

Project xây dựng **Data Warehouse** từ 9 file CSV của [Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), gồm 99.441 đơn hàng tại Brazil trong giai đoạn 2016–2018. Dashboard giúp theo dõi doanh thu theo tháng, xác định nhóm sản phẩm bán chạy và đếm số khách hàng quay lại.

Một đơn hàng có thể gồm nhiều sản phẩm, nhiều lần thanh toán và nhiều đánh giá. Hai bài toán chính là **tính đúng doanh thu** khi kết hợp các bảng này và **cập nhật đơn hàng cũ** khi trạng thái giao hàng thay đổi.


Để xem toàn bộ kết quả kinh doanh, chạy **Snapshot**. Để thử Incremental Loading, xử lý lỗi và chạy lại một ngày dữ liệu, dùng **Daily Replay** sau khi Snapshot hoàn thành.

[Kiến trúc](#kiến-trúc) · [Data Model](#data-model) · [Dashboard](#dashboard) · [Cách chạy](#cách-chạy)

## Tính năng chính

- **Data Quality** — Kiểm tra cấu trúc CSV trước khi nạp. Chạy 75 dbt test và đối chiếu KPI sau khi xây dựng mô hình.
- **Incremental Loading** — Mô phỏng các sự kiện đặt hàng, vận chuyển và giao hàng theo ngày. Cập nhật cả đơn cũ khi có sự kiện mới.
- **RFM Segmentation** — Phân nhóm khách hàng theo lần mua gần nhất, số lần mua và tổng chi tiêu.
- **Recovery & Alerting** — Giữ báo cáo đã xuất bản khi Daily Replay lỗi, ghi lại bước thất bại và hỗ trợ cảnh báo Telegram.

## Kiến trúc

![Kiến trúc hệ thống từ CSV qua Docker và PostgreSQL đến Power BI](docs/diagrams/system_architecture.svg)

Pipeline sử dụng **ELT** (Extract → Load → Transform). Dữ liệu được lưu vào PostgreSQL trước khi dbt áp dụng các quy tắc nghiệp vụ.

1. **Extract & Validate** — Python kiểm tra tên và thứ tự cột, đọc các file CSV và phát hiện dòng sai cấu trúc.
2. **Load** — pandas đọc theo từng phần. SQLAlchemy ghi dữ liệu vào schema `raw` kèm tên file, mã lần nạp và thời điểm nạp. Nếu quá trình thay thế Snapshot gặp lỗi, PostgreSQL rollback giao dịch nạp.
3. **Transform** — dbt tạo SQL để PostgreSQL chuẩn hóa kiểu dữ liệu, tổng hợp theo đơn hàng và xây dựng các bảng phân tích.
4. **Serve** — Power BI dùng tài khoản chỉ đọc để nhập dữ liệu từ schema `reporting`. Người dùng chọn **Refresh** sau khi pipeline thành công.

Airflow chạy các task bằng **LocalExecutor** trong container Scheduler. Cách này giúp chạy project trên laptop mà không cần thêm Redis hay Celery Worker. Database `airflow_meta` lưu trạng thái điều phối, còn `ecommerce_dw` lưu dữ liệu kinh doanh.

[File draw.io](docs/diagrams/system_architecture.drawio) · [Source ERD](docs/diagrams/source_erd.svg) · [Data Profiling](docs/profiling/)

## Tech Stack

| Thành phần | Công nghệ |
| --- | --- |
| Orchestration | Apache Airflow 3.4.1, LocalExecutor |
| Ingestion | Python, pandas, SQLAlchemy |
| Data Warehouse | PostgreSQL 17 |
| Transformation & Lineage | dbt Core 1.11.17, dbt-postgres 1.10.2, dbt Docs |
| Infrastructure & CI | Docker Compose, GitHub Actions |
| Visualization | Power BI Desktop, Import Mode |

## Data Pipeline Flow

Hai DAG mặc định ở trạng thái **Paused**. Khi bật lịch, mỗi DAG chạy lúc 02:00 giờ Việt Nam.

| Airflow DAG | Cách xử lý | Đầu ra |
| --- | --- | --- |
| [olist_b0](dags/olist_b0.py) | Nạp lại toàn bộ dữ liệu gốc. Cập nhật riêng các dòng mới hoặc thay đổi trong `fct_order_items`. | Power BI dùng 4 trong 6 View ở `reporting`. |
| [olist_daily](dags/olist_daily.py) | Mô phỏng 786 ngày. Upsert 5 bảng Raw và cập nhật 3 bảng Fact theo đơn hàng bị ảnh hưởng. | 6 bảng trong `daily_published`, tách riêng khỏi Dashboard. |

### Snapshot — `olist_b0`

Luồng chính có 8 task dùng `BashOperator`. Mỗi task chỉ chạy khi task trước thành công.

```mermaid
flowchart LR
    A[validate_files] --> B[load_raw] --> C[dbt_staging] --> D[dbt_intermediate]
    D --> E[dbt_marts] --> F[dbt_reporting] --> G[dbt_test] --> H[verify_kpi]
```

| Task | Công việc |
| --- | --- |
| `validate_files` | Kiểm tra cả 9 file có thể đọc được và không rỗng. |
| `load_raw` | Kiểm tra cấu trúc CSV và thay thế dữ liệu trong 9 bảng Raw. |
| `dbt_staging` | Chuẩn hóa tên cột, kiểu dữ liệu và giá trị trống. |
| `dbt_intermediate` | Tổng hợp từng nhóm dữ liệu trước khi ghép với đơn hàng. |
| `dbt_marts` | Xây dựng Dimension và Fact. So sánh toàn bộ dòng của `fct_order_items` để tìm dòng mới hoặc thay đổi. |
| `dbt_reporting` | Tạo 6 View phục vụ phân tích. |
| `dbt_test` | Kiểm tra khóa, quan hệ giữa các bảng và tính nhất quán của số liệu. |
| `verify_kpi` | Dùng quyền đọc báo cáo để đối chiếu kết quả với các KPI của bộ Olist gốc. |

![Đồ thị 8 task của DAG olist_b0 trong Airflow UI](docs/screenshots/airflow_olist_b0.jpg)

### Daily Replay — `olist_daily`

[Bộ tạo batch](src/batches.py) chia lịch sử thành 786 ngày từ 04/09/2016 đến 29/10/2018. Thông tin khách hàng, sản phẩm trong đơn và thanh toán xuất hiện vào ngày mua. Trạng thái đơn thay đổi theo các mốc phê duyệt, chuyển cho đơn vị vận chuyển và giao hàng. Đánh giá xuất hiện sau khi có đủ các mốc tạo và trả lời.

Ví dụ, đơn `DH001` được đặt ngày 01/01 và giao ngày 05/01. Batch ngày 05/01 cập nhật trạng thái của cùng đơn hàng. Doanh thu được ghi nhận vào **ngày mua 01/01** vì báo cáo nhóm các đơn đã giao theo ngày đặt hàng.

Task `load_validate_publish` giữ một PostgreSQL advisory lock trong suốt lần chạy để tránh hai tiến trình cùng sửa một batch.

| Bước | Xử lý |
| --- | --- |
| Validate | Kiểm tra ngày mong đợi, SHA-256 và khóa trùng. Ngày không có sự kiện vẫn hợp lệ nếu có file đúng checksum. |
| Upsert | Ghi 5 bảng giao dịch vào `daily_raw` bằng `ON CONFLICT DO UPDATE`. Lưu danh sách đơn bị ảnh hưởng vào `daily_ops.changed_orders`. |
| Build & Test | Chạy `dbt build` trong các schema riêng. Sau lần tạo đầu tiên, 3 Fact dùng danh sách trên để chọn các đơn cần cập nhật. |
| Publish | Đối chiếu số đơn và doanh thu. Cập nhật 6 bảng trong `daily_published` và trạng thái batch trong cùng một transaction. |

Nếu Publish lỗi trước khi commit, người đọc vẫn thấy bộ báo cáo đã xuất bản trước đó. Cơ chế này áp dụng cho Daily Replay. Trong Snapshot, dbt cập nhật các View trước khi chạy bước kiểm tra cuối.

| Trạng thái | Khi chạy lại cùng ngày |
| --- | --- |
| Chưa có bản ghi | Kiểm tra file và nạp dữ liệu. |
| `loaded` | Tiếp tục từ dbt, giữ dữ liệu Raw đã nạp. |
| `published` | Bỏ qua nếu checksum trùng khớp. Từ chối thay thế batch đã ghi nhận nếu nội dung thay đổi. |

## Data Model

| Layer | Số model | Vai trò |
| --- | ---: | --- |
| Staging | 9 | Chuẩn hóa tên cột và kiểu dữ liệu từ 9 nguồn CSV |
| Intermediate | 7 | Tổng hợp chi tiết đơn hàng, thanh toán và đánh giá trước khi JOIN |
| Marts | 7 | Tổ chức 4 Dimension và 3 Fact dùng chung cho phân tích |
| Reporting | 6 | Tính KPI doanh thu, giao hàng và phân khúc khách hàng |

![Bốn Dimension dùng chung cho ba Fact trong Data Warehouse](docs/diagrams/warehouse_erd.png)

Các Dimension dùng chung gồm `dim_customers` (người mua), `dim_date` (ngày mua), `dim_products` (sản phẩm) và `dim_sellers` (người bán). Cả ba Fact đều liên kết với khách hàng và ngày mua. Chỉ `fct_order_items` liên kết trực tiếp với sản phẩm và người bán.

Ba bảng Fact có **grain** khác nhau để tránh cộng trùng doanh thu. Ví dụ, một đơn có 3 dòng sản phẩm và 2 lần thanh toán sẽ tạo 6 dòng nếu JOIN trực tiếp hai bảng chi tiết. Pipeline tổng hợp từng nhóm theo `order_id` trước khi ghép vào đơn hàng.

| Fact | Mỗi dòng đại diện cho | Khóa |
| --- | --- | --- |
| `fct_orders` | Một đơn hàng | `order_id` |
| `fct_order_items` | Một dòng sản phẩm | `order_id`, `order_item_id` |
| `fct_payments` | Một lần thanh toán | `order_id`, `payment_sequential` |

[Star Schema](docs/diagrams/star_schema.svg) · [DBML](docs/diagrams/warehouse_erd.dbml) · [ERD chi tiết](docs/diagrams/warehouse_erd.svg)

### Data Lineage

Ví dụ, để truy ngược số tiền hàng trên Dashboard, bắt đầu từ `reporting.revenue_trends`, tìm `item_total` trong `fct_orders`, rồi theo nhánh tổng hợp chi tiết sản phẩm về `raw.order_items`.

![Đồ thị Data Lineage từ dbt Docs với 9 nguồn và 29 model](docs/diagrams/data_lineage.png)

[Sơ đồ tổng quan hai luồng (SVG)](docs/diagrams/data_lineage.svg) · [29 model và cách lưu dữ liệu trong từng luồng](docs/dbt_models.csv)

## Dashboard

Sáu Reporting View phục vụ ba nhóm câu hỏi kinh doanh.

| Nhóm | View | Câu hỏi |
| --- | --- | --- |
| Doanh thu | `revenue_trends`, `top_products` | Doanh thu thay đổi ra sao và sản phẩm nào đóng góp nhiều nhất? |
| Khách hàng | `customer_analytics`, `customer_segments` | Khách hàng mua ở đâu, chi bao nhiêu và có quay lại không? |
| Vận hành | `seller_performance`, `logistics_performance` | Người bán hoạt động thế nào và đơn hàng có giao đúng hạn không? |

![Power BI Dashboard hiển thị doanh thu, phân khúc khách hàng RFM, danh mục sản phẩm và bang](docs/screenshots/powerbi_dashboard.png)

| Doanh thu hàng hóa | Đơn giao thành công | Khách hàng | Khách quay lại |
| ---: | ---: | ---: | ---: |
| 13.221.498,11 BRL | 96.478 | 93.358 | 2.801 |

Doanh thu chỉ tính tiền hàng của đơn đã giao, chưa gồm phí vận chuyển. **Tháng 11/2017** đạt đỉnh với 987.765,37 BRL. Bang São Paulo đóng góp 38,3% tổng doanh thu.

Ảnh chụp từ Power BI Desktop sau khi nạp dữ liệu từ PostgreSQL. Mở [Power BI Project](powerbi/Olist.pbip) để tương tác với báo cáo.

### Phân khúc khách hàng theo RFM

[Model customer_segments](dbt_project/models/reporting/customer_segments.sql) nhóm đơn đã giao theo `customer_unique_id` để nhận diện người mua qua nhiều đơn. Snapshot xét các giao dịch trước ngày 30/08/2018. Daily Replay dùng ngày kế tiếp của batch làm mốc tính.

| Chỉ số | Cách tính |
| --- | --- |
| Recency | Số ngày từ lần mua gần nhất đến mốc tính |
| Frequency | Số đơn đã giao của một người mua |
| Monetary | Tổng tiền hàng của người mua, chưa gồm phí vận chuyển |

Các điều kiện được xét từ trên xuống. Khách hàng thuộc nhóm đầu tiên thỏa điều kiện.

| Phân khúc | Điều kiện |
| --- | --- |
| At risk | Đã hơn 180 ngày kể từ lần mua gần nhất |
| VIP | Có ít nhất 2 đơn và thuộc nhóm 20% chi tiêu cao nhất |
| Loyal | Có ít nhất 2 đơn |
| New | Có 1 đơn trong vòng 30 ngày gần nhất |
| One-time | Các khách hàng còn lại |

## Cách chạy

### 1. Chuẩn bị môi trường

- Cài Python 3.13 và Docker Desktop có Docker Compose. Mở Docker Desktop trước khi chạy.
- Tải [Olist trên Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), giải nén 9 CSV trực tiếp vào `data/raw/` và giữ nguyên tên file. Đối chiếu với [danh sách file đầu vào](src/load_raw.py).
- Mở PowerShell tại thư mục gốc của project. Cài Power BI Desktop nếu cần mở Dashboard.

<details>
<summary>Lệnh khởi tạo lần đầu trên Windows</summary>

Tạo hai môi trường Python riêng cho phần nạp dữ liệu và dbt.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m venv .venv-dbt
.\.venv-dbt\Scripts\python.exe -m pip install -r requirements-dbt.txt
```

Tạo `.env`, khởi động PostgreSQL và khởi tạo các tài khoản cùng schema. Giữ `.env` trên máy cá nhân, không commit mật khẩu và Bot Token.

```powershell
python scripts/init_local_env.py
docker compose up -d --wait postgres
python -m scripts.setup_roles
python -m scripts.create_raw_tables
python -m scripts.init_airflow_env
python -m scripts.setup_airflow_db
New-Item -ItemType Directory -Force data/batches
docker compose --profile airflow up -d --build
docker compose --profile airflow ps
```

</details>

Ở các lần sau, giữ nguyên `.env` và Docker volume. Mở lại Terminal rồi chạy hai lệnh sau để tiếp tục.

```powershell
.\.venv\Scripts\Activate.ps1
docker compose --profile airflow up -d
```

### 2. Nạp dữ liệu cho Dashboard

Mở [Airflow UI](http://localhost:8080) theo cổng mặc định và chọn **Trigger DAG** cho `olist_b0`. Bạn cũng có thể chạy bằng CLI khi DAG đang dừng.

```powershell
python -m scripts.run_b0
```

Trong Power BI Desktop, kết nối `127.0.0.1:55432` → `ecommerce_dw` bằng tài khoản `ecommerce_reader` và mật khẩu `DW_READER_PASSWORD` trong `.env`. Chọn **Refresh**.

Để đối chiếu với Dashboard, mở SQL Editor trong DBeaver bằng cùng tài khoản và chạy truy vấn sau.

```sql
SELECT SUM(total_orders) AS orders,
       SUM(delivered_orders) AS delivered_orders,
       SUM(revenue) AS revenue_brl,
       ROUND(SUM(revenue) / NULLIF(SUM(delivered_orders), 0), 2) AS avg_order_brl
FROM reporting.revenue_trends;
```

Với bộ CSV gốc, kết quả mong đợi là **99.441 đơn**, **96.478 đơn đã giao**, **13.221.498,11 BRL** doanh thu và **137,04 BRL** trung bình mỗi đơn đã giao.

<details>
<summary>3. Chạy Daily Replay và kiểm tra kết quả (tùy chọn)</summary>

Sau khi hoàn thành Snapshot, giữ DAG mô phỏng ở trạng thái Paused. Chỉ chạy hai lệnh đầu khi khởi tạo lần đầu.

```powershell
python -m src.batches
python -m scripts.setup_daily
python -m src.daily 2016-09-04
```

Chạy tiếp từng ngày theo thứ tự hoặc bật `olist_daily` lúc 02:00 giờ Việt Nam. Lần chạy tự động đầu tiên bắt đầu từ ngày chưa xuất bản tiếp theo. Nếu thiếu ngày, chạy bù bằng tham số `batch_day`. Tạm dừng DAG sau ngày mô phỏng cuối cùng 29/10/2018.

```sql
SELECT * FROM daily_ops.batches ORDER BY day DESC LIMIT 5;
SELECT * FROM daily_ops.alerts ORDER BY failed_at DESC LIMIT 5;
```

Để thử Idempotency, chạy lại `python -m src.daily 2016-09-04`. Nếu ngày này đã xuất bản và file không đổi, Terminal hiển thị `already published, no changes`.

</details>

## Monitoring

### Cảnh báo Telegram

1. Tạo bot bằng [BotFather](https://t.me/BotFather), mở cuộc trò chuyện với bot mới và nhấn **Start**.
2. Đặt `TELEGRAM_BOT_TOKEN` và `TELEGRAM_CHAT_ID` trong `.env`. Bỏ trống hai biến nếu chỉ cần log cục bộ.
3. Chạy `docker compose --profile airflow up -d --no-deps airflow-scheduler` để Scheduler nhận cấu hình.

Khi một lần chạy Daily Replay thất bại, pipeline cố ghi ngày, bước xử lý và loại lỗi vào `daily_ops.alerts`. Nếu đã cấu hình Telegram, mỗi lần thất bại có thể gửi một tin. Airflow thử lại tối đa 2 lần, cách nhau 5 phút.

<img src="docs/screenshots/telegram_alert.jpg" alt="Cảnh báo lỗi Daily Replay gửi qua Telegram Bot" width="380" />

<details>
<summary>Thử cảnh báo bằng một ngày nằm ngoài bộ dữ liệu</summary>

Sau khi khởi tạo Daily Replay, chạy `python -m src.daily 2030-01-01`. Lệnh này **chủ động tạo lỗi** ở bước `freshness`, ghi một dòng vào bảng cảnh báo và gửi tin thật nếu đã bật Telegram. Pipeline dừng trước bước nạp dữ liệu. Lệnh CLI không kích hoạt cơ chế retry của Airflow.

</details>

## Cấu trúc project

| Thư mục | Nội dung |
| --- | --- |
| [dags/](dags/) | Lịch chạy, thứ tự task và retry của hai DAG |
| [src/](src/) | Nạp Snapshot, mô phỏng batch, xử lý lỗi và Data Profiling |
| [scripts/](scripts/) | Khởi tạo môi trường, phân quyền và chạy pipeline từ CLI |
| [database/](database/) | SQL khởi tạo và thiết kế bảng dùng để đối chiếu |
| [dbt_project/](dbt_project/) | Model, macro, kiểm tra dữ liệu và cấu hình dbt |
| [powerbi/](powerbi/) | Semantic Model và báo cáo Power BI |
| [docs/](docs/) | Sơ đồ, danh mục model và kết quả Data Profiling |
| [tests/](tests/) | Unit Test, Integration Test và dữ liệu mẫu |

