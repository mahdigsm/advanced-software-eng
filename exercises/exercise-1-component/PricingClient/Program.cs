using PricingComponent;

// The client depends on the IPricingService contract exposed by PricingComponent.dll.
IPricingService pricing = new PricingService();

decimal basePrice = 1_000_000m;
decimal discountPercent = 15m;
decimal taxPercent = 9m;

PriceBreakdown result = pricing.CalculateFinalPrice(basePrice, discountPercent, taxPercent);

Console.WriteLine("=== Exercise 1: Software Component Demo (C# .NET 8) ===");
Console.WriteLine($"Base Price     : {result.BasePrice:N0}");
Console.WriteLine($"Discount (15%) : -{result.DiscountAmount:N0}");
Console.WriteLine($"Tax (9%)       : +{result.TaxAmount:N0}");
Console.WriteLine($"Final Price    : {result.FinalPrice:N0}");
