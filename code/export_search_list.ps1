# Saves the phrases Windows uses for its own Settings search box as plain JSON.
# It only reads a Windows file. It changes nothing.
#
#   powershell -ExecutionPolicy Bypass -File export_search_list.ps1 -Out list.json
param([Parameter(Mandatory)][string]$Out)

Add-Type -TypeDefinition @'
using System; using System.Runtime.InteropServices; using System.Text;
public class WindowsText {
    [DllImport("shlwapi.dll", CharSet = CharSet.Unicode)]
    static extern int SHLoadIndirectString(string source, StringBuilder text, int size, IntPtr reserved);
    public static string Read(string source) {
        var text = new StringBuilder(8192);
        return !string.IsNullOrEmpty(source) && SHLoadIndirectString(source, text, 8192, IntPtr.Zero) == 0 ? text.ToString() : "";
    }
}
'@
$file = Get-ChildItem 'C:\Windows\ImmersiveControlPanel\Settings' -Filter '*.xml' | Sort-Object LastWriteTime -Descending | Select-Object -First 1
[xml]$list = [IO.File]::ReadAllText($file.FullName)
$entries = foreach ($entry in $list.PCSettings.SearchableContent) {
    if (-not $entry.SettingIdentity.SettingPaths) { continue }
    $ids = @(foreach ($path in $entry.SettingIdentity.SettingPaths.Path) { @($path.Node)[-1].'#text' })
    [ordered]@{
        title = [WindowsText]::Read($entry.SettingInformation.Description)
        phrases = [WindowsText]::Read($entry.SettingInformation.HighKeywords)
        buttons = @($ids | Sort-Object -Unique)
        page_code = [string]@(@($entry.SettingIdentity.SettingPaths.Path)[0].Node | Where-Object Type -eq 'Page' | ForEach-Object { $_.'#text' })[-1]
    }
}
[IO.File]::WriteAllText($Out, (ConvertTo-Json @($entries) -Depth 4 -Compress), (New-Object Text.UTF8Encoding($false)))
"saved $(@($entries).Count) entries"
