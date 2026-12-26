# Lanza el jugador sin quitarle el ordenador al usuario: ventana pequeña en una esquina, detrás del resto
# y devolviendo el foco a la ventana que estaba delante. Escribe el código de salida por stdout.
param([string]$Exe, [string]$ArgsLinea, [int]$Segundos = 60, [int]$Ancho = 640, [int]$Alto = 360)

Add-Type @"
using System;
using System.Runtime.InteropServices;
public static class BuhoVentana {
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int cx, int cy, uint flags);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, IntPtr pid);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool unir);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  // Devuelve el foco a 'previa' colgándose un momento del hilo de la ventana que lo tiene ahora (sin pulsar teclas).
  public static void Devolver(IntPtr previa) {
    IntPtr ahora = GetForegroundWindow();
    if (ahora == previa) return;
    uint t1 = GetWindowThreadProcessId(ahora, IntPtr.Zero), t2 = GetWindowThreadProcessId(previa, IntPtr.Zero);
    AttachThreadInput(t2, t1, true);
    BringWindowToTop(previa);
    SetForegroundWindow(previa);
    AttachThreadInput(t2, t1, false);
  }
  [DllImport("user32.dll")] public static extern int GetSystemMetrics(int i);
  [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)] public struct SI { public int cb; public string r, d, t; public int x, y, w, h, xc, yc, a, flags; public short show, r2; public IntPtr r3, i, o, e; }
  [StructLayout(LayoutKind.Sequential)] public struct PI { public IntPtr hp, ht; public int pid, tid; }
  [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)] static extern bool CreateProcess(string app, string cmd, IntPtr pa, IntPtr ta, bool inh, uint fl, IntPtr env, string dir, ref SI si, out PI pi);
  [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
  // Lanza sin activar la ventana (STARTF_USESHOWWINDOW + SW_SHOWNOACTIVATE) y devuelve el PID.
  public static int Lanzar(string exe, string args) {
    var si = new SI(); si.cb = Marshal.SizeOf(typeof(SI)); si.flags = 1; si.show = 4;
    PI pi;
    if (!CreateProcess(exe, "\"" + exe + "\" " + args, IntPtr.Zero, IntPtr.Zero, false, 0, IntPtr.Zero, System.IO.Path.GetDirectoryName(exe), ref si, out pi))
      throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error());
    CloseHandle(pi.hp); CloseHandle(pi.ht);
    return pi.pid;
  }
  [DllImport("user32.dll", EntryPoint = "GetWindowThreadProcessId")] public static extern uint GetWindowThreadProcessId2(IntPtr h, out uint pid);
}
"@

$previa = [BuhoVentana]::GetForegroundWindow()
$colocada = $false
$p = Get-Process -Id ([BuhoVentana]::Lanzar($Exe, $ArgsLinea))
$null = $p.Handle   # para poder leer ExitCode al final
# Unity se pone delante varias veces al arrancar (ventana, D3D, primer fotograma): durante los primeros
# 15 s, cada vez que su ventana coge el foco se manda detrás, a su esquina, y se devuelve el foco.
$limite = (Get-Date).AddSeconds([Math]::Min(15, $Segundos))
while (-not $p.HasExited -and (Get-Date) -lt $limite) {
  Start-Sleep -Milliseconds 100
  $p.Refresh()
  $h = $p.MainWindowHandle
  if ($h -eq [IntPtr]::Zero) { continue }
  $fg = [BuhoVentana]::GetForegroundWindow()
  $pidFg = [uint32]0
  [void][BuhoVentana]::GetWindowThreadProcessId2($fg, [ref]$pidFg)
  if ($pidFg -eq $p.Id -or -not $colocada) {
    $sw = [BuhoVentana]::GetSystemMetrics(0); $sh = [BuhoVentana]::GetSystemMetrics(1)
    # HWND_BOTTOM = 1; SWP_NOSIZE = 1, SWP_NOACTIVATE = 0x10
    [void][BuhoVentana]::SetWindowPos($h, [IntPtr]1, $sw - $Ancho - 20, $sh - $Alto - 80, 0, 0, 0x11)
    if ($previa -ne [IntPtr]::Zero) { [BuhoVentana]::Devolver($previa) }
    $colocada = $true
  }
}
if (-not $p.WaitForExit(($Segundos + 30) * 1000)) { $p.Kill(); Write-Output "CORTADO"; exit 0 }
Write-Output $p.ExitCode
