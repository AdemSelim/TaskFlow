$ErrorActionPreference = 'Stop'
$src = Join-Path $PSScriptRoot 'dist\TaskFlow'
if (-not (Test-Path (Join-Path $src 'TaskFlow.exe'))) { throw 'Build TaskFlow first.' }
if (Get-Process -Name TaskFlow -ErrorAction SilentlyContinue) { throw 'Close TaskFlow using its tray menu, then retry.' }
$base = Join-Path $env:LOCALAPPDATA 'TaskFlow'
$dest = Join-Path $base 'app'
$stage = Join-Path $base ('install-' + [Guid]::NewGuid().ToString('N'))
$backup = Join-Path $base ('backup-' + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Force -Path $base | Out-Null
$oldData = Join-Path $PSScriptRoot 'gorevler.json'
$newData = Join-Path $base 'gorevler.json'
if ((Test-Path $oldData) -and -not (Test-Path $newData)) {
    Copy-Item -LiteralPath $oldData -Destination $newData
}
Copy-Item -LiteralPath $src -Destination $stage -Recurse
try {
    if (Test-Path $dest) { Move-Item -LiteralPath $dest -Destination $backup }
    Move-Item -LiteralPath $stage -Destination $dest
} catch {
    if ((Test-Path $backup) -and -not (Test-Path $dest)) { Move-Item -LiteralPath $backup -Destination $dest }
    throw
}
$exe = Join-Path $dest 'TaskFlow.exe'
$shell = New-Object -ComObject WScript.Shell
$desktop = [Environment]::GetFolderPath('DesktopDirectory')
$link = $shell.CreateShortcut((Join-Path $desktop 'TaskFlow.lnk'))
$link.TargetPath = $exe
$link.WorkingDirectory = $dest
$link.IconLocation = "$exe,0"
$link.Description = 'TaskFlow - Task and reminder manager'
$link.Save()
# Keep prior explicit automatic-start preference, but retarget it to installed EXE.
$key = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
$existing = Get-ItemProperty -Path $key -Name TaskFlow -ErrorAction SilentlyContinue
if ($null -ne $existing) {
    $cmd = '"' + $exe + '"'
    if ($existing.TaskFlow -match '(?:^|\s)--hidden(?:\s|$)') { $cmd += ' --hidden' }
    Set-ItemProperty -Path $key -Name TaskFlow -Value $cmd
}
if (Test-Path $backup) { Remove-Item -LiteralPath $backup -Recurse -Force }
Write-Host "Desktop shortcut created. Installed: $exe"
Write-Host "Task data: $newData"
