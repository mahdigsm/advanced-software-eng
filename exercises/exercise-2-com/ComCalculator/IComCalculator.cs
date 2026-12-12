using System.Runtime.InteropServices;

namespace ComCalculator;

/// <summary>
/// Dual COM interface exposing calculator operations over IDispatch and vtable.
/// </summary>
[ComVisible(true)]
[Guid("A1B2C3D4-E5F6-4789-ABCD-111122223333")]
[InterfaceType(ComInterfaceType.InterfaceIsDual)]
public interface IComCalculator
{
    double Add(double a, double b);
    double Multiply(double a, double b);
    string GetComponentInfo();
}
