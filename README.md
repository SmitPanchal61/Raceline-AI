# 🏎️ RaceLine AI - Formula 1 Analytics Platform

A comprehensive Formula 1 analytics platform that combines real-time race data, AI-powered insights, and Retrieval-Augmented Generation (RAG) for intelligent F1 queries. Built with FastAPI, React, PostgreSQL, and local LLM integration via Ollama.

## 🌟 What Makes This Project Special

**RaceLine AI** stands out as a complete F1 analytics solution that goes beyond simple data display:

- **Real-Time Data Integration**: Automatically syncs official F1 race data using the FastF1 library, ensuring you always have the latest results, standings, and race information
- **AI-Powered Insights**: Leverages local LLM (Llama 3.2) for natural language queries about F1 history, drivers, and races
- **RAG-Enhanced Intelligence**: Uses Retrieval-Augmented Generation to provide accurate, context-aware answers grounded in actual race data
- **Beautiful Visualizations**: Interactive charts and tables powered by Recharts for driver performance, championship standings, and race results
- **Self-Hosted & Private**: All AI processing happens locally via Ollama - no data leaves your machine
- **Production-Ready Architecture**: Dockerized microservices with PostgreSQL, proper error handling, and scalable design

## ✨ Features

### 📊 Data Management
- **Automatic Season Sync**: Sync complete F1 seasons (2018-present) with a single command
- **Comprehensive Race Data**: Tracks drivers, teams, races, results, positions, points, and fastest laps
- **Championship Standings**: Real-time driver and constructor championship calculations
- **Historical Data**: Access to years of F1 history with full race results

### 🤖 AI Capabilities
- **Natural Language Queries**: Ask questions about F1 in plain English
- **RAG-Powered Answers**: Get accurate responses backed by actual race data
- **Context-Aware Responses**: AI understands F1 terminology, driver names, and race contexts
- **Source Attribution**: See which races and drivers inform each answer

### 📈 Analytics & Visualization
- **Driver Performance Charts**: Visualize points progression, wins, and standings over time
- **Race Results Tables**: Sortable, filterable tables with pagination
- **Championship Standings**: Live leaderboards for drivers and constructors
- **Fastest Lap Tracking**: Identify drivers who set fastest laps in each race

### 🎨 Modern UI
- **Responsive Design**: Works seamlessly on desktop and mobile
- **Real-Time Updates**: Hot-reload development with Vite
- **Intuitive Navigation**: Easy-to-use interface for exploring F1 data
- **Performance Optimized**: Fast queries and efficient data loading

## 🛠️ Tech Stack

### Backend
- **FastAPI**: Modern, fast Python web framework
- **PostgreSQL**: Robust relational database for race data
- **FastF1**: Official F1 timing data integration
- **LangChain**: AI orchestration and RAG implementation
- **ChromaDB**: Vector database for semantic search
- **Ollama**: Local LLM inference (Llama 3.2 + Nomic Embeddings)

### Frontend
- **React 18**: Modern UI framework
- **Vite**: Lightning-fast build tool and dev server
- **Recharts**: Beautiful, responsive charts
- **CSS3**: Custom styling with modern design patterns

### Infrastructure
- **Docker & Docker Compose**: Containerized deployment
- **PostgreSQL 16**: Production-grade database
- **Python 3.11**: Latest Python features

## 📋 Prerequisites

Before you begin, ensure you have the following installed:

