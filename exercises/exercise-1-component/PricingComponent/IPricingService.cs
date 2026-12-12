namespace PricingComponent;

/// <summary>
/// Public contract (Interface) for the Pricing software component.
/// Consumers depend only on this interface, not on the internal implementation.
/// </summary>
public interface IPricingService
{
    decimal CalculateDiscount(decimal basePrice, decimal discountPercent);
    decimal CalculateTax(decimal amount, decimal taxPercent);
    PriceBreakdown CalculateFinalPrice(decimal basePrice, decimal discountPercent, decimal taxPercent);
}

public record PriceBreakdown(
    decimal BasePrice,
    decimal DiscountAmount,
    decimal TaxAmount,
    decimal FinalPrice
);
