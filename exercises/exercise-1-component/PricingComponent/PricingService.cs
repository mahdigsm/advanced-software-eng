namespace PricingComponent;

/// <summary>
/// Encapsulated implementation of IPricingService.
/// </summary>
public class PricingService : IPricingService
{
    public decimal CalculateDiscount(decimal basePrice, decimal discountPercent)
    {
        if (basePrice < 0) throw new ArgumentOutOfRangeException(nameof(basePrice));
        if (discountPercent is < 0 or > 100) throw new ArgumentOutOfRangeException(nameof(discountPercent));

        return Math.Round(basePrice * (discountPercent / 100m), 2);
    }

    public decimal CalculateTax(decimal amount, decimal taxPercent)
    {
        if (amount < 0) throw new ArgumentOutOfRangeException(nameof(amount));
        if (taxPercent < 0) throw new ArgumentOutOfRangeException(nameof(taxPercent));

        return Math.Round(amount * (taxPercent / 100m), 2);
    }

    public PriceBreakdown CalculateFinalPrice(decimal basePrice, decimal discountPercent, decimal taxPercent)
    {
        decimal discount = CalculateDiscount(basePrice, discountPercent);
        decimal discountedPrice = basePrice - discount;
        decimal tax = CalculateTax(discountedPrice, taxPercent);
        decimal finalPrice = discountedPrice + tax;

        return new PriceBreakdown(basePrice, discount, tax, finalPrice);
    }
}
