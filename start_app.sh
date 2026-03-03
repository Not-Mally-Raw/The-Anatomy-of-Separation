#!/bin/bash
# NFL Route Prediction System - Startup Script

echo "🏈 Starting NFL Route Prediction System..."
echo "="*60

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if running in Docker mode
if [ "$1" = "docker" ]; then
    echo -e "${BLUE}🐳 Starting with Docker Compose...${NC}"
    docker-compose -f docker-compose.api.yml up --build
    exit 0
fi

# Check Python
if ! command -v python3 &> /dev/null; then
    echo -e "${YELLOW}⚠️  Python 3 not found. Please install Python 3.9+${NC}"
    exit 1
fi

# Check Node.js
if ! command -v node &> /dev/null; then
    echo -e "${YELLOW}⚠️  Node.js not found. Please install Node.js 18+${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Python found: $(python3 --version)${NC}"
echo -e "${GREEN}✓ Node.js found: $(node --version)${NC}"

# Install backend dependencies
echo -e "\n${BLUE}📦 Installing backend dependencies...${NC}"
cd backend
if [ ! -d "venv" ]; then
    python3 -m venv venv
fi
source venv/bin/activate
pip install -r requirements.txt --quiet
cd ..

# Install frontend dependencies
echo -e "${BLUE}📦 Installing frontend dependencies...${NC}"
cd frontend
if [ ! -d "node_modules" ]; then
    npm install --silent
fi
cd ..

echo -e "\n${GREEN}✓ Dependencies installed${NC}"

# Start backend in background
echo -e "\n${BLUE}🚀 Starting FastAPI backend on http://localhost:8000${NC}"
cd backend
source venv/bin/activate
python -m uvicorn app:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!
cd ..

# Wait for backend to start
echo -e "${YELLOW}⏳ Waiting for backend to start...${NC}"
sleep 3

# Start frontend
echo -e "${BLUE}🎨 Starting React frontend on http://localhost:3000${NC}"
cd frontend
npm run dev &
FRONTEND_PID=$!
cd ..

echo -e "\n${GREEN}="*60${NC}"
echo -e "${GREEN}✅ NFL Route Prediction System is running!${NC}"
echo -e "${GREEN}="*60${NC}"
echo -e "\n📊 Access points:"
echo -e "  Frontend:  ${BLUE}http://localhost:3000${NC}"
echo -e "  Backend:   ${BLUE}http://localhost:8000${NC}"
echo -e "  API Docs:  ${BLUE}http://localhost:8000/docs${NC}"
echo -e "  WebSocket: ${BLUE}ws://localhost:8000/ws/live${NC}"
echo -e "\n💡 Press Ctrl+C to stop all services\n"

# Cleanup function
cleanup() {
    echo -e "\n${YELLOW}🛑 Shutting down services...${NC}"
    kill $BACKEND_PID $FRONTEND_PID 2>/dev/null
    echo -e "${GREEN}✓ Services stopped${NC}"
    exit 0
}

trap cleanup INT TERM

# Wait for processes
wait