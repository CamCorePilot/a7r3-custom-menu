param([uint32]$TargetPid)
# Read-only probe: attach to the target's console and read the input/output mode flags and the number of pending input events.
Add-Type -Namespace W -Name K -MemberDefinition @'
[DllImport("kernel32.dll", SetLastError=true)] public static extern bool FreeConsole();
[DllImport("kernel32.dll", SetLastError=true)] public static extern bool AttachConsole(uint pid);
[DllImport("kernel32.dll", SetLastError=true, CharSet=CharSet.Unicode)] public static extern IntPtr CreateFile(string n, uint a, uint s, IntPtr sa, uint c, uint f, IntPtr t);
[DllImport("kernel32.dll", SetLastError=true)] public static extern bool GetConsoleMode(IntPtr h, out uint m);
[DllImport("kernel32.dll", SetLastError=true)] public static extern bool GetNumberOfConsoleInputEvents(IntPtr h, out uint n);
[DllImport("kernel32.dll")] public static extern bool CloseHandle(IntPtr h);
[DllImport("kernel32.dll", SetLastError=true)] public static extern uint GetConsoleProcessList(uint[] l, uint n);
[DllImport("kernel32.dll", CharSet=CharSet.Unicode)] public static extern uint GetConsoleTitle(System.Text.StringBuilder t, uint n);
'@
[void][W.K]::FreeConsole()
if (-not [W.K]::AttachConsole($TargetPid)) { 'AttachConsole failed: ' + [Runtime.InteropServices.Marshal]::GetLastWin32Error(); exit 1 }
[uint32]$GR = 2147483648
$in = [W.K]::CreateFile('CONIN$', $GR, 3, [IntPtr]::Zero, 3, 0, [IntPtr]::Zero)
$out = [W.K]::CreateFile('CONOUT$', $GR, 3, [IntPtr]::Zero, 3, 0, [IntPtr]::Zero)
[uint32]$m = 0; [uint32]$n = 0; [uint32]$om = 0
$ok1 = [W.K]::GetConsoleMode($in, [ref]$m)
$ok2 = [W.K]::GetNumberOfConsoleInputEvents($in, [ref]$n)
$ok3 = [W.K]::GetConsoleMode($out, [ref]$om)
$names = @{ 0x1='PROCESSED_INPUT'; 0x2='LINE_INPUT'; 0x4='ECHO_INPUT'; 0x8='WINDOW_INPUT'; 0x10='MOUSE_INPUT'; 0x20='INSERT_MODE'; 0x40='QUICK_EDIT'; 0x80='EXTENDED_FLAGS'; 0x200='VIRTUAL_TERMINAL_INPUT' }
$flags = ($names.Keys | Sort-Object | Where-Object { $m -band $_ } | ForEach-Object { $names[$_] }) -join '|'
'input mode  ok={0} 0x{1:X} = {2}' -f $ok1, $m, $flags
'pending input events ok={0} n={1}' -f $ok2, $n
$onames = @{ 0x1='PROCESSED_OUTPUT'; 0x2='WRAP_AT_EOL'; 0x4='VIRTUAL_TERMINAL_PROCESSING'; 0x8='DISABLE_NEWLINE_AUTO_RETURN'; 0x10='LVB_GRID_WORLDWIDE' }
$oflags = ($onames.Keys | Sort-Object | Where-Object { $om -band $_ } | ForEach-Object { $onames[$_] }) -join '|'
'output mode ok={0} 0x{1:X} = {2}' -f $ok3, $om, $oflags
$l = New-Object 'uint32[]' 64; $c = [W.K]::GetConsoleProcessList($l, 64); 'console process list: ' + (($l[0..([Math]::Max($c,1)-1)] | ForEach-Object { $pp = Get-Process -Id $_ -ErrorAction SilentlyContinue; '{0}({1})' -f $_, $(if($pp){$pp.ProcessName}else{'?'}) }) -join ', ')
$t = New-Object System.Text.StringBuilder 256; [void][W.K]::GetConsoleTitle($t, 256); 'console title: ' + $t.ToString()
[void][W.K]::CloseHandle($in); [void][W.K]::CloseHandle($out); [void][W.K]::FreeConsole()
