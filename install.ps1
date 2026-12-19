# Personal Work Agent のインストーラ（Windows PowerShell）。
#
#   irm https://raw.githubusercontent.com/sho5168/personal-work-agent/main/install.ps1 | iex
#   .\install.ps1 [-Local] [-Channel latest|main] [-Vault PATH] [-Connector 説明] [-Entrance claude-code|antigravity|codex|cursor] [-Yes] [-OverwriteConfig] [-NoDoctor]
#
# 引数を付けて GitHub から直接実行するとき:
#   & ([scriptblock]::Create((irm https://raw.githubusercontent.com/sho5168/personal-work-agent/main/install.ps1))) -Vault "$HOME\Documents\Agent Memory" -Yes
#
# 入口は -Entrance で選ぶ（claude-code が既定。antigravity・codex・cursor も選べる。-Host は PowerShell の自動変数と紛らわしいので使わない。旧名 -HostName も同じ意味）。
# やること: 入口にプラグインを入れる（入っていれば更新）→ 初回設定（scripts/setup.py）→ 点検（scripts/doctor.py）。
# 版: 既定（-Channel latest）は、公開された最新の版（タグ v*）を入れる。main の開発中の状態にしたいときだけ -Channel main。
#     git で入れる入口（Antigravity の git 経由・Cursor）に効く。Claude Code・Codex は、それぞれの plugin marketplace の取り方に従う。
# 管理者権限は使わない。記憶フォルダの場所は利用者が決める。
param(
    [switch]$Local,
    [string]$Channel = 'latest',
    [string]$Vault = '',
    [string]$Connector = '',
    [string]$Entrance = '',
    [string]$HostName = '',
    [switch]$Yes,
    [switch]$OverwriteConfig,
    [switch]$NoDoctor
)

$ErrorActionPreference = 'Stop'
$Repo = 'sho5168/personal-work-agent'
$Plugin = 'personal-work-agent'
$PluginId = "$Plugin@$Plugin"

