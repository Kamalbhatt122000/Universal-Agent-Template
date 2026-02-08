# Universal AI Conversational Agent Template

A configurable AI conversational agent that can be deployed across any business sector, fully adaptable through platform-based configuration.

## Features

- **Multi-Language Support**: English, French, German, Arabic, Italian, Spanish with accent/dialect variations
- **Business Sector Adaptation**: Healthcare, Hospitality, Legal, Financial, Education, and more
- **Role-Based Behavior**: Virtual Agent, Receptionist, Sales Assistant, Emergency Intake, etc.
- **Voice Personality**: Professional, Friendly, Calm, Urgent, Authoritative tones
- **Structured Conversation Flows**: Configurable question sequences with conditional branching
- **Smart Escalation**: Automatic detection of urgency, user requests, and threshold triggers
- **Configuration-Driven**: All behavior controlled via YAML/JSON without code changes

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your API keys
```

### 3. Create Client Configuration

Copy and edit the example configuration:

```bash
cp config/clients/example_client.yaml config/clients/my_client.yaml
```

### 4. Run the Agent

```bash
# Run with LiveKit
python -m src.agent.main

# Or run the API server
python -m src.api.server
```

## Configuration

All agent behavior is controlled through YAML configuration files:

```yaml
client_id: "my_client"
client_name: "My Business"

language:
  language: english
  accent: american_english

voice:
  tone: professional
  speech_rate: 1.0

role:
  role: receptionist
  can_make_recommendations: true

sector:
  sector: healthcare
  is_regulated: true

escalation:
  enabled: true
  triggers:
    urgency_keywords:
      - emergency
      - urgent
```

See `config/clients/example_client.yaml` for a complete example.

## Project Structure

```
├── config/
│   ├── defaults/          # Sector default configurations
│   └── clients/           # Client-specific configurations
├── src/
│   ├── agent/             # Main agent and tools
│   ├── api/               # FastAPI server
│   ├── config/            # Configuration models and loader
│   ├── conversation/      # Flow engine
│   ├── escalation/        # Escalation handling
│   ├── language/          # Language and voice profiles
│   ├── roles/             # Role management
│   └── sectors/           # Sector adapters
└── tests/                 # Unit tests
```

## API Endpoints

When running the API server:

- `GET /health` - Health check
- `GET /api/config` - List all configurations
- `GET /api/config/{client_id}` - Get specific configuration
- `POST /api/config/validate` - Validate configuration
- `POST /api/config` - Create/update configuration
- `GET /api/reference/sectors` - Available sectors
- `GET /api/reference/roles` - Available roles    
- `GET /api/reference/languages` - Available languages

## Testing

```bash
pytest tests/ -v
```

## License

MIT
