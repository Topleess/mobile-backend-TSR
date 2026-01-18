# PowerShell скрипт для тестирования Backend-TSR API

$BASE_URL = "http://localhost:8000/api/v1"
$TEST_EMAIL = "test@tsr.com"
$TEST_PASSWORD = "test123"

# Цвета для вывода
function Write-Success { param($msg) Write-Host "✓ $msg" -ForegroundColor Green }
function Write-Error { param($msg) Write-Host "✗ $msg" -ForegroundColor Red }
function Write-Info { param($msg) Write-Host "ℹ $msg" -ForegroundColor Cyan }
function Write-Warning { param($msg) Write-Host "⚠ $msg" -ForegroundColor Yellow }

Write-Host ""
Write-Host "==========================================================" -ForegroundColor Blue
Write-Host "🧪 Backend-TSR API Testing" -ForegroundColor Blue
Write-Host "==========================================================" -ForegroundColor Blue
Write-Host ""

# Тест 1: Health Check
Write-Info "Тест 1: Health Check"
try {
    $response = Invoke-RestMethod -Uri "$($BASE_URL.Replace('/api/v1', ''))/health" -Method Get
    Write-Success "Health check OK: $($response | ConvertTo-Json -Compress)"
} catch {
    Write-Error "Backend не доступен! Запустите: docker-compose up -d"
    Write-Host ""
    exit 1
}

Write-Host ""

# Тест 2: Регистрация
Write-Info "Тест 2: Регистрация пользователя"
$token = $null
try {
    $body = @{
        email = $TEST_EMAIL
        password = $TEST_PASSWORD
    } | ConvertTo-Json

    $response = Invoke-RestMethod -Uri "$BASE_URL/auth/register" -Method Post -Body $body -ContentType "application/json"
    $token = $response.access_token
    Write-Success "Регистрация успешна!"
    Write-Info "  User ID: $($response.user_id)"
    Write-Info "  Family ID: $($response.family_id)"
    Write-Info "  Invite Code: $($response.invite_code)"
} catch {
    if ($_.Exception.Response.StatusCode -eq 400) {
        Write-Warning "Пользователь уже зарегистрирован, пробуем войти..."
        
        # Тест 3: Вход
        Write-Info "Тест 3: Вход в систему"
        try {
            $body = @{
                email = $TEST_EMAIL
                password = $TEST_PASSWORD
            } | ConvertTo-Json

            $response = Invoke-RestMethod -Uri "$BASE_URL/auth/login" -Method Post -Body $body -ContentType "application/json"
            $token = $response.access_token
            Write-Success "Вход успешен!"
        } catch {
            Write-Error "Вход failed: $_"
            exit 1
        }
    } else {
        Write-Error "Регистрация failed: $_"
        exit 1
    }
}

if (-not $token) {
    Write-Error "Не удалось получить токен!"
    exit 1
}

Write-Host ""

# Тест 4: GET /auth/me
Write-Info "Тест 4: GET /auth/me"
try {
    $headers = @{
        Authorization = "Bearer $token"
    }
    $response = Invoke-RestMethod -Uri "$BASE_URL/auth/me" -Method Get -Headers $headers
    Write-Success "Пользователь получен: $($response.email)"
} catch {
    Write-Error "GET /me failed: $_"
}

Write-Host ""

# Тест 5: Sync Pull
Write-Info "Тест 5: GET /sync (Pull)"
try {
    $headers = @{
        Authorization = "Bearer $token"
    }
    $response = Invoke-RestMethod -Uri "$BASE_URL/sync?last_pulled_at=0" -Method Get -Headers $headers
    Write-Success "Sync Pull успешен!"
    Write-Info "  Timestamp: $($response.timestamp)"
    
    foreach ($table in $response.changes.PSObject.Properties) {
        $tableName = $table.Name
        $records = $table.Value
        $createdCount = @($records.created).Count
        $updatedCount = @($records.updated).Count
        $deletedCount = @($records.deleted).Count
        Write-Info "  ${tableName}: $createdCount created, $updatedCount updated, $deletedCount deleted"
    }
} catch {
    Write-Error "Sync Pull failed: $_"
}

Write-Host ""

# Тест 6: Sync Push - создание TSR Item
Write-Info "Тест 6: POST /sync (Push TSR Item)"
try {
    $now = [int][double]::Parse((Get-Date -UFormat %s)) * 1000
    $testItem = @{
        id = "550e8400-e29b-41d4-a716-446655440000"
        name = "Кресло-коляска Otto Bock"
        quantity = 1
        issued_date = $now
        next_replacement_date = $now + (365 * 3 * 24 * 60 * 60 * 1000)
        notes = "Тестовый ТСР, модель Avantgarde"
        created_at = $now
        updated_at = $now
    }

    $body = @{
        changes = @{
            tsr_items = @{
                created = @($testItem)
                updated = @()
                deleted = @()
            }
        }
    } | ConvertTo-Json -Depth 10

    $headers = @{
        Authorization = "Bearer $token"
    }
    
    $response = Invoke-RestMethod -Uri "$BASE_URL/sync" -Method Post -Headers $headers -Body $body -ContentType "application/json"
    Write-Success "Sync Push успешен! TSR Item создан"
} catch {
    Write-Error "Sync Push failed: $_"
}

Write-Host ""

# Тест 7: Sync Pull после Push
Write-Info "Тест 7: GET /sync после Push (проверка)"
try {
    $headers = @{
        Authorization = "Bearer $token"
    }
    $response = Invoke-RestMethod -Uri "$BASE_URL/sync?last_pulled_at=0" -Method Get -Headers $headers
    
    $tsrItems = $response.changes.tsr_items
    $createdCount = @($tsrItems.created).Count
    
    if ($createdCount -gt 0) {
        Write-Success "TSR Item найден! Всего: $createdCount"
        Write-Info "  Первый item: $($tsrItems.created[0].name)"
    } else {
        Write-Warning "TSR Items пока нет"
    }
} catch {
    Write-Error "Sync Pull failed: $_"
}

Write-Host ""
Write-Host "==========================================================" -ForegroundColor Blue
Write-Host "✅ Тестирование завершено!" -ForegroundColor Green
Write-Host ""
Write-Info "Ваш access token (сохраните для тестов):"
Write-Host "  $($token.Substring(0, [Math]::Min(50, $token.Length)))..." -ForegroundColor Yellow
Write-Host ""
Write-Info "Swagger UI: http://localhost:8000/docs"
Write-Host "==========================================================" -ForegroundColor Blue
Write-Host ""
