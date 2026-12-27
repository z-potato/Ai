#Requires -Version 5.1
<#
.SYNOPSIS
    在新机器上一次性安装本仓库的 Git 防护规则。

.DESCRIPTION
    克隆仓库后运行一次，自动完成三件事：
      1. 把 hooks/gitignore_global 安装为全局忽略文件，并写入 core.excludesFile
      2. 启用仓库内的 hooks/pre-commit（提交拦截）
      3. 自检，确认忽略规则与拦截都真的生效

    规则内容本身存在仓库里，所以这套防护会跟着仓库走到每一台机器，
    不需要手动复制任何文件。

.EXAMPLE
    .\install_rules.ps1
#>
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot

$source = Join-Path $root 'hooks\gitignore_global'
$target = Join-Path $env:USERPROFILE '.gitignore_global'

Write-Host "仓库根目录: $root" -ForegroundColor Cyan

# ---------- 前置检查 ----------
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    throw "未找到 git，请先安装 Git for Windows"
}
if (-not (Test-Path -LiteralPath $source)) {
    throw "找不到规则模板: $source"
}
Push-Location $root
try {
    if ((git rev-parse --is-inside-work-tree 2>$null) -ne 'true') {
        throw "当前目录不是 Git 仓库: $root"
    }
}
finally { Pop-Location }

# ---------- 1. 安装全局忽略 ----------
Write-Host "`n[1/3] 安装全局忽略规则" -ForegroundColor Green
if (Test-Path -LiteralPath $target) {
    $oldHash = (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash
    $newHash = (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash
    if ($oldHash -ne $newHash) {
        $bak = "$target.bak-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
        Copy-Item -LiteralPath $target -Destination $bak -Force
        Write-Host "  原文件已备份: $bak" -ForegroundColor Yellow
    }
    else {
        Write-Host "  内容一致，无需更新" -ForegroundColor DarkGray
    }
}
Copy-Item -LiteralPath $source -Destination $target -Force
git config --global core.excludesFile $target
Write-Host "  已写入: $target" -ForegroundColor Green

# ---------- 2. 启用提交拦截 ----------
Write-Host "`n[2/3] 启用提交拦截" -ForegroundColor Green
Push-Location $root
try {
    git config core.hooksPath hooks
    Write-Host "  core.hooksPath = hooks" -ForegroundColor Green

    # 确认 hook 存在且可执行（克隆可能会丢执行位）
    $hook = Join-Path $root 'hooks\pre-commit'
    if (-not (Test-Path -LiteralPath $hook)) { throw "缺少 hooks/pre-commit" }
    git update-index --chmod=+x hooks/pre-commit 2>$null
}
finally { Pop-Location }

# ---------- 3. 自检 ----------
Write-Host "`n[3/3] 自检" -ForegroundColor Green
Push-Location $root
try {
    $probes = @(
        @{ Path = 'someproj/venv/pyvenv.cfg';        Should = $true  }
        @{ Path = 'someproj/venv/Scripts/python.exe'; Should = $true  }
        @{ Path = 'web/node_modules/pkg/index.js';    Should = $true  }
        @{ Path = 'mod/__pycache__/x.cpython.pyc';    Should = $true  }
        @{ Path = '.env';                             Should = $true  }
        @{ Path = 'src/main.py';                      Should = $false }
        @{ Path = 'README.md';                        Should = $false }
    )
    $pass = 0; $fail = 0
    foreach ($p in $probes) {
        git check-ignore --no-index -q -- $p.Path 2>$null
        $hit = ($LASTEXITCODE -eq 0)
        if ($hit -eq $p.Should) { $pass++ }
        else {
            $fail++
            Write-Host ("  异常: {0} 期望忽略={1} 实际={2}" -f $p.Path, $p.Should, $hit) -ForegroundColor Red
        }
    }
    Write-Host ("  忽略规则: {0} 项通过, {1} 项异常" -f $pass, $fail) -ForegroundColor $(if ($fail) { 'Red' } else { 'Green' })

    if (-not (Test-Path -LiteralPath (Join-Path $root 'hooks\pre-commit'))) { $fail++ }
    else { Write-Host "  提交拦截脚本: 已就位" -ForegroundColor Green }

    Write-Host "`n当前生效配置:" -ForegroundColor Cyan
    "  core.excludesFile = $(git config --global core.excludesFile)"
    "  core.hooksPath    = $(git config core.hooksPath)"

    if ($fail -gt 0) { Write-Host "`n存在异常，请检查上面的输出" -ForegroundColor Red; exit 1 }
}
finally { Pop-Location }

Write-Host "`n完成。下一步: .\setup_env.ps1 重建虚拟环境" -ForegroundColor Cyan
