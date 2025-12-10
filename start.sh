#!/bin/bash

# Shopify Agent - Full Stack Başlatma Script'i
echo "🚀 Shopify Agent başlatılıyor..."

# Backend'i arka planda başlat
echo "📡 Backend sunucu başlatılıyor (Port 5001)..."
python3 server.py &
BACKEND_PID=$!

# Kısa bir bekleme
sleep 2

# Frontend'i başlat
echo "🎨 Frontend başlatılıyor (Port 5173)..."
cd web-interface
npm run dev &
FRONTEND_PID=$!

echo ""
echo "✅ Sistem başlatıldı!"
echo "📡 Backend: http://localhost:5001"
echo "🎨 Frontend: http://localhost:5173"
echo ""
echo "Durdurmak için CTRL+C tuşlarına basın..."

# Ctrl+C ile her iki process'i de durdur
trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT

# Bekle
wait
