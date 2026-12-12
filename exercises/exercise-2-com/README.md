# تمرین ۲: نوشتن یک مولفه نرم‌افزاری تحت مدل استاندارد COM

## ساختار پروژه
- `ComCalculator/`: یک کامپوننت COM واقعی نوشته شده با **C# (.NET 8)** با `EnableComHosting=true` که رابط دوگانه `IComCalculator` (`InterfaceIsDual`) و کلاس `CalculatorComponent` (`ProgID = AdvancedSE.ComCalculator`) را در فایل `ComCalculator.comhost.dll` ارائه می‌دهد.
- `client.vbs`: کلاینت نوشته شده با **VBScript** که بدون وابستگی به کد منبع C#، کامپوننت COM را با `CreateObject("AdvancedSE.ComCalculator")` از رجیستری ویندوز بارگذاری و فراخوانی می‌کند.
- `run_com_demo.ps1`: اسکریپت ثبت کامپوننت در `HKCU\Software\Classes` (بدون نیاز به دسترسی Administrator) و اجرای کلاینت `client.vbs`.

## نحوه اجرا
```powershell
dotnet build ComCalculator/ComCalculator.csproj
pwsh -File run_com_demo.ps1
```
