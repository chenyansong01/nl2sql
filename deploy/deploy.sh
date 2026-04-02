#!/bin/bash
# =============================================================================
# M13: NL2SQL One-Click Deployment Script
# Usage: ./deploy/deploy.sh [dev|prod|init|stop|status|logs]
# =============================================================================

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
DOCKER_DIR="$PROJECT_ROOT/docker"
COMPOSE_DEV="$DOCKER_DIR/docker-compose.dev.yaml"
COMPOSE_PROD="$DOCKER_DIR/docker-compose.prod.yaml"
COMPOSE_INIT="$DOCKER_DIR/docker-compose.init.yaml"

# Print banner
print_banner() {
    echo -e "${BLUE}"
    echo "=================================================="
    echo "  NL2SQL Deployment Script (M13)"
    echo "  One-Click Docker Compose Deployment"
    echo "=================================================="
    echo -e "${NC}"
}

# Print usage
print_usage() {
    echo "Usage: $0 [command]"
    echo ""
    echo "Commands:"
    echo "  dev       Start development environment (default)"
    echo "  prod      Start production environment"
    echo "  init      Initialize data only"
    echo "  stop      Stop all services"
    echo "  status    Show service status"
    echo "  logs      Show service logs"
    echo "  build     Build Docker images"
    echo "  clean     Clean up Docker resources"
    echo "  help      Show this help message"
}

# Check prerequisites
check_prerequisites() {
    echo -e "${YELLOW}Checking prerequisites...${NC}"
    
    # Check Docker
    if ! command -v docker &> /dev/null; then
        echo -e "${RED}Error: Docker is not installed.${NC}"
        echo "Please install Docker: https://docs.docker.com/get-docker/"
        exit 1
    fi
    
    # Check Docker Compose
    if ! command -v docker-compose &> /dev/null; then
        echo -e "${RED}Error: Docker Compose is not installed.${NC}"
        echo "Please install Docker Compose: https://docs.docker.com/compose/install/"
        exit 1
    fi
    
    # Check .env file
    if [ ! -f "$PROJECT_ROOT/.env" ]; then
        echo -e "${YELLOW}Warning: .env file not found. Creating from template...${NC}"
        if [ -f "$PROJECT_ROOT/.env.example" ]; then
            cp "$PROJECT_ROOT/.env.example" "$PROJECT_ROOT/.env"
            echo -e "${GREEN}Created .env file. Please edit it with your API keys.${NC}"
        else
            echo -e "${RED}Error: .env.example not found.${NC}"
            exit 1
        fi
    fi
    
    echo -e "${GREEN}✓ Prerequisites check passed${NC}"
}

# Initialize data
init_data() {
    echo -e "${BLUE}=== Initializing Data ===${NC}"
    
    cd "$PROJECT_ROOT"
    
    # Create necessary directories
    mkdir -p data logs logs/observability
    
    # Check if database exists
    if [ ! -f "data/chinook.db" ]; then
        echo -e "${YELLOW}Database not found. Creating...${NC}"
        python scripts/init_db.py
    else
        echo -e "${GREEN}✓ Database exists${NC}"
    fi
    
    # Check if RAG indexes exist
    if [ ! -f "data/jargon_vectors_terms.index" ]; then
        echo -e "${YELLOW}RAG indexes not found. Creating...${NC}"
        python tools/init_vector_store.py
    else
        echo -e "${GREEN}✓ RAG indexes exist${NC}"
    fi
    
    echo -e "${GREEN}✓ Data initialization complete${NC}"
}

# Start development environment
start_dev() {
    echo -e "${BLUE}=== Starting Development Environment ===${NC}"
    
    check_prerequisites
    init_data
    
    echo -e "${YELLOW}Building Docker images...${NC}"
    docker-compose -f "$COMPOSE_DEV" build
    
    echo -e "${YELLOW}Starting services...${NC}"
    docker-compose -f "$COMPOSE_DEV" up -d
    
    echo -e "${GREEN}✓ Development environment started${NC}"
    show_urls
}

