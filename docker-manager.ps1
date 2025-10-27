# Docker Helper Script for PowerShell

param(
    [Parameter(Position=0)]
    [ValidateSet('build', 'up', 'down', 'logs', 'restart', 'status', 'clean')]
    [string]$Command = 'up'
)

Write-Host "=== Log Copilot Docker Manager ===" -ForegroundColor Cyan

switch ($Command) {
    'build' {
        Write-Host "Building Docker images..." -ForegroundColor Green
        docker-compose build
    }
    'up' {
        Write-Host "Starting services..." -ForegroundColor Green
        docker-compose up -d
        Write-Host "`nServices started!" -ForegroundColor Green
        Write-Host "Frontend: http://localhost:8501" -ForegroundColor Cyan
        Write-Host "Backend: http://localhost:8000" -ForegroundColor Cyan
        Write-Host "Grafana: http://localhost:3000 (admin/admin)" -ForegroundColor Cyan
        Write-Host "Prometheus: http://localhost:9090" -ForegroundColor Cyan
    }
    'down' {
        Write-Host "Stopping services..." -ForegroundColor Yellow
        docker-compose down
    }
    'logs' {
        Write-Host "Showing logs (Ctrl+C to exit)..." -ForegroundColor Cyan
        docker-compose logs -f
    }
    'restart' {
        Write-Host "Restarting services..." -ForegroundColor Yellow
        docker-compose restart
    }
    'status' {
        Write-Host "Service status:" -ForegroundColor Cyan
        docker-compose ps
    }
    'clean' {
        Write-Host "Cleaning up (removing containers, volumes, and images)..." -ForegroundColor Red
        $confirm = Read-Host "Are you sure? This will remove all data (y/n)"
        if ($confirm -eq 'y') {
            docker-compose down -v --rmi all
            Write-Host "Cleanup complete!" -ForegroundColor Green
        }
    }
}
