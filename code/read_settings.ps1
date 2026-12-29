# Opens Windows Settings pages and writes down which buttons are on each one.
#
#   powershell -ExecutionPolicy Bypass -File read_settings.ps1 -Max 20
#
# It reads the next pages from pages.txt that are not in raw_pages.jsonl yet.
# It never presses a setting. It only opens pages, picks from the left menu,
# and unfolds "Show more settings" sections.
# Only buttons and rows with a fixed Microsoft ID are kept. Plain text is skipped,
# because it can hold private values such as the device ID. Your apps, devices,
# name and email are left out too.
param([int]$Max = 20)

Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$A = [Windows.Automation.AutomationElement]
$T = [Windows.Automation.TreeScope]
$Type = [Windows.Automation.ControlType]
$pagesFile = Join-Path $PSScriptRoot 'pages.txt'
$outFile = Join-Path $PSScriptRoot 'raw_pages.jsonl'

$keep = '^(SystemSettings_|SettingsPage)'
$drop = '_StorageSense_Breakdown_|SystemSettings_Users_GetPCFriendlyName_EntityItem|SystemTrayAppListItem|_DefaultApps_App_|_Audio_Device_|_Audio_Mixer_App|CollectionHeader|RenamePC_EntityItem'

function By($property, $value) { New-Object Windows.Automation.PropertyCondition($property, $value) }

function Find-Settings {
    $both = New-Object Windows.Automation.AndCondition((By $A::NameProperty 'Settings'), (By $A::ClassNameProperty 'ApplicationFrameWindow'))
    $A::RootElement.FindFirst($T::Children, $both)
}

function Get-PagePath($window) {
    $bar = $window.FindFirst($T::Descendants, (By $A::AutomationIdProperty 'PermanentNavigationViewBreadcrumbBar'))
    if (-not $bar) { return '' }
    @($bar.FindAll($T::Descendants, (By $A::ControlTypeProperty $Type::Button)) | ForEach-Object { $_.Current.Name }) -join ' > '
}

# Main menu pages are a plain list of sub-pages. All other pages use the scroll area.
function Get-Body($window) {
    foreach ($id in 'ItemsControlScrollViewer', 'settingPagesList') {
        $body = $window.FindFirst($T::Descendants, (By $A::AutomationIdProperty $id))
        if ($body) { return $body }
    }
}

function Open-Page($line) {
    # "row:System > About" opens the menu page, then the row called About in its list.
    if ($line -like 'row:*') {
        $menu, $row = $line.Substring(4) -split ' > ', 2
        Open-Page 'menu:Windows Update'; Start-Sleep -Milliseconds 700
        Open-Page "menu:$menu"
        for ($n = 0; $n -lt 12; $n++) {
            Start-Sleep -Milliseconds 300
            $body = Get-Body (Find-Settings)
            if (-not $body -or $body.Current.AutomationId -ne 'settingPagesList') { continue }
            $both = New-Object Windows.Automation.AndCondition((By $A::NameProperty $row), (By $A::ControlTypeProperty $Type::ListItem))
            $item = $body.FindFirst($T::Descendants, $both)
            if ($item) { $item.GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern).Invoke(); return }
        }
        return
    }
    if ($line -notlike 'menu:*') { Start-Process "ms-settings:$line"; return }
    $both = New-Object Windows.Automation.AndCondition((By $A::NameProperty $line.Substring(5)), (By $A::ClassNameProperty 'Microsoft.UI.Xaml.Controls.NavigationViewItem'))
    $item = (Find-Settings).FindFirst($T::Descendants, $both)
    if ($item) { $item.GetCurrentPattern([Windows.Automation.SelectionItemPattern]::Pattern).Select() }
}

