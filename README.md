# 🌍 AI Travel Planner

An intelligent, AI-powered travel planning application that leverages LangGraph and OpenAI to create personalized, data-driven itineraries for your next adventure.

![AI Travel Planner](https://img.shields.io/badge/version-2.0-blue.svg)
![Python](https://img.shields.io/badge/python-3.10+-3776ab.svg)
![Flask](https://img.shields.io/badge/flask-2.0+-000000.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

---

## ✨ Features

### 🎯 Core Planning Features
- **AI-Powered Itinerary Generation**: Describe your ideal trip and let AI craft a personalized itinerary
- **Intelligent Recommendations**: Get suggestions for attractions, restaurants, and activities based on preferences
- **Flight Search & Booking Info**: Real-time flight options from your origin to destination with airlines, prices, and schedules
- **Weather Integration**: Real-time weather data for your destination to plan accordingly
- **Travel News**: Stay updated with current events and travel advisories at your destination
- **Budget Planning**: Intelligent budget breakdown and cost optimization recommendations
- **Logistics Support**: Distance estimation, accommodation options, and transportation recommendations

### 🎨 User Experience
- **Beautiful, Responsive UI**: Modern design with gradient hero banner featuring beach imagery
- **Sidebar Navigation**: Quick access to past trips for easy retrieval
- **Real-time Feedback**: Loading states, success messages, and error handling
- **Debug Mode**: Developer-friendly debug panel showing raw state and tool traces
- **Mobile Optimized**: Works seamlessly on all devices (mobile, tablet, desktop)

### 📥 Export Options
- **Markdown Export**: Download your itinerary as formatted Markdown
- **PDF Export**: Generate professional PDF documents of your travel plans
- **Calendar Export**: Create ICS calendar files to import into your calendar app

### 💾 Trip History
- **Past Trips Storage**: All your previous trips are saved and easily accessible
- **Quick Retrieval**: One-click access to view and reuse past itineraries
- **Full Trip Data**: Complete information including weather, news, logistics, and more

---

## 🛠️ Tech Stack

### Frontend
- **Framework**: Flask (Python)
- **Templates**: Jinja2 HTML Templates
- **Styling**: Custom CSS3 (700+ lines, production-ready)
- **JavaScript**: Vanilla JS for interactivity and animations
- **No External Dependencies**: Self-hosted, no CDN required

### Backend
- **API Framework**: FastAPI
- **LLM Integration**: LangChain & LangGraph
- **LLM Provider**: Groq (with fallback to Ollama)
- **Data Search**: Tavily Search API
- **Async Processing**: Full async/await support with asyncpg

### Data & Storage
- **Database**: SQLAlchemy ORM
  - PostgreSQL (production)
  - SQLite (development)
- **Memory System**: JSON-based file storage for past trips
- **Data Export**: ReportLab (PDF), iCalendar (ICS), Markdown

### Development Tools
- **Package Manager**: pip, poetry
- **Python Version**: 3.10+
- **Async Runtime**: asyncio with uvicorn

---

## 🚀 How to Run

### Prerequisites
- Python 3.10 or higher
- pip or poetry package manager
- API keys for:
  - Groq (for LLM)
  - Tavily (for web search)

### 1. Clone the Repository
```bash
git clone <repository-url>
cd agentic-ai-travel-planner
```

### 2. Create Virtual Environment
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Set Environment Variables
Create a `.env` file in the project root:
```bash
# LLM Configuration
GROQ_API_KEY=your_groq_api_key_here

# Search Configuration
TAVILY_API_KEY=your_tavily_api_key_here

# Backend URL
TRAVEL_PLANNER_API_URL=http://127.0.0.1:8000

# Flask Configuration
FLASK_ENV=development
FLASK_DEBUG=True
```

### 5. Run the Backend API
In terminal 1:
```bash
python -m uvicorn api:app --host 0.0.0.0 --port 8000 --reload
```

Expected output:
```
INFO:     Application startup complete
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### 6. Run the Flask Application
In terminal 2:
```bash
python app.py
```

Expected output:
```
 * Serving Flask app 'app'
 * Running on http://127.0.0.1:5000
```

### 7. Access the Application
Open your browser and navigate to:
```
http://localhost:5000
```

---

## 📋 API Endpoints

### Trip Planning
- **`POST /api/plan`** - Generate a travel itinerary
  - Request: `{ user_input, origin?, destination?, days?, start_date?, end_date?, budget? }`
  - Response: Complete itinerary with places, flights, weather, news, logistics, budget

### Trip Management
- **`GET /api/trips`** - Get all saved trips
- **`GET /api/trip/<id>`** - Retrieve a specific trip by ID

### Export
- **`POST /export/markdown`** - Export itinerary as Markdown
- **`POST /export/pdf`** - Export itinerary as PDF
- **`POST /export/ics`** - Export itinerary as Calendar (ICS)

### Health Check
- **`GET /health`** - API health status

---

## 🎨 Customization

### Update Brand Colors
Edit the CSS variables in `static/css/style.css`:
```css
:root {
    --primary-color: #2563eb;        /* Main blue */
    --secondary-color: #f59e0b;      /* Accent amber */
    --success-color: #10b981;        /* Success green */
    --error-color: #ef4444;          /* Error red */
}
```

### Change Hero Banner Image
Update the background image URL in `static/css/style.css`:
```css
.hero-banner {
    background: linear-gradient(rgba(0, 0, 0, 0.4), rgba(0, 0, 0, 0.4)),
                url('YOUR_IMAGE_URL') center/cover no-repeat;
}
```

### Update Flask Port
Edit `app.py`:
```python
if __name__ == '__main__':
    app.run(debug=True, port=YOUR_PORT)
```

---

## 📱 Application Structure

```
agentic-ai-travel-planner/
├── app.py                      # Flask application & routes
├── api.py                      # FastAPI backend
├── graph.py                    # LangGraph workflow
├── agents.py                   # AI agents
├── tools.py                    # Tool definitions
├── memory.py                   # Trip memory management
├── storage.py                  # Database operations
├── exports.py                  # Export functions
├── state.py                    # State definitions
├── config.py                   # Configuration
├── db.py                       # Database setup
│
├── templates/
│   ├── base.html              # Base layout template
│   └── index.html             # Main page
│
├── static/
│   ├── css/
│   │   └── style.css          # All styling (700+ lines)
│   └── js/
│       └── main.js            # Frontend interactions
│
├── data/
│   └── trips.json             # Saved trips
│
├── requirements.txt           # Python dependencies
└── README.md                  # This file
```

---

## 🔄 Workflow

### Trip Planning Process

1. **User Input** → User describes desired trip with origin, destination, dates, and preferences
2. **LangGraph Analysis** → AI analyzes requirements and identifies missing information
3. **Specialist Agents** → Multiple parallel agents gather data:
   - **Search Agent**: Searches for attractions, places, and things to do
   - **Flights Agent**: Searches for flight options with airlines, prices, and schedules
   - **Weather Agent**: Fetches weather forecasts and climate info
   - **News Agent**: Gets travel advisories and current events
   - **Logistics Agent**: Calculates distances and transportation options
   - **Budget Agent**: Estimates costs and creates budget breakdown
4. **Data Integration** → AI combines all gathered data
5. **Itinerary Compilation** → Generates comprehensive day-by-day itinerary with:
   - Flight booking information and options
   - Daily activities and recommended attractions
   - Weather-aware packing suggestions
   - Budget allocation per day
   - Logistics and transportation tips
6. **Storage** → Trip saved to memory and database with all details
7. **Export** → User can export itinerary in multiple formats

---

## 🎯 Use Cases

- **Vacation Planning**: Generate complete multi-day itineraries
- **Business Travel**: Quick city guides with logistics
- **Adventure Trips**: Activity-focused recommendations
- **Budget Travel**: Cost-optimized options
- **Family Vacations**: Kid-friendly attractions and schedules
- **Solo Travel**: Safety tips and traveler recommendations

---

## 🛠️ AI-Powered Tools

The application uses multiple specialized AI agents that leverage LangGraph for orchestration:

| Tool | Function | API Source |
|------|----------|-----------|
| **Search Agent** | Discovers attractions, restaurants, and activities | Tavily Search |
| **Flights Agent** | Searches flight options with prices and schedules | Tavily Search (Flight queries) |
| **Weather Agent** | Fetches weather forecasts and climate info | OpenWeather API |
| **News Agent** | Gets travel news and advisories | NewsAPI |
| **Logistics Agent** | Calculates distances and routes | Distance estimation |
| **Budget Agent** | Estimates trip costs and categories | LLM-based estimation |

Each agent uses a ReAct (Reasoning + Acting) loop with LangChain tools and runs in parallel for optimal performance.

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `GROQ_API_KEY` | Groq API key for LLM | Required |
| `TAVILY_API_KEY` | Tavily API key for search | Required |
| `TRAVEL_PLANNER_API_URL` | Backend API URL | `http://127.0.0.1:8000` |
| `FLASK_ENV` | Flask environment | `development` |
| `FLASK_DEBUG` | Debug mode | `True` |
| `DATABASE_URL` | Database connection string | `sqlite:///trips.db` |

### Performance Settings

Edit `app.py` and `api.py` to adjust:
- API timeout (default: 120 seconds)
- Max planning steps (default: 10)
- Batch sizes for parallel tool calls

---

## 🐛 Troubleshooting

### Port Already in Use
```bash
# Kill process using port 5000
lsof -i :5000
kill -9 <PID>

# Or use different port
python app.py --port 5001
```

### Backend Connection Error
```bash
# Verify API is running
curl http://localhost:8000/health

# Set correct URL
export TRAVEL_PLANNER_API_URL=http://localhost:8000
```

### Missing API Keys
```bash
# Check environment variables
echo $GROQ_API_KEY
echo $TAVILY_API_KEY

# Or check .env file exists
cat .env
```

### Database Issues
```bash
# Reset database
rm trips.db

# Reinitialize
python app.py
```

---

## 🚢 Production Deployment

### Using Gunicorn & Nginx

```bash
# Install Gunicorn
pip install gunicorn

# Run Flask with Gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

### Docker Support
```dockerfile
FROM python:3.10
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:app"]
```

---

## 📊 Performance Metrics

- **Itinerary Generation**: 10-30 seconds (depending on API response times)
- **Page Load**: < 2 seconds
- **Export Generation**: < 5 seconds
- **API Response**: < 2 seconds for trip retrieval

---

## 🤝 Contributing

Contributions are welcome! To contribute:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📝 License

This project is licensed under the MIT License - see LICENSE file for details.

---

## 🙏 Acknowledgments

- **LangChain & LangGraph**: For powerful AI orchestration
- **Groq**: For fast LLM inference
- **FastAPI**: For modern Python web framework
- **Flask**: For lightweight frontend framework
- **Unsplash**: For beautiful beach imagery

---

## 📧 Support

For issues, feature requests, or questions:
- Open an issue on GitHub
- Check existing documentation
- Review the debug panel in the app for detailed error information

---

## 🗺️ Roadmap

### ✅ Completed Features
- [x] **Flight Search Integration** - Real-time flight options from any origin to destination
- [x] **Multi-destination Planning** - Support for complex multi-city itineraries
- [x] **Weather Integration** - Real-time weather forecasts
- [x] **Budget Estimation** - Intelligent cost breakdown
- [x] **Export Functionality** - PDF, Markdown, and ICS formats

### 🚀 Planned Features
- [ ] User authentication and profiles
- [ ] Social sharing of itineraries
- [ ] Mobile app (React Native)
- [ ] Real-time collaboration on trips
- [ ] Hotel and accommodation recommendations
- [ ] Integration with Skyscanner/Kayak APIs for live flight bookings
- [ ] Restaurant recommendations with ratings
- [ ] Enhanced budget tracking with expense logging
- [ ] AI photo recommendations from destination
- [ ] Multi-language support
- [ ] Visa requirements checking
- [ ] Travel insurance recommendations

---

**Happy Travels! 🌴✈️🗺️**

*Last Updated: April 2026*
