
$ErrorActionPreference = "Stop"

$Server = "C:\Users\Admin\Documents\smth\llama\llama-server.exe"
$Model = "C:\Users\Admin\Documents\smth\models\Qwen3.5-9B-Q4_K_M.gguf"
$Port = 8080

$Prompt = "Giai thich nguyen ly hoat dong cua transistor MOSFET."

foreach ($Mode in @("off", "on")) {
    Write-Host "`n========== $Mode ==========" -ForegroundColor Cyan

    $Args = @(
        "-m", $Model,
        "-dev", "CUDA0",
        "-c", "12288",
        "-ngl", "99",
        "--reasoning", $Mode,
        "--host", "127.0.0.1",
        "--port", "$Port"
    )

    $Process = Start-Process `
        -FilePath $Server `
        -ArgumentList $Args `
        -PassThru `
        -WindowStyle Hidden

    try {
        $Ready = $false

        for ($i = 0; $i -lt 120; $i++) {
            Start-Sleep -Seconds 1
            try {
                Invoke-RestMethod "http://127.0.0.1:$Port/health" |
                    Out-Null
                $Ready = $true
                break
            } catch {}
        }

        if (-not $Ready) {
            throw "Server did not become ready."
        }

        $Body = @{
            model = "local"
            messages = @(
                @{ role = "user"; content = $Prompt }
            )
            temperature = 0.6
            max_tokens = 4096
            stream = $false
        } | ConvertTo-Json -Depth 5

        $Bytes = [System.Text.Encoding]::UTF8.GetBytes($Body)

        $Result = Invoke-RestMethod `
            -Uri "http://127.0.0.1:$Port/v1/chat/completions" `
            -Method Post `
            -ContentType "application/json; charset=utf-8" `
            -Body $Bytes

        Write-Host "`nFinish reason: $($Result.choices[0].finish_reason)"
        Write-Host "`nResponse:"
        Write-Host $Result.choices[0].message.content

        Write-Host "`nUsage:"
        $Result.usage | Format-List

    }
    finally {
        Stop-Process -Id $Process.Id -Force -ErrorAction SilentlyContinue
        Start-Sleep -Seconds 2
    }
}
