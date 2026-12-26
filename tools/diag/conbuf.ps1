param([uint32]$TargetPid, [int]$MaxRows = 400)
# Read-only: attach to the target's console and print the text of its screen buffer (what conhost really holds).
Add-Type -Namespace W -Name B -MemberDefinition @'
[StructLayout(LayoutKind.Sequential)] public struct COORD { public short X; public short Y; }
[StructLayout(LayoutKind.Sequential)] public struct SMALL_RECT { public short Left, Top, Right, Bottom; }
[StructLayout(LayoutKind.Sequential)] public struct CSBI { public COORD dwSize; public COORD dwCursorPosition; public ushort wAttributes; public SMALL_RECT srWindow; public COORD dwMaximumWindowSize; }
[DllImport("kernel32.dll", SetLastError=true)] public static extern bool FreeConsole();
[DllImport("kernel32.dll", SetLastError=true)] public static extern bool AttachConsole(uint pid);
[DllImport("kernel32.dll", SetLastError=true, CharSet=CharSet.Unicode)] public static extern IntPtr CreateFile(string n, uint a, uint s, IntPtr sa, uint c, uint f, IntPtr t);
[DllImport("kernel32.dll", SetLastError=true)] public static extern bool GetConsoleScreenBufferInfo(IntPtr h, out CSBI i);
[DllImport("kernel32.dll", SetLastError=true, CharSet=CharSet.Unicode)] public static extern bool ReadConsoleOutputCharacter(IntPtr h, System.Text.StringBuilder b, uint n, COORD c, out uint r);
[DllImport("kernel32.dll")] public static extern bool CloseHandle(IntPtr h);
'@
[void][W.B]::FreeConsole()
if (-not [W.B]::AttachConsole($TargetPid)) { 'AttachConsole failed: ' + [Runtime.InteropServices.Marshal]::GetLastWin32Error(); exit 1 }
[uint32]$GR = 2147483648
$out = [W.B]::CreateFile('CONOUT$', $GR, 3, [IntPtr]::Zero, 3, 0, [IntPtr]::Zero)
$i = New-Object W.B+CSBI
[void][W.B]::GetConsoleScreenBufferInfo($out, [ref]$i)
'buffer {0}x{1}  cursor=({2},{3})  window top={4} bottom={5}' -f $i.dwSize.X, $i.dwSize.Y, $i.dwCursorPosition.X, $i.dwCursorPosition.Y, $i.srWindow.Top, $i.srWindow.Bottom
$last = [int]$i.dwCursorPosition.Y
$first = [Math]::Max(0, $last - $MaxRows)
$sb = New-Object System.Text.StringBuilder ([int]$i.dwSize.X + 2)
for ($y = $first; $y -le $last; $y++) {
  [void]$sb.Clear()
  $c = New-Object W.B+COORD; $c.X = 0; $c.Y = [int16]$y
  [uint32]$r = 0
  [void][W.B]::ReadConsoleOutputCharacter($out, $sb, [uint32]$i.dwSize.X, $c, [ref]$r)
  '{0,4}| {1}' -f $y, $sb.ToString().TrimEnd()
}
[void][W.B]::CloseHandle($out); [void][W.B]::FreeConsole()
