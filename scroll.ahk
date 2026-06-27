#Requires AutoHotkey v2.0

clicks := 0
if (A_Args.Length >= 1)
    clicks := Integer(A_Args[1])

veces := Abs(clicks)
direccion := (clicks > 0) ? "WheelUp" : "WheelDown"

; delay entre clicks individuales: más corto para scroll masivo (ir al tope), más largo para scroll preciso
delay := (veces > 10) ? 30 : 50

Sleep(150)  ; margen para que el foco se estabilice antes de mandar el primer scroll

Loop veces {
    Send("{" direccion "}")
    Sleep(delay)
}
