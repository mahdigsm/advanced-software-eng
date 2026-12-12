using System.Runtime.InteropServices;

namespace ComCalculator;

/// <summary>
/// COM-visible component registered under ProgID "AdvancedSE.ComCalculator".
/// </summary>
[ComVisible(true)]
[Guid("B2C3D4E5-F6A7-4890-BCDE-444455556666")]
[ProgId("AdvancedSE.ComCalculator")]
[ClassInterface(ClassInterfaceType.None)]
[ComDefaultInterface(typeof(IComCalculator))]
public class CalculatorComponent : IComCalculator
{
    public double Add(double a, double b) => a + b;

    public double Multiply(double a, double b) => a * b;

    public string GetComponentInfo() =>
        "AdvancedSE COM Component (C# .NET 8 ComHost, ProgID=AdvancedSE.ComCalculator)";
}
