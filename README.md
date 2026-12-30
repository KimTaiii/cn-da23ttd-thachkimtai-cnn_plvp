# PneumoScan

PneumoScan là đồ án chuyên ngành về ứng dụng web hỗ trợ phân tích ảnh X-quang ngực bằng học sâu. Người dùng có thể đăng ký, đăng nhập, chọn mô hình, tải ảnh X-quang và nhận kết quả dự đoán **NORMAL** hoặc **PNEUMONIA** cùng độ tin cậy.

## Tính năng

- Đăng ký và đăng nhập bằng tài khoản cá nhân.
- Cập nhật họ tên, email và ảnh đại diện.
- Phân tích ảnh X-quang bằng **Custom CNN** hoặc **ResNet50**.
- Hiển thị nhãn dự đoán, độ tin cậy và ảnh đã phân tích.
- Lưu lịch sử dự đoán theo từng tài khoản.
- Quản lý lịch sử và xem lại kết quả đã lưu.

## Cấu trúc thư mục

```text
pneumonia_web/
├── .venv/                  # Môi trường Python ảo
├── src/                    # Mã nguồn và tài nguyên ứng dụng
│   ├── app.py              # Flask application
│   ├── requirements.txt    # Danh sách thư viện Python
│   ├── users_predictions.db
│   ├── models/             # Hai mô hình .h5
│   ├── static/             # CSS, avatar và ảnh tải lên
│   └── templates/          # Giao diện HTML
├── thesis/                 # Báo cáo và tài liệu đồ án
├── HUONG_DAN_CHAY.md       # Hướng dẫn chạy chi tiết
└── README.md               # Tổng quan đồ án
```

## Yêu cầu

- Windows PowerShell.
- Python 3.x.
- Môi trường ảo `.venv` hoặc Python có các thư viện trong `src/requirements.txt`.
- Hai mô hình trong `src/models/`:
  - `best_custom_cnn.h5`
  - `best_resnet50.h5`

## Cài đặt

Mở PowerShell tại thư mục gốc của đồ án:

```powershell
cd D:\pneumonia_web
python -m pip install -r .\src\requirements.txt
```

Nếu đã có môi trường ảo `.venv`, kích hoạt trước:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install -r .\src\requirements.txt
```

## Chạy ứng dụng

Từ thư mục gốc:

```powershell
python .\src\app.py
```

Hoặc khi đã kích hoạt `.venv`:

```powershell
.\.venv\Scripts\python.exe .\src\app.py
```

Sau đó mở trình duyệt tại:

```text
http://127.0.0.1:5000
```

Nhấn `Ctrl+C` trong terminal để dừng server.

Xem [HUONG_DAN_CHAY.md](HUONG_DAN_CHAY.md) để biết hướng dẫn chạy từng bước và cách sử dụng.

## Công nghệ

- Flask.
- TensorFlow / Keras.
- Pillow.
- NumPy.
- SQLite.
- HTML, CSS và JavaScript.

## Lưu ý

- Ứng dụng dùng SQLite tại `src/users_predictions.db`.
- Ảnh tải lên được lưu trong `src/static/uploads/`.
- Avatar được lưu trong `src/static/avatars/`.
- `thesis/` chỉ chứa báo cáo và tài liệu đồ án, không tham gia vào quá trình chạy ứng dụng.
