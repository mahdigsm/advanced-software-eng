Option Explicit

Dim calc
Set calc = CreateObject("AdvancedSE.ComCalculator")

WScript.Echo "=== Exercise 2: COM Component Demo (C# COM Server + VBScript Client) ==="
WScript.Echo "Info          : " & calc.GetComponentInfo()
WScript.Echo "Add(12, 8)    : " & calc.Add(12, 8)
WScript.Echo "Multiply(6,7) : " & calc.Multiply(6, 7)
