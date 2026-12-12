# تمرین ۳: برنامه سرویس‌گرا (SOA) با دو سرویس مستقل و زبان‌های مختلف

## معماری
- `catalog_service_python/server.py` (پورت `8001` - زبان **Python**): سرویس مستقل مدیریت محصولات و موجودی (`GET /health`, `GET /products`, `GET /products/{id}`).
- `order_service_js/server.js` (پورت `8002` - زبان **JavaScript / Node.js**): سرویس مستقل ثبت سفارش (`GET /health`, `GET /orders`, `POST /orders`) که برای بررسی محصول و قیمت، سرویس پایتون را از طریق **HTTP/REST (JSON)** فراخوانی می‌کند.
- `run_soa_demo.ps1`: اسکریپت اجرای هم‌زمان هر دو سرویس، ارسال درخواست‌های تست و بستن تمیز هر دو پردازش.

## نحوه اجرا

### اجرای خودکار دمو
```powershell
pwsh -File run_soa_demo.ps1
```

### اجرای دستی در دو ترمینال مجزا
ترمینال ۱:
```powershell
python catalog_service_python/server.py 8001
```
ترمینال ۲:
```powershell
node order_service_js/server.js 8002
```
