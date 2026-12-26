# Runs inside Windows: writes down the programs in its Start menu, one a line, for vatayana-local-office.
$here = '\\tsclient\vatayana'
$shell = New-Object -ComObject WScript.Shell
$pictures = $false
try {
    Add-Type -AssemblyName System.Drawing
    Add-Type -Namespace Vatayana -Name Icons -MemberDefinition '[DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern uint PrivateExtractIcons(string file, int index, int wide, int high, IntPtr[] icons, uint[] ids, uint count, uint flags);'
    $pictures = $true
} catch { }

function Picture($file, $index) {
    if (-not $pictures) { return '' }
    try {
        $icons = New-Object IntPtr[] 1
        $ids = New-Object UInt32[] 1
        if ([Vatayana.Icons]::PrivateExtractIcons($file, $index, 128, 128, $icons, $ids, 1, 0) -lt 1 -or $icons[0] -eq [IntPtr]::Zero) { return '' }
        $memory = New-Object System.IO.MemoryStream
        [System.Drawing.Icon]::FromHandle($icons[0]).ToBitmap().Save($memory, [System.Drawing.Imaging.ImageFormat]::Png)
        return [Convert]::ToBase64String($memory.ToArray())
    } catch { return '' }
}

$found = New-Object System.Collections.Generic.List[string]
$seen = @{}
$menus = "$env:ProgramData\Microsoft\Windows\Start Menu\Programs", "$env:APPDATA\Microsoft\Windows\Start Menu\Programs"
foreach ($file in Get-ChildItem -LiteralPath $menus -Filter *.lnk -Recurse -File -ErrorAction SilentlyContinue) {
    try {
        $link = $shell.CreateShortcut($file.FullName)
        $program = $link.TargetPath
        # One that needs more than its own name to start can't be opened from outside.
        if ($program -notlike '*.exe' -or $link.Arguments -or $program -like "$env:windir\*" -or $seen[$program]) { continue }
        if (-not (Test-Path -LiteralPath $program -PathType Leaf)) { continue }
        $seen[$program] = $true
        $from, $index = $program, 0
        if ($link.IconLocation -match '^(.+),(-?\d+)$') { $from, $index = [Environment]::ExpandEnvironmentVariables($matches[1]), [int]$matches[2] }
        $picture = Picture $from $index
        if (-not $picture) { $picture = Picture $program 0 }
        $found.Add((ConvertTo-Json -Compress @{ name = $file.BaseName; path = $program; icon = $picture }))
    } catch { }
}
[IO.File]::WriteAllLines("$here\found.new", $found)
Move-Item -LiteralPath "$here\found.new" -Destination "$here\found" -Force
