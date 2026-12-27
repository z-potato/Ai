#Requires -Version 5.1
<#
.SYNOPSIS
    在本机重建 Python 虚拟环境。虚拟环境不入 Git。

.DESCRIPTION
    本仓库只保存依赖清单（requirements*.txt / requirements.lock.txt）和这个脚本。
    venv 目录永远在本地生成，永远不推送。
    换电脑、重装系统、或出差笔记本上首次克隆后，跑一次本脚本即可恢复可运行环境。

.PARAMETER Project
    要重建的项目。all 表示全部。

.PARAMETER Python
    用来创建 venv 的解释器，默认取 PATH 中的 python。
    如需指定版本可传完整路径，例如 "C:\Python311\python.exe"。

.PARAMETER Mirror
    pip 镜像源。默认清华源；传空字符串则用官方 PyPI。

.PARAMETER Force
    已存在的 venv 先删除再重建。

.EXAMPLE
    .\setup_env.ps1

.EXAMPLE
    .\setup_env.ps1 -Project Invoice -Force

.EXAMPLE
    .\setup_env.ps1 -Project Voice -Python "C:\Python311\python.exe"
#>
[CmdletBinding()]
param(
    [ValidateSet('all', 'Invoice', 'Knowledge_Service', 'Voice')]
    [string]$Project = 'all',

    [string]$Python = 'python',

    [string]$Mirror = 'https://pypi.tuna.tsinghua.edu.cn/simple',

    [switch]$Force
)

$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot

# 需要重建环境的项目清单。
# backup\Invoice 是旧版本备份副本，不重建；如需恢复请复制出来单独处理。
$targets = @(
    @{ Name = 'Invoice';           Dir = 'Invoice' }
    @{ Name = 'Knowledge_Service'; Dir = 'Knowledge_Service' }
    @{ Name = 'Voice';             Dir = 'Voice' }
)

function Get-RequirementsFile {
    param([string]$ProjectDir)
    # 优先用精确锁文件，保证版本可复现
    $lock = Join-Path $ProjectDir 'requirements.lock.txt'
    $plain = Join-Path $ProjectDir 'requirements.txt'
    if (Test-Path -LiteralPath $lock) { return $lock }
    if (Test-Path -LiteralPath $plain) { return $plain }
    return $null
}

function Invoke-VenvBuild {
    param([string]$Name, [string]$Dir)

    $projDir = Join-Path $root $Dir
    if (-not (Test-Path -LiteralPath $projDir)) {
        Write-Warning "跳过 $Name：目录不存在 $Dir"
        return
    }

    $reqFile = Get-RequirementsFile -ProjectDir $projDir
    if (-not $reqFile) {
        Write-Warning "跳过 $Name：没有 requirements 清单"
        return
    }
    Write-Host "  依赖清单: $(Split-Path -Leaf $reqFile)" -ForegroundColor DarkGray

    $venvDir = Join-Path $projDir 'venv'

    $vpy = Join-Path $venvDir 'Scripts\python.exe'

    # 判断现有环境是否可用：存在、且有 python.exe、且能真正启动。
    # 仅有 pyvenv.cfg 不算数——基础解释器被卸载后目录还在，但解释器已失效。
    $healthy = $false
    if (Test-Path -LiteralPath $vpy) {
        & $vpy -c "import sys" 2>$null | Out-Null
        $healthy = ($LASTEXITCODE -eq 0)
    }

    if ($healthy -and -not $Force) {
        Write-Host "  环境可用，跳过（加 -Force 强制重建）" -ForegroundColor DarkGray
    }
    else {
        if (Test-Path -LiteralPath $venvDir) {
            $reason = if ($Force) { '按 -Force 重建' } else { '现有环境不可用，基础解释器缺失或路径失效' }
            Write-Host "  删除旧环境：$reason" -ForegroundColor Yellow
            Remove-Item -LiteralPath $venvDir -Recurse -Force
        }
        Write-Host "  创建环境: $venvDir"
        & $Python -m venv $venvDir
        if ($LASTEXITCODE -ne 0) { throw "创建虚拟环境失败（解释器: $Python）" }
        if (-not (Test-Path -LiteralPath $vpy)) { throw "创建后仍找不到 $vpy" }
    }

    Write-Host "  升级 pip ..."
    & $vpy -m pip install --upgrade pip --quiet --disable-pip-version-check

    Write-Host "  安装依赖 ..."
    $pipArgs = @('-m', 'pip', 'install', '-r', $reqFile, '--disable-pip-version-check')
    if ($Mirror) { $pipArgs += @('-i', $Mirror) }
    & $vpy @pipArgs
    if ($LASTEXITCODE -ne 0) { throw "依赖安装失败，检查网络或镜像源" }
}

# ---------------- 主流程 ----------------
Write-Host "仓库根目录: $root" -ForegroundColor Cyan
try {
    $pyVer = (& $Python --version 2>&1) -join ' '
    Write-Host "使用解释器: $pyVer" -ForegroundColor Cyan
}
catch {
    throw "找不到解释器 '$Python'，请先安装 Python 或用 -Python 指定完整路径"
}

$selected = if ($Project -eq 'all') { $targets } else { $targets | Where-Object { $_.Name -eq $Project } }

$ok = @()
$fail = @()

foreach ($t in $selected) {
    Write-Host "`n=== $($t.Name) ===" -ForegroundColor Green
    try {
        Invoke-VenvBuild -Name $t.Name -Dir $t.Dir
        $ok += $t.Name
        Write-Host "  完成" -ForegroundColor Green
    }
    catch {
        $fail += $t.Name
        Write-Host "  失败: $($_.Exception.Message)" -ForegroundColor Red
    }
}

Write-Host "`n---------- 汇总 ----------"
if ($ok)   { Write-Host ("成功: " + ($ok -join ', ')) -ForegroundColor Green }
if ($fail) { Write-Host ("失败: " + ($fail -join ', ')) -ForegroundColor Red; exit 1 }

Write-Host @"

提示：
  · 各项目启动方式见其目录下的 start.bat / setup.bat
  · .env 等密钥文件需自行从备份恢复，不随仓库同步
  · venv 已被 .gitignore 排除，`git status` 不应出现它们
"@ -ForegroundColor DarkGray
