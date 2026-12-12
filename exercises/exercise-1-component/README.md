# تمرین ۱: نوشتن یک مولفه نرم‌افزاری تحت یک زبان برنامه‌نویسی دلخواه (C# / .NET 8)

## ساختار پروژه
- `PricingComponent/` (Class Library): مولفه مستقل که قرارداد `IPricingService` را ارائه می‌دهد و به صورت فایل باینری `PricingComponent.dll` کامپایل می‌شود.
- `PricingClient/` (Console App): برنامه مصرف‌کننده که فقط از طریق رابط `IPricingService` با مولفه کار می‌کند.

## نحوه اجرا
```powershell
dotnet run --project PricingClient/PricingClient.csproj
```
