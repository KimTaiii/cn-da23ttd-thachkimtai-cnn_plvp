# Hướng dẫn chạy PneumoScan

## Cách chạy mỗi lần mở máy

1. Mở Terminal (PowerShell) tại thư mục gốc của đồ án:

   ```powershell
   cd D:\pneumonia_web
   ```

2. Cho phép kích hoạt môi trường Python trong cửa sổ PowerShell hiện tại:

   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   ```

3. Kích hoạt môi trường Python:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

4. Chạy ứng dụng từ thư mục gốc:

   ```powershell
   python .\src\app.py
   ```

5. Chờ terminal hiển thị địa chỉ server, sau đó mở trình duyệt:

   ```text
   http://127.0.0.1:5000
   ```

Hai mô hình sẽ được nạp và khởi động sẵn khi chạy server. Lần đầu có thể mất hơn nửa phút; các lần sau sẽ nhanh hơn nếu máy vẫn giữ hoạt động.

## Cài đặt thư viện lần đầu

Trong thư mục gốc của đồ án, chạy:

```powershell
python -m pip install -r .\src\requirements.txt
```

Nếu đang dùng môi trường ảo `.venv`, hãy kích hoạt môi trường trước khi chạy lệnh trên.

## Nếu không muốn kích hoạt môi trường ảo

Có thể chạy trực tiếp bằng Python trong `.venv` từ thư mục gốc:

```powershell
cd D:\pneumonia_web
.\.venv\Scripts\python.exe .\src\app.py
```

## Sử dụng ứng dụng

- Chọn trực tiếp tên **Custom CNN** hoặc **ResNet50** trong danh sách mẫu; không cần mở menu thả xuống.
- Chọn hoặc kéo thả ảnh X-quang.
- Nhấn **Bắt đầu phân tích**.

## Tắt ứng dụng

Quay lại cửa sổ terminal đang chạy server, nhấn `Ctrl+C`.