# Wait until the page has stopped loading: same path and same item count twice.
function Wait-Page($before) {
    $clock = [Diagnostics.Stopwatch]::StartNew(); $last = ''
    while ($clock.Elapsed.TotalSeconds -lt 6) {
        Start-Sleep -Milliseconds 350
        $window = Find-Settings
        if (-not $window) { continue }
        $path = Get-PagePath $window
        if ($path -eq $before -and $clock.Elapsed.TotalSeconds -lt 2) { continue }
        $body = Get-Body $window
        $count = if ($body) { $body.FindAll($T::Descendants, [Windows.Automation.Condition]::TrueCondition).Count } else { 0 }
        $now = "$path|$count"
        if ($count -gt 0 -and $now -eq $last) { return $path }
        $last = $now
    }
    # Long app lists keep loading. The fixed buttons are there already, so go on.
    if ($count -gt 0) { return $path }
    return ''
}

function Read-Items($body) {
    if ($body.Current.AutomationId -eq 'settingPagesList') {
        foreach ($row in $body.FindAll($T::Descendants, (By $A::ControlTypeProperty $Type::Group))) {
            # ListViewHeaderItem rows are only headings, such as "Vision".
            if ($row.Current.Name -and $row.Current.ClassName -ne 'ListViewHeaderItem') { [pscustomobject]@{ name = ($row.Current.Name -replace '\s+', ' ').Trim(); type = 'Group'; class = 'SubPage'; id = 'settingPagesList' } }
        }
        return
    }
    foreach ($element in $body.FindAll($T::Descendants, [Windows.Automation.Condition]::TrueCondition)) {
        $i = $element.Current
        if ($i.Name -and $i.ControlType -ne $Type::Text -and $i.AutomationId -match $keep -and $i.AutomationId -notmatch $drop) {
            # Folder paths are private, so cut them out of the name.
            $name = (($i.Name -replace '\s+', ' ') -replace ':? ?[A-Z]:\\[^,]*', '').Trim()
            [pscustomobject]@{ name = $name; type = $i.ControlType.ProgrammaticName.Replace('ControlType.', ''); class = $i.ClassName; id = $i.AutomationId }
        }
    }
}

if (-not (Find-Settings)) { Start-Process 'ms-settings:'; Start-Sleep -Seconds 3 }

$done = @{}
if (Test-Path $outFile) { Get-Content $outFile -Encoding UTF8 | ForEach-Object { $done[($_ | ConvertFrom-Json).link] = $true } }
$todo = @(Get-Content $pagesFile | Where-Object { $_ -and $_ -notlike '#*' -and -not $done[$_] })
$clock = [Diagnostics.Stopwatch]::StartNew(); $read = 0
$utf8 = New-Object Text.UTF8Encoding($false)

foreach ($line in $todo | Select-Object -First $Max) {
    if ($clock.Elapsed.TotalSeconds -gt 50) { break }
    $before = Get-PagePath (Find-Settings)
    Open-Page $line
    $path = Wait-Page $before
    if ($path -eq $before) {
        # Either the link is missing here or it opened the same page. Try again
        # from a neutral page to find out which.
        Open-Page 'menu:Gaming'; $before = Wait-Page $before
        Open-Page $line; $path = Wait-Page $before
    }
    $items = @(); $status = 'ok'
    if (-not $path) { $status = 'could not read' }
    elseif ($path -eq $before) { $status = 'not on this laptop' }
    else {
        $body = Get-Body (Find-Settings)
        foreach ($fold in $body.FindAll($T::Descendants, (By $A::ClassNameProperty 'ExpanderToggleButton'))) {
            try {
                $pattern = $fold.GetCurrentPattern([Windows.Automation.ExpandCollapsePattern]::Pattern)
                if ($pattern.Current.ExpandCollapseState -eq 'Collapsed') { $pattern.Expand() }
            } catch { }
        }
        Start-Sleep -Milliseconds 300
        $items = @(Read-Items $body)
        if ((Get-PagePath (Find-Settings)) -ne $path) { $status = 'page changed while reading'; $items = @() }
    }
    $record = [ordered]@{ link = [string]$line; path = $path; status = $status; items = $items }
    [IO.File]::AppendAllText($outFile, (($record | ConvertTo-Json -Depth 4 -Compress) + "`n"), $utf8)
    $read++
    "{0,-42} {1,-60} {2,3} items  {3}" -f $line, $path, $items.Count, $(if ($status -ne 'ok') { $status })
}
"read $read this time, $($todo.Count - $read) left, $([int]$clock.Elapsed.TotalSeconds) seconds"