1. **Docker Desktop** (or Docker Engine + Docker Compose)
   - Download from [docker.com](https://www.docker.com/products/docker-desktop)
   - Verify: `docker --version` and `docker compose version`

2. **Ollama** (for AI features)
   - Download from [ollama.ai](https://ollama.ai)
   - Verify: `ollama --version`

3. **Git** (for cloning the repository)
   - Verify: `git --version`

## 🚀 Quick Start Guide

### Step 1: Clone the Repository

```bash
git clone <your-repo-url>
cd raceline-ai
```

### Step 2: Set Up Ollama (Required for AI Features)

Start the Ollama service and download the required models:

```bash
# Start Ollama daemon (keep this running)
ollama serve

# In a new terminal, pull the required models
ollama pull llama3.2          # Main LLM for chat
ollama pull nomic-embed-text  # Embeddings model for RAG
```

**Note**: The first model download (~2GB) may take several minutes depending on your internet connection.

### Step 3: Start the Application

Build and start all services using Docker Compose:

```bash
docker compose up -d --build
```

This will:
- Build the API and web containers
- Start PostgreSQL database
- Initialize the database schema
- Start the FastAPI backend on port 8000
- Start the React frontend on port 5173

Wait for all containers to be healthy (usually 10-30 seconds).

### Step 4: Sync F1 Data

Populate the database with F1 race data:

```bash
# Sync a specific season (e.g., 2024)
docker exec raceline_api python sync_season.py 2024

# Or sync multiple seasons
docker exec raceline_api python sync_season.py 2023
docker exec raceline_api python sync_season.py 2022
```

**Note**: The first sync may take 5-10 minutes as it downloads race data from FastF1's cache. Subsequent syncs are much faster.

### Step 5: Build RAG Embeddings (Optional but Recommended)

To enable AI-powered queries with RAG, build the vector store:

```bash
docker exec raceline_api python build_embeddings.py
```

This process:
- Fetches all race data from the database
- Creates semantic embeddings using Nomic Embed
- Stores them in ChromaDB for fast retrieval
- Takes 2-5 minutes depending on data volume

### Step 6: Access the Application

Open your browser and navigate to:

- **Frontend**: http://localhost:5173
- **API Docs**: http://localhost:8000/docs (Swagger UI)
- **Health Check**: http://localhost:8000/healthz

## 📖 Usage Guide

### Web Interface

1. **View Drivers**: Browse all F1 drivers in the database
2. **View Teams**: See all constructor teams
3. **View Races**: Explore race calendar and results
4. **View Standings**: Check driver and constructor championship standings
5. **View Results**: Filter and search race results
6. **AI Chat**: Ask questions about F1 (requires Ollama)
7. **RAG Query**: Get AI answers backed by race data (requires embeddings)

### API Endpoints

#### Data Endpoints
- `GET /drivers` - List all drivers
- `GET /teams` - List all teams
- `GET /races?season=2024` - List races for a season
- `GET /results?page=1&limit=10` - Paginated race results
- `GET /standings/drivers?season=2024` - Driver championship standings
- `GET /standings/constructors?season=2024` - Constructor standings

#### AI Endpoints
- `GET /ai/ask?query=who%20won%20the%202024%20championship` - General AI chat
- `GET /rag/ask?query=explain%20the%20spanish%20gp%20results` - RAG-powered query

#### Admin Endpoints
- `POST /admin/sync-season/{season}` - Sync season data via API
- `POST /admin/reindex` - Rebuild embeddings (run build_embeddings.py instead)

### Command Line Tools

#### Sync Season Data
```bash
docker exec raceline_api python sync_season.py 2024
```

#### Build Embeddings
```bash
docker exec raceline_api python build_embeddings.py
```

#### Access Database
```bash
docker exec -it raceline_db psql -U raceline_user -d raceline_db
```

## 🔧 Configuration

### Environment Variables

The application uses environment variables configured in `docker-compose.yml`:

**API Container:**
- `DB_HOST=db` - Database hostname
- `DB_PORT=5432` - Database port
- `DB_USER=raceline_user` - Database username
- `DB_PASSWORD=raceline_pass` - Database password
- `DB_NAME=raceline_db` - Database name
- `OLLAMA_BASE_URL=http://host.docker.internal:11434` - Ollama service URL
- `CHROMA_PERSIST_DIR=/app/vectordb` - Vector store directory

**Web Container:**
- `VITE_API_BASE=http://localhost:8000` - API base URL

### Customization

To change database credentials or ports, edit `docker-compose.yml` and rebuild:

```bash
docker compose down
docker compose up -d --build
```

## 🐛 Troubleshooting

### Containers Won't Start

```bash
# Check container status
docker ps -a

# View logs
docker compose logs api
docker compose logs db
docker compose logs web

# Restart services
docker compose restart
```

### Database Connection Issues

```bash
# Verify database is healthy
docker exec raceline_db pg_isready -U raceline_user

# Check database logs
docker compose logs db
```

### Ollama Connection Errors

1. **Verify Ollama is running:**
   ```bash
   ollama ps
   ```

2. **Test connection from host:**
   ```bash
   curl http://localhost:11434/api/tags
   ```

3. **Check API logs for connection errors:**
   ```bash
   docker compose logs api | grep -i ollama
   ```

### Missing Models Error

If you see "model not found" errors:

```bash
# List available models
ollama list

# Pull missing models
ollama pull llama3.2
ollama pull nomic-embed-text
```

### RAG Not Working

1. **Verify embeddings exist:**
   ```bash
   ls -la vectordb/
   ```

2. **Rebuild embeddings:**
   ```bash
   docker exec raceline_api python build_embeddings.py
   ```

3. **Check vector store logs:**
   ```bash
   docker compose logs api | grep -i chroma
   ```

### Port Already in Use

If ports 8000, 5173, or 5432 are already in use:

1. Edit `docker-compose.yml` to change port mappings
2. Rebuild containers: `docker compose up -d --build`

### FastF1 Cache Issues

If race data sync fails:

```bash
# Clear FastF1 cache inside container
docker exec raceline_api rm -rf /tmp/fastf1_cache/*

# Retry sync
docker exec raceline_api python sync_season.py 2024
```

## 📊 Project Structure

```
raceline-ai/
├── api/                    # FastAPI backend
│   ├── main.py            # API routes and LLM setup
│   ├── fastf1_service.py  # F1 data fetching logic
│   ├── sync_season.py     # Season data sync script
│   ├── build_embeddings.py # RAG vector store builder
│   ├── init.sql           # Database schema
│   ├── requirements.txt   # Python dependencies
│   └── Dockerfile         # API container definition
├── app/                    # React frontend
│   ├── src/
│   │   ├── App.jsx        # Main application component
│   │   ├── index.css      # Styling
│   │   └── main.jsx       # React entry point
│   ├── package.json       # Node dependencies
│   └── Dockerfile         # Web container definition
├── vectordb/              # ChromaDB vector store (generated)
├── docker-compose.yml     # Service orchestration
└── README.md             # This file
```

## 🎯 Why This Project is Valuable

1. **Complete F1 Analytics Solution**: Not just a data viewer, but a full analytics platform with AI capabilities
2. **Privacy-First AI**: All AI processing happens locally - your data never leaves your machine
3. **Real-Time Data**: Always up-to-date with official F1 timing data
4. **Educational Value**: Great example of modern full-stack development with AI integration
5. **Production Ready**: Proper error handling, logging, database migrations, and containerization
6. **Extensible**: Easy to add new features, data sources, or AI capabilities
7. **Performance**: Optimized queries, caching, and efficient data structures

## 🔮 Future Enhancements

Potential improvements and features:

- [ ] Sprint race results and points
- [ ] Qualifying session data
- [ ] Lap-by-lap telemetry visualization
- [ ] Driver comparison tools
- [ ] Predictive analytics
- [ ] Real-time race updates during live sessions
- [ ] Export data to CSV/JSON
- [ ] User authentication and saved queries
- [ ] Mobile app version

## 📝 License

[Add your license here]

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📧 Contact

[Add your contact information]

---

**Built with ❤️ for Formula 1 fans and data enthusiasts**

