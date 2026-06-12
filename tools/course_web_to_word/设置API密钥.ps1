# PowerShell脚本 - 快速设置OpenAI API密钥

Write-Host ""
Write-Host "================================" -ForegroundColor Cyan
Write-Host "OpenAI API 密钥设置工具" -ForegroundColor Cyan
Write-Host "================================" -ForegroundColor Cyan
Write-Host ""

# 检查管理员权限（用于永久设置）
$isAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)

Write-Host "请选择设置方式："
Write-Host "[1] 临时设置 - 仅在本次PowerShell会话有效"
Write-Host "[2] 永久设置 - 所有应用和会话都能读取 (需要管理员权限)"
Write-Host "[3] 只查看密钥"
Write-Host "[4] 取消"
Write-Host ""
$choice = Read-Host "请输入选择 [1-4]"

switch ($choice) {
    "1" {
        # 临时设置
        Write-Host ""
        $apiKey = Read-Host "请输入你的OpenAI API密钥 (sk-)"
        
        if ([string]::IsNullOrWhiteSpace($apiKey)) {
            Write-Host "✗ 密钥不能为空" -ForegroundColor Red
            exit 1
        }
        
        $env:OPENAI_API_KEY = $apiKey
        Write-Host "✓ 密钥已设置到当前会话" -ForegroundColor Green
        Write-Host ""
        Write-Host "验证: $($env:OPENAI_API_KEY.Substring(0, 8))...****"
        Write-Host ""
        Write-Host "该设置仅对本次PowerShell有效，重启后失效"
        Write-Host ""
        Write-Host "现在可以运行:"
        Write-Host "  python webpage_to_word.py" -ForegroundColor Yellow
    }
    
    "2" {
        # 永久设置
        if (-not $isAdmin) {
            Write-Host "✗ 需要管理员权限来永久设置环境变量" -ForegroundColor Red
            Write-Host ""
            Write-Host "请以管理员身份重新运行此脚本："
            Write-Host "  右键 PowerShell → 选择'以管理员身份运行'" -ForegroundColor Yellow
            exit 1
        }
        
        Write-Host ""
        $apiKey = Read-Host "请输入你的OpenAI API密钥 (sk-)"
        
        if ([string]::IsNullOrWhiteSpace($apiKey)) {
            Write-Host "✗ 密钥不能为空" -ForegroundColor Red
            exit 1
        }
        
        # 设置用户级环境变量
        [System.Environment]::SetEnvironmentVariable("OPENAI_API_KEY", $apiKey, "User")
        
        Write-Host "✓ 密钥已永久设置到用户环境变量" -ForegroundColor Green
        Write-Host ""
        Write-Host "验证: $($apiKey.Substring(0, 8))...****"
        Write-Host ""
        Write-Host "该设置对所有应用有效，需要重启IDE/PowerShell来加载"
        Write-Host ""
        Write-Host "下次可以直接运行:"
        Write-Host "  python webpage_to_word.py" -ForegroundColor Yellow
    }
    
    "3" {
        # 查看密钥
        Write-Host ""
        if ([string]::IsNullOrWhiteSpace($env:OPENAI_API_KEY)) {
            Write-Host "✗ 未检测到API密钥" -ForegroundColor Red
            Write-Host ""
            Write-Host "请先设置密钥，选项 [1] 或 [2]" -ForegroundColor Yellow
        } else {
            Write-Host "✓ 检测到API密钥:" -ForegroundColor Green
            $key = $env:OPENAI_API_KEY
            Write-Host "  $($key.Substring(0, 8))...****" -ForegroundColor Cyan
            Write-Host ""
            Write-Host "来源: 环境变量 OPENAI_API_KEY"
            Write-Host "状态: ✓ 可用" -ForegroundColor Green
        }
        Write-Host ""
    }
    
    "4" {
        Write-Host "已取消" -ForegroundColor Yellow
        exit 0
    }
    
    default {
        Write-Host "✗ 无效选择" -ForegroundColor Red
        exit 1
    }
}

Write-Host ""
Write-Host "按任意键继续..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