try {
    [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
    $OutputEncoding = [System.Text.Encoding]::UTF8
} catch { }
$env:PYTHONUTF8 = '1'

function Say([string]$Text) { Write-Host $Text }
function Die([string]$Text) { Write-Host "✗ $Text" -ForegroundColor Red; exit 1 }
# 外部コマンドの標準エラーを捨てて呼ぶ。Windows PowerShell 5.1 では、$ErrorActionPreference = 'Stop' のまま 2>$null で
# 呼ぶと、コマンドが標準エラーに書いただけで例外になる（WindowsApps の python3 スタブなど）。ここで例外を止めて終了コードで判断する。
function Invoke-Quiet([scriptblock]$Block) {
    $saved = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    $global:LASTEXITCODE = 1
    try { & $Block } catch { $global:LASTEXITCODE = 1 } finally { $ErrorActionPreference = $saved }
}
# 外部コマンドを、失敗しても続けたい場面で呼ぶ（出力は捨てない）。$ErrorActionPreference = 'Stop' のままだと、Windows PowerShell 5.1 は
# コマンドが標準エラーに書いただけで例外にするので、ここでは 'Continue' にして、成否は呼び出し側が $LASTEXITCODE で見る。
function Invoke-Native([scriptblock]$Block) {
    $saved = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    $global:LASTEXITCODE = 0
    try { & $Block } catch { $global:LASTEXITCODE = 1 } finally { $ErrorActionPreference = $saved }
}
# バージョン名のフォルダを、数値で比べて一番新しいものを返す（名前の辞書順だと 0.9.0 が 0.14.2 より新しいと誤る）
function Get-LatestVersionDir([string]$Parent) {
    Get-ChildItem -Directory $Parent -ErrorAction SilentlyContinue |
        Sort-Object { [regex]::Replace($_.Name, '\d+', { param($m) $m.Value.PadLeft(10, '0') }) } |
        Select-Object -Last 1
}

$Channel = $Channel.Trim().ToLower()
if (@('latest', 'main') -notcontains $Channel) { Die "-Channel は latest / main のどちらか（指定値: $Channel）" }
if ($Entrance -eq '') { $Entrance = $HostName }
$Target = 'claude-code'
if ($Entrance -ne '') { $Target = $Entrance.Trim().ToLower() }
if (@('claude-code', 'antigravity', 'codex', 'cursor') -notcontains $Target) { Die "-Entrance は claude-code / antigravity / codex / cursor のどれか（指定値: $Target）" }

# --- 前提の確認 ---
if ($Target -eq 'codex' -and -not (Get-Command codex -ErrorAction SilentlyContinue)) {
    Write-Host '✗ Codex（codex コマンド）が見つからない。先に入れてから、もう一度実行する。' -ForegroundColor Red
    Write-Host '  入れ方: https://developers.openai.com/codex'
    exit 1
}
if ($Target -eq 'cursor' -and -not $Local -and -not (Get-Command git -ErrorAction SilentlyContinue)) {
    Die 'git が見つからない（クローンして入れる）。git を入れてから、もう一度実行する'
}
if ($Target -eq 'antigravity' -and -not $Local -and -not (Get-Command agy -ErrorAction SilentlyContinue) -and -not (Get-Command git -ErrorAction SilentlyContinue)) {
    Die 'git が見つからない（agy も無いため、クローンして入れる）。git を入れてから、もう一度実行する'
}
if ($Target -eq 'claude-code' -and -not (Get-Command claude -ErrorAction SilentlyContinue)) {
    Write-Host '✗ Claude Code（claude コマンド）が見つからない。先に入れてから、もう一度実行する。' -ForegroundColor Red
    Write-Host '  入れ方: https://docs.claude.com/ja/docs/claude-code/setup'
    Write-Host '  （PowerShell の例: irm https://claude.ai/install.ps1 | iex ）'
    Write-Host '  入れたあとは、新しい PowerShell を開いてから実行する。'
    exit 1
}

$PyCommand = $null
$PyPrefix = @()
foreach ($candidate in @(@('py', '-3'), @('python3'), @('python'))) {
    if (-not (Get-Command $candidate[0] -ErrorAction SilentlyContinue)) { continue }
    $extra = @()
    if ($candidate.Count -gt 1) { $extra = @($candidate[1..($candidate.Count - 1)]) }
    Invoke-Quiet { & $candidate[0] @extra -I -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' 2>$null } | Out-Null
    if ($LASTEXITCODE -eq 0) { $PyCommand = $candidate[0]; $PyPrefix = $extra; break }
}
if (-not $PyCommand) { Die 'Python 3.9 以上が見つからない。https://www.python.org/downloads/ から入れる（「Add python.exe to PATH」にチェック）' }
function Py { & $PyCommand @PyPrefix -X utf8 @args }

$HaveTarget = ($Vault -ne '') -or ($Connector -ne '')
if (-not $HaveTarget -and ([Console]::IsInputRedirected -or $Yes)) {
    Die '記憶フォルダの場所は利用者が決めます（-Yes だけでは選びません）。-Vault PATH で場所を付けて、もう一度実行する（端末があれば、-Yes なしで実行すると一覧から選べる）'
}

# 公開された一番新しい版のタグ（v0.45.0 の形）を、数値で比べて返す。見つからない・つながらないときは空文字
function Get-LatestTag {
    $best = $null
    $bestKey = $null
    $lines = Invoke-Quiet { & git ls-remote --tags --refs "https://github.com/$Repo" 2>$null }
    foreach ($line in @($lines)) {
        if ("$line" -match 'refs/tags/(v(\d+(?:\.\d+)*))$') {
            $key = [regex]::Replace($Matches[2], '\d+', { param($m) $m.Value.PadLeft(10, '0') })
            if ($null -eq $bestKey -or $key -gt $bestKey) { $bestKey = $key; $best = $Matches[1] }
        }
    }
    if ($best) { return $best }
    return ''
}

# git で入れる（$PluginDir と $Url を使う）。-Channel latest は最新のタグ、main は main。タグが見つからなければ main にして知らせる
function Install-WithGit {
    $tag = ''
    if ($Channel -eq 'latest') {
        $tag = Get-LatestTag
        if (-not $tag) { Say '  （公開された版のタグが見つからないので、main を入れる）' }
    }
    if (Test-Path (Join-Path $PluginDir '.git')) {
        if ($tag) {
            Say "  入っているので、最新の版 $tag に更新する"
            & git -C $PluginDir fetch --tags --force --quiet origin
            if ($LASTEXITCODE -eq 0) { & git -C $PluginDir -c advice.detachedHead=false checkout --quiet $tag }
            if ($LASTEXITCODE -ne 0) { Say '  （更新できなかった。入っているものをそのまま使う）' }
        } else {
            Invoke-Quiet { & git -C $PluginDir symbolic-ref -q HEAD *> $null } | Out-Null
            if ($LASTEXITCODE -eq 0) {
                Say '  入っているので、更新する（git pull）'
                & git -C $PluginDir pull --ff-only
            } else {
                Say '  入っているので、main に戻して更新する'
                & git -C $PluginDir fetch --quiet origin main
                if ($LASTEXITCODE -eq 0) { & git -C $PluginDir checkout --quiet -B main FETCH_HEAD }
            }
            if ($LASTEXITCODE -ne 0) { Say '  （更新できなかった。入っているものをそのまま使う）' }
        }
    } elseif (Test-Path $PluginDir) {
        Say "  既にある: $PluginDir（git のフォルダではないので、そのまま使う）"
    } else {
        if ($tag) {
            Say "  最新の版 $tag を入れる"
            & git -c advice.detachedHead=false clone --branch $tag --depth 1 $Url $PluginDir
        } else {
            & git clone $Url $PluginDir
        }
        if ($LASTEXITCODE -ne 0) { Die 'git clone が失敗した。GitHub への接続を確かめる' }
    }
}

# --- プラグインを入れる ---
function Get-LocalSource {
    if (-not $PSScriptRoot) { Die '-Local は、クローンした install.ps1 を直接実行したときだけ使える' }
    return $PSScriptRoot
}

if ($Target -eq 'antigravity') {
    Say '▶ Antigravity にプラグインを入れる'
    $PluginDir = Join-Path $HOME ".gemini/config/plugins/$Plugin"
    $Url = "https://github.com/$Repo"
    $Source = $Url
    if ($Local) {
        $Source = Get-LocalSource
        if (-not (Test-Path (Join-Path $Source '.antigravity-plugin/plugin.json'))) { Die "プラグインの定義が見つからない: $Source" }
    }
    if (Get-Command agy -ErrorAction SilentlyContinue) {
        & agy plugin install $Source
        if ($LASTEXITCODE -ne 0) { Die 'agy plugin install が失敗した。GitHub への接続を確かめる' }
    } elseif ($Local) {
        New-Item -ItemType Directory -Force (Split-Path $PluginDir) | Out-Null
        if (Test-Path $PluginDir) { Say "  既にある: $PluginDir（そのまま使う）" }
        else { Copy-Item -Recurse $Source $PluginDir }
    } else {
        New-Item -ItemType Directory -Force (Split-Path $PluginDir) | Out-Null
        Install-WithGit
    }
    $Version = ''
    try { $Version = [string]((Get-Content -Raw -Encoding UTF8 (Join-Path $PluginDir '.antigravity-plugin/plugin.json') | ConvertFrom-Json).version) } catch { }
} elseif ($Target -eq 'cursor') {
    Say '▶ Cursor にプラグインを入れる（ローカルのフォルダに置く）'
    $PluginDir = Join-Path $HOME ".cursor/plugins/local/$Plugin"
    $Url = "https://github.com/$Repo"
    New-Item -ItemType Directory -Force (Split-Path $PluginDir) | Out-Null
    if ($Local) {
        $Source = Get-LocalSource
        if (-not (Test-Path (Join-Path $Source '.cursor-plugin/plugin.json'))) { Die "プラグインの定義が見つからない: $Source" }
        if (Test-Path $PluginDir) { Say "  既にある: $PluginDir（そのまま使う）" }
        else { Copy-Item -Recurse $Source $PluginDir }
    } else {
        Install-WithGit
    }
    $Version = ''
    try { $Version = [string]((Get-Content -Raw -Encoding UTF8 (Join-Path $PluginDir '.cursor-plugin/plugin.json') | ConvertFrom-Json).version) } catch { }
} elseif ($Target -eq 'codex') {
    Say '▶ Codex にプラグインを入れる'
    $Source = $Repo
    if ($Local) {
        $Source = Get-LocalSource
        if (-not (Test-Path (Join-Path $Source '.claude-plugin/marketplace.json'))) { Die "プラグインの定義が見つからない: $Source" }
    }
    Invoke-Native { & codex plugin marketplace add $Source }
    if ($LASTEXITCODE -ne 0) { Say '  （追加できなかった、または既に追加済み。続ける）' }
    & codex plugin add $PluginId
    if ($LASTEXITCODE -ne 0) { Die 'プラグインを入れられなかった（codex plugin add）。GitHub への接続を確かめる' }
    $codexHome = $env:CODEX_HOME
    if (-not $codexHome) { $codexHome = Join-Path $HOME '.codex' }
    $found = Get-LatestVersionDir (Join-Path $codexHome "plugins/cache/$Plugin/$Plugin")
    $PluginDir = ''
    $Version = ''
    if ($found) { $PluginDir = $found.FullName; $Version = $found.Name }
} else {
$Source = $Repo
if ($Local) {
    if (-not $PSScriptRoot) { Die '-Local は、クローンした install.ps1 を直接実行したときだけ使える' }
    $Source = $PSScriptRoot
    if (-not (Test-Path (Join-Path $Source '.claude-plugin/marketplace.json'))) { Die "プラグインの定義が見つからない: $Source" }
}

Say "▶ マーケットプレイスを追加する（$Source）"
Invoke-Native { & claude plugin marketplace add $Source }
if ($LASTEXITCODE -ne 0) {
    Say '  追加できなかったので、既にある定義を更新する'
    Invoke-Native { & claude plugin marketplace update $Plugin }
    if ($LASTEXITCODE -ne 0) { Die 'マーケットプレイスを追加も更新もできない。GitHub への接続を確かめる' }
} else {
    Invoke-Quiet { & claude plugin marketplace update $Plugin *> $null } | Out-Null
}

# 入っているかは claude plugin list --json で確かめる
function Get-Installed {
    try {
        $text = (Invoke-Quiet { & claude plugin list --json 2>$null }) -join "`n"
        $data = $text | ConvertFrom-Json
    } catch { return $null }
    foreach ($entry in @($data)) {
        if ($entry.id -eq $PluginId) {
            $dir = $entry.installPath
            if ($entry.readFromFolder) { $dir = $entry.readFromFolder }
            return @{ Version = [string]$entry.version; Dir = [string]$dir }
        }
    }
    return $null
}

if (Get-Installed) {
    Say '▶ プラグインは入っているので、更新する'
    & claude plugin update $PluginId
    if ($LASTEXITCODE -ne 0) { Say '  （更新は変更なし、または失敗。入っているものをそのまま使う）' }
} else {
    Say '▶ プラグインを入れる'
    & claude plugin install $PluginId
    if ($LASTEXITCODE -ne 0) { Die 'プラグインを入れられなかった' }
}

$Info = Get-Installed
if (-not $Info) { Die 'プラグインが入った記録が見つからない。claude plugin list で確かめる' }
$Version = $Info.Version
$PluginDir = $Info.Dir
if (-not $PluginDir -or -not (Test-Path (Join-Path $PluginDir 'scripts/setup.py'))) {
    # 記録の場所に無いときは、既定の置き場所から最新を探す
    $configDir = $env:CLAUDE_CONFIG_DIR
    if (-not $configDir) { $configDir = Join-Path $HOME '.claude' }
    $found = Get-LatestVersionDir (Join-Path $configDir "plugins/cache/$Plugin/$Plugin")
    if ($found) { $PluginDir = $found.FullName }
}
}
if (-not $PluginDir -or -not (Test-Path (Join-Path $PluginDir 'scripts/setup.py'))) { Die '入れたプラグインの場所が見つからない（scripts/setup.py）' }
$Scripts = Join-Path $PluginDir 'scripts'

# --- 初回設定 ---
Say '▶ 初回設定（記憶フォルダの場所を決める）'
$SetupArgs = @()
if ($Vault -ne '') { $SetupArgs += @('--vault', $Vault) }
if ($Connector -ne '') { $SetupArgs += @('--connector', $Connector) }
if ($Entrance -ne '') { $SetupArgs += @('--host', $Target) }
if ($Yes) { $SetupArgs += '--yes' }
if ($OverwriteConfig) { $SetupArgs += '--overwrite-config' }
Py (Join-Path $Scripts 'setup.py') @SetupArgs
if ($LASTEXITCODE -ne 0) { Die "初回設定が終わらなかった。もう一度: python -X utf8 `"$(Join-Path $Scripts 'setup.py')`"" }

# --- 旧方式の自動読み込み（利用者の settings.json の登録）の移行（Claude Code のみ。失敗しても続ける） ---
# 会話の始めの自動読み込みは、プラグインの hooks/hooks.json が行う。旧方式の登録が残っていると二重に入るので、あれば外す。
if ($Target -eq 'claude-code') {
    Invoke-Native { Py (Join-Path $Scripts 'setup.py') --claude-autoload off }
}

# --- 点検 ---
if (-not $NoDoctor) {
    Say ''
    Say '▶ 点検（doctor）'
    $doctor = Join-Path $Scripts 'doctor.py'
    if (-not (Test-Path $doctor)) {
        Say "  （入っているプラグインの版に doctor が無い。claude plugin update $PluginId のあと、再実行する）"
    } else {
        Py $doctor --host $Target
        if ($LASTEXITCODE -ne 0) { Say '  （✗ の項目は、→ の案内で直せる。直したら doctor をもう一度実行する）' }
    }
}

# --- 結果 ---
$code = 'import sys; sys.path.insert(0, sys.argv[1]); import work_config' + "`n" + @'
try:
    print(work_config.vault_path())
except Exception:
    print('コネクタ経由（%s）' % work_config.vault_hint() if work_config.vault_access() == 'connector' else '未設定')
'@
$VaultText = (Invoke-Quiet { Py -I -c $code $Scripts 2>$null }) -join ''
if (-not $VaultText) { $VaultText = '不明' }

Say ''
Say '────────────────────────────────'
$Label = 'Claude Code のプラグイン'
$Open = 'Claude Code を開いて（PowerShell で claude）'
if ($Target -eq 'antigravity') { $Label = 'Antigravity のプラグイン'; $Open = 'Antigravity を開いて（アプリを開き直す）' }
if ($Target -eq 'codex') { $Label = 'Codex のプラグイン'; $Open = 'Codex を開いて（新しい会話を始める）' }
if ($Target -eq 'cursor') { $Label = 'Cursor のプラグイン'; $Open = 'Cursor を再起動して（または Developer: Reload Window を実行して、新しいチャットを始める）' }
Say "入れたもの: Personal Work Agent v$Version（$Label）"
Say "プラグインの場所: $PluginDir"
Say "記憶フォルダ: $VaultText"
Say "もう一度点検: python -X utf8 `"$(Join-Path $Scripts 'doctor.py')`" --host $Target"
Say ''
Say "次の一歩: $Open、こう話しかける。"
Say '  「設定を始める」    呼び名・口調・権限・目標などを聞いて、設定に書く'
Say '  「覚えて: 〜」      すぐ試したいとき。決まったことが記憶フォルダの decisions.md に入る'
Say '（既に開いているものは、いったん閉じて開き直すと、プラグインが読み込まれる）'