# Start production environment
start_prod() {
    echo -e "${BLUE}=== Starting Production Environment ===${NC}"
    
    check_prerequisites
    
    echo -e "${YELLOW}Building Docker images...${NC}"
    docker-compose -f "$COMPOSE_PROD" build
    
    echo -e "${YELLOW}Starting services...${NC}"
    docker-compose -f "$COMPOSE_PROD" up -d
    
    echo -e "${GREEN}✓ Production environment started${NC}"
    show_urls
}

# Run initialization only
run_init() {
    echo -e "${BLUE}=== Running Initialization ===${NC}"
    
    check_prerequisites
    
    echo -e "${YELLOW}Running initialization containers...${NC}"
    docker-compose -f "$COMPOSE_INIT" up --build
    
    echo -e "${GREEN}✓ Initialization complete${NC}"
}

# Stop all services
stop_services() {
    echo -e "${BLUE}=== Stopping Services ===${NC}"
    
    docker-compose -f "$COMPOSE_DEV" down 2>/dev/null || true
    docker-compose -f "$COMPOSE_PROD" down 2>/dev/null || true
    docker-compose -f "$COMPOSE_INIT" down 2>/dev/null || true
    
    echo -e "${GREEN}✓ All services stopped${NC}"
}

# Show service status
show_status() {
    echo -e "${BLUE}=== Service Status ===${NC}"
    
    echo -e "${YELLOW}Development Environment:${NC}"
    docker-compose -f "$COMPOSE_DEV" ps 2>/dev/null || echo "Not running"
    
    echo ""
    echo -e "${YELLOW}Production Environment:${NC}"
    docker-compose -f "$COMPOSE_PROD" ps 2>/dev/null || echo "Not running"
}

# Show logs
show_logs() {
    local env=${1:-dev}
    local compose_file
    
    if [ "$env" = "prod" ]; then
        compose_file="$COMPOSE_PROD"
    else
        compose_file="$COMPOSE_DEV"
    fi
    
    docker-compose -f "$compose_file" logs -f
}

# Build images
build_images() {
    echo -e "${BLUE}=== Building Docker Images ===${NC}"
    
    docker-compose -f "$COMPOSE_DEV" build --no-cache
    docker-compose -f "$COMPOSE_PROD" build --no-cache
    
    echo -e "${GREEN}✓ Images built${NC}"
}

# Clean up
clean_up() {
    echo -e "${BLUE}=== Cleaning Up ===${NC}"
    
    stop_services
    
    echo -e "${YELLOW}Removing volumes...${NC}"
    docker volume prune -f
    
    echo -e "${YELLOW}Removing unused images...${NC}"
    docker image prune -f
    
    echo -e "${GREEN}✓ Cleanup complete${NC}"
}

# Show URLs
show_urls() {
    echo ""
    echo -e "${GREEN}=== Access URLs ===${NC}"
    echo -e "  API:           ${BLUE}http://localhost:8000${NC}"
    echo -e "  API Docs:      ${BLUE}http://localhost:8000/docs${NC}"
    echo -e "  Frontend:      ${BLUE}http://localhost:8501${NC}"
    echo -e "  Redis:         ${BLUE}localhost:6379${NC}"
    echo -e "  Adminer:       ${BLUE}http://localhost:8080${NC}"
    echo -e "  MinIO:         ${BLUE}http://localhost:9001${NC}"
    echo -e "  Prometheus:    ${BLUE}http://localhost:9090${NC}"
    echo -e "  Grafana:       ${BLUE}http://localhost:3000${NC}"
    echo ""
    echo -e "${YELLOW}Note: Make sure to set your API keys in .env file${NC}"
}

# Main function
main() {
    print_banner
    
    local command=${1:-dev}
    
    case $command in
        dev)
            start_dev
            ;;
        prod)
            start_prod
            ;;
        init)
            run_init
            ;;
        stop)
            stop_services
            ;;
        status)
            show_status
            ;;
        logs)
            show_logs ${2:-dev}
            ;;
        build)
            build_images
            ;;
        clean)
            clean_up
            ;;
        help|--help|-h)
            print_usage
            ;;
        *)
            echo -e "${RED}Unknown command: $command${NC}"
            print_usage
            exit 1
            ;;
    esac
}

# Run main function
main "$@"
