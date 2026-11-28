# Personal Work Agent のインストーラ（Windows PowerShell）。
#
#   irm https://raw.githubusercontent.com/sho5168/personal-work-agent/main/install.ps1 | iex
#   .\install.ps1 [-Local] [-Vault PATH] [-Connector 説明] [-HostName claude-code] [-Yes] [-OverwriteConfig] [-NoDoctor]
#
# 引数を付けて GitHub から直接実行するとき:
#   & ([scriptblock]::Create((irm https://raw.githubusercontent.com/sho5168/personal-work-agent/main/install.ps1))) -Vault "$HOME\Documents\PersonalAgent" -Yes
#
# やること: Claude Code にプラグインを入れる（入っていれば更新）→ 初回設定（scripts/setup.py）→ 点検（scripts/doctor.py）。
# 管理者権限は使わない。記憶フォルダ（記憶のフォルダ）の場所は利用者が決める。
param(
    [switch]$Local,
    [string]$Vault = '',
    [string]$Connector = '',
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

# --- 前提の確認 ---
if (-not (Get-Command claude -ErrorAction SilentlyContinue)) {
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
    & $candidate[0] @extra -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' 2>$null
    if ($LASTEXITCODE -eq 0) { $PyCommand = $candidate[0]; $PyPrefix = $extra; break }
}
if (-not $PyCommand) { Die 'Python 3.9 以上が見つからない。https://www.python.org/downloads/ から入れる（「Add python.exe to PATH」にチェック）' }
function Py { & $PyCommand @PyPrefix -X utf8 @args }

$HaveTarget = ($Vault -ne '') -or ($Connector -ne '')
if ([Console]::IsInputRedirected -and -not $Yes -and -not $HaveTarget) {
    Die '端末が無いので質問できない。-Yes（おすすめの場所を使う）か -Vault PATH を付けて、もう一度実行する'
}

# --- プラグインを入れる ---
$Source = $Repo
if ($Local) {
    if (-not $PSScriptRoot) { Die '-Local は、クローンした install.ps1 を直接実行したときだけ使える' }
    $Source = $PSScriptRoot
    if (-not (Test-Path (Join-Path $Source '.claude-plugin/marketplace.json'))) { Die "プラグインの定義が見つからない: $Source" }
}

Say "▶ マーケットプレイスを追加する（$Source）"
& claude plugin marketplace add $Source
if ($LASTEXITCODE -ne 0) {
    Say '  追加できなかったので、既にある定義を更新する'
    & claude plugin marketplace update $Plugin
    if ($LASTEXITCODE -ne 0) { Die 'マーケットプレイスを追加も更新もできない。GitHub への接続（非公開の間は、このリポジトリを読める GitHub アカウント）を確かめる' }
} else {
    & claude plugin marketplace update $Plugin *> $null
}

# 入っているかは claude plugin list --json で確かめる
function Get-Installed {
    try {
        $text = (& claude plugin list --json 2>$null) -join "`n"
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
if (-not (Test-Path (Join-Path $PluginDir 'scripts/setup.py'))) {
    # 記録の場所に無いときは、既定の置き場所から最新を探す
    $configDir = $env:CLAUDE_CONFIG_DIR
    if (-not $configDir) { $configDir = Join-Path $HOME '.claude' }
    $found = Get-ChildItem -Directory (Join-Path $configDir "plugins/cache/$Plugin/$Plugin") -ErrorAction SilentlyContinue | Sort-Object Name | Select-Object -Last 1
    if ($found) { $PluginDir = $found.FullName }
}
if (-not (Test-Path (Join-Path $PluginDir 'scripts/setup.py'))) { Die '入れたプラグインの場所が見つからない（scripts/setup.py）' }
$Scripts = Join-Path $PluginDir 'scripts'

# --- 初回設定 ---
Say '▶ 初回設定（記憶フォルダの場所を決める）'
$SetupArgs = @()
if ($Vault -ne '') { $SetupArgs += @('--vault', $Vault) }
if ($Connector -ne '') { $SetupArgs += @('--connector', $Connector) }
if ($HostName -ne '') { $SetupArgs += @('--host', $HostName) }
if ($Yes) { $SetupArgs += '--yes' }
if ($OverwriteConfig) { $SetupArgs += '--overwrite-config' }
Py (Join-Path $Scripts 'setup.py') @SetupArgs
if ($LASTEXITCODE -ne 0) { Die "初回設定が終わらなかった。もう一度: python -X utf8 `"$(Join-Path $Scripts 'setup.py')`"" }

# --- 点検 ---
if (-not $NoDoctor) {
    Say ''
    Say '▶ 点検（doctor）'
    $doctor = Join-Path $Scripts 'doctor.py'
    if (-not (Test-Path $doctor)) {
        Say "  （入っているプラグインの版に doctor が無い。claude plugin update $PluginId のあと、再実行する）"
    } else {
        Py $doctor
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
$VaultText = (Py -c $code $Scripts 2>$null) -join ''
if (-not $VaultText) { $VaultText = '不明' }

Say ''
Say '────────────────────────────────'
Say "入れたもの: Personal Work Agent v$Version（Claude Code のプラグイン）"
Say "プラグインの場所: $PluginDir"
Say "記憶フォルダ（記憶のフォルダ）: $VaultText"
Say "もう一度点検: python -X utf8 `"$(Join-Path $Scripts 'doctor.py')`""
Say ''
Say '次の一歩: Claude Code を開いて（PowerShell で claude）、こう話しかける。'
Say '  「初期設定をして」  呼び名・口調・権限・目標などを聞いて、設定に書く'
Say '  「覚えて: 〜」      すぐ試したいとき。決まったことが記憶フォルダの decisions.md に入る'
Say '（既に開いている Claude Code は、いったん閉じて開き直すと、プラグインが読み込まれる）'
