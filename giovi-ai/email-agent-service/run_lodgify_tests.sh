#!/bin/bash
# Script per eseguire tutti i test Lodgify automaticamente

echo "🧪 Eseguendo test automatici per Lodgify..."
echo ""

# Colori per output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Test unitari
echo "📦 Test unitari LodgifyClient..."
pytest tests/unit/test_lodgify_client.py -v --tb=short
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Test LodgifyClient passati${NC}"
else
    echo -e "${RED}❌ Test LodgifyClient falliti${NC}"
fi

echo ""
echo "📦 Test unitari LodgifyIntegrationsRepository..."
pytest tests/unit/test_lodgify_integrations_repository.py -v --tb=short
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Test Repository passati${NC}"
else
    echo -e "${RED}❌ Test Repository falliti${NC}"
fi

echo ""
echo "📦 Test unitari LodgifyMapper..."
pytest tests/unit/test_lodgify_mapper.py -v --tb=short
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Test Mapper passati${NC}"
else
    echo -e "${RED}❌ Test Mapper falliti${NC}"
fi

echo ""
echo "📦 Test unitari API Routes..."
pytest tests/unit/test_lodgify_routes.py -v --tb=short
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Test Routes passati${NC}"
else
    echo -e "${RED}❌ Test Routes falliti${NC}"
fi

echo ""
echo "📦 Test integrazione: Disabilitazione Gmail..."
pytest tests/integration/test_lodgify_gmail_disabled.py -v --tb=short
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Test Disabilitazione Gmail passati${NC}"
else
    echo -e "${RED}❌ Test Disabilitazione Gmail falliti${NC}"
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo -e "${YELLOW}📊 Riepilogo:${NC}"
echo "Per vedere tutti i test insieme, esegui:"
echo "  pytest tests/unit/test_lodgify_*.py tests/integration/test_lodgify_*.py -v"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"





