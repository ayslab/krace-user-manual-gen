# Horizon(VDI) 창에 입력 전달. 좌표는 창 기준(capture_vdi.ps1 캡처 이미지 픽셀).
# 사용: pwsh -File vdi_input.ps1 -Action click|wheel|key -X 창X -Y 창Y [-N 휠칸수(+위/-아래)] [-Key zoomout|zoomreset]
# 주의: -File 실행 시 위치 인수 "-4" 같은 음수는 무시되므로 반드시 이름 지정(-N -4)으로 넘긴다.
# 클릭 허용 범위 검사는 호출 측(drive_tabs.py)이 한다.
param([string]$Action, [int]$X = 0, [int]$Y = 0, [int]$N = 0, [string]$Key = "")
Add-Type @"
using System; using System.Runtime.InteropServices;
public class U {
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern int GetSystemMetrics(int i);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f, int dx, int dy, int d, IntPtr e);
  [DllImport("user32.dll")] public static extern void keybd_event(byte k, byte s, uint f, IntPtr e);
  public struct RECT { public int L, T, R, B; }
}
"@
[U]::SetProcessDPIAware() | Out-Null
$h = (Get-Process horizon-client | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1).MainWindowHandle
# 포그라운드 전환(Alt 키를 한 번 눌러 전환 제한을 푼다)
if ([U]::GetForegroundWindow() -ne $h) {
  [U]::keybd_event(0x12, 0, 0, [IntPtr]::Zero); [U]::keybd_event(0x12, 0, 2, [IntPtr]::Zero)
  [U]::SetForegroundWindow($h) | Out-Null; Start-Sleep -Milliseconds 400
}
if ([U]::GetForegroundWindow() -ne $h) { throw "Horizon 창을 앞으로 가져오지 못했습니다." }
$r = New-Object U+RECT; [U]::GetWindowRect($h, [ref]$r) | Out-Null
$sx = $r.L + $X; $sy = $r.T + $Y
# 이동 후 미세 흔들기: VDI 쪽 커서 위치 동기화용(안전장치)
function Move-Jiggle { for ($i = 0; $i -lt 4; $i++) {
  [U]::mouse_event(1, 3, 0, 0, [IntPtr]::Zero); Start-Sleep -Milliseconds 40
  [U]::mouse_event(1, -3, 0, 0, [IntPtr]::Zero); Start-Sleep -Milliseconds 40 } }
# 커서 이동은 입력 이벤트(가상 데스크톱 절대좌표)로 보낸다.
function Move-Abs([int]$x, [int]$y) {
  $vx = [U]::GetSystemMetrics(76); $vy = [U]::GetSystemMetrics(77); $vw = [U]::GetSystemMetrics(78); $vh = [U]::GetSystemMetrics(79)
  $nx = [int](($x - $vx) * 65535 / ($vw - 1)); $ny = [int](($y - $vy) * 65535 / ($vh - 1))
  [U]::mouse_event(0x8001 -bor 0x4000, $nx, $ny, 0, [IntPtr]::Zero) }
if ($Action -in "click", "wheel") { Move-Abs $sx $sy; Start-Sleep -Milliseconds 80; Move-Jiggle; Start-Sleep -Milliseconds 100 }
switch ($Action) {
  "click" {
            [U]::mouse_event(2, 0, 0, 0, [IntPtr]::Zero); [U]::mouse_event(4, 0, 0, 0, [IntPtr]::Zero) }
  "wheel" {
            $step = [Math]::Sign($N); for ($i = 0; $i -lt [Math]::Abs($N); $i++) {
              [U]::mouse_event(0x800, 0, 0, 120 * $step, [IntPtr]::Zero); Start-Sleep -Milliseconds 120 } }
  "key"   { $vk = @{ zoomout = 0xBD; zoomreset = 0x30 }[$Key]   # Ctrl + '-' / Ctrl + '0'
            if (-not $vk) { throw "허용되지 않은 키: $Key" }
            [U]::keybd_event(0x11, 0, 0, [IntPtr]::Zero); [U]::keybd_event([byte]$vk, 0, 0, [IntPtr]::Zero)
            [U]::keybd_event([byte]$vk, 0, 2, [IntPtr]::Zero); [U]::keybd_event(0x11, 0, 2, [IntPtr]::Zero) }
  default { throw "알 수 없는 동작: $Action" }
}
"ok $Action N=$N screen=($sx,$sy)"
