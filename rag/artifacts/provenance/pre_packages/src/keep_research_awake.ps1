param([int]$PollIntervalSeconds = 30)
$ErrorActionPreference = 'Stop'
if ($PollIntervalSeconds -le 0 -or $PollIntervalSeconds -gt 60) { throw 'Polling interval must be within 1..60 seconds' }
Add-Type -TypeDefinition @'
using System.Runtime.InteropServices;
public static class ResearchExecutionLease {
    private const uint Continuous = 0x80000000;
    private const uint SystemRequired = 0x00000001;
    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern uint SetThreadExecutionState(uint flags);
    public static bool Acquire() { return SetThreadExecutionState(Continuous | SystemRequired) != 0; }
    public static void Release() { SetThreadExecutionState(Continuous); }
}
'@
try {
    if (-not [ResearchExecutionLease]::Acquire()) { throw 'Windows did not grant the temporary execution lease' }
    Write-Output 'Temporary system-awake lease active while the research trainers run.'
    while ($true) {
        $trainers = @(Get-CimInstance Win32_Process -Filter "Name = 'python.exe'" | Where-Object {
            $_.CommandLine -match 'train_anchored_joint\.py|train_recsys_portable\.py' -and
            $_.CommandLine -match 'DATN|electronics'
        })
        if ($trainers.Count -eq 0) { break }
        Start-Sleep -Seconds $PollIntervalSeconds
    }
}
finally {
    [ResearchExecutionLease]::Release()
    Write-Output 'Temporary execution lease released. System power-plan settings were not changed.'
}
