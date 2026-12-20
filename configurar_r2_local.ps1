# Guarda os dados do Cloudflare R2 no Windows e cria o remote "r2" no rclone.
# Os valores sao digitados escondidos e nao vao para nenhum arquivo do projeto.
$ErrorActionPreference = 'Stop'

# So aceita o valor com o tamanho certo; se a colagem falhar, pergunta de novo.
function Read-Segredo($texto, $tamanho) {
    while ($true) {
        # Le da area de transferencia: a janela escondida nao aceita colar em alguns PCs.
        $null = Read-Host "$texto -> copie o valor no site, volte aqui e aperte Enter (nao precisa colar)"
        $v = "$(Get-Clipboard -Raw)".Trim()
        if ($v.Length -eq $tamanho -and $v -match '^[0-9a-fA-F]+$') {
            Set-Clipboard -Value ' '
            Write-Host 'Recebido.' -ForegroundColor Green
            return $v
        }
        Write-Host "O que foi copiado tem $($v.Length) caracteres, o esperado e $tamanho. Copie de novo." -ForegroundColor Yellow
    }
}

$conta = [Environment]::GetEnvironmentVariable('R2_ACCOUNT_ID', 'User')
if (-not $conta -or $conta.Length -ne 32) { $conta = Read-Segredo 'Cole o Account ID' 32 }

$rclone = (Get-Command rclone -ErrorAction SilentlyContinue).Source
if (-not $rclone) { throw 'rclone nao encontrado. Feche esta janela, abra outra e tente de novo.' }

$valores = [ordered]@{
    R2_ACCOUNT_ID        = $conta
    R2_ACCESS_KEY_ID     = Read-Segredo 'Cole a Access Key ID' 32
    R2_SECRET_ACCESS_KEY = Read-Segredo 'Cole a Secret Access Key' 64
    R2_BUCKET            = 'rota-de-viagem-mapas'
}
foreach ($nome in $valores.Keys) {
    [Environment]::SetEnvironmentVariable($nome, $valores[$nome], 'User')
    Set-Item "Env:$nome" $valores[$nome]
}

# O rclone guarda o remote no arquivo dele, na pasta do usuario do Windows (fora do projeto).
& $rclone config create r2 s3 provider=Cloudflare `
    "access_key_id=$env:R2_ACCESS_KEY_ID" `
    "secret_access_key=$env:R2_SECRET_ACCESS_KEY" `
    "endpoint=https://$($env:R2_ACCOUNT_ID).r2.cloudflarestorage.com" `
    no_check_bucket=true | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'O rclone nao conseguiu criar o remote r2.' }

Write-Host 'Pronto: R2 configurado. Pode fechar esta janela.'
