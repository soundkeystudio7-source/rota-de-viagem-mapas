# Guarda os dados do Cloudflare R2 no Windows e cria o remote "r2" no rclone.
# Os valores sao digitados escondidos e nao vao para nenhum arquivo do projeto.
$ErrorActionPreference = 'Stop'

function Read-Segredo($texto) {
    $s = Read-Host $texto -AsSecureString
    $v = ([System.Net.NetworkCredential]::new('', $s).Password).Trim()
    if (-not $v) { throw "Nada foi digitado em '$texto'. Rode o script de novo." }
    return $v
}

$rclone = (Get-Command rclone -ErrorAction SilentlyContinue).Source
if (-not $rclone) { throw 'rclone nao encontrado. Feche esta janela, abra outra e tente de novo.' }

$valores = [ordered]@{
    R2_ACCOUNT_ID        = Read-Segredo 'Cole o Account ID'
    R2_ACCESS_KEY_ID     = Read-Segredo 'Cole a Access Key ID'
    R2_SECRET_ACCESS_KEY = Read-Segredo 'Cole a Secret Access Key'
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
