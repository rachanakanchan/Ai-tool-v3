# Ai-tool v3 - AI-Powered Skills Assessment Platform

A comprehensive full-stack application for assessing Python (and SQL) programming skills with AI-generated questions.

## 🚀 What's New in v3

### New Features
- ✅ **Pre-Generated Question Pool**: Questions are generated ahead of time, not on-demand
- ✅ **Instant Assessment Start**: No waiting - questions selected from pool instantly
- ✅ **Question Metrics**: Track difficulty via success/partial/failed rates per question
- ✅ **Smart Question Selection**: Exclude previously shown questions on retakes
- ✅ **Admin Pool Management**: Generate 5-50 questions at a time via admin panel
- ✅ **Batch Generation**: Avoids duplicates by passing existing titles to agent
- ✅ **Increased Agent Steps**: 50 max steps for complex Specialist questions

### Inherited from v2
- ✅ **Real Authentication**: JWT-based authentication with proper password hashing
- ✅ **Database-First**: All progress stored in SQLite/PostgreSQL, not localStorage
- ✅ **AI-Generated Questions**: Dynamic question generation using OpenAI (via LangGraph agent)
- ✅ **Proper API Structure**: RESTful routes with authentication middleware
- ✅ **Admin Security**: Protected admin endpoints with role-based access
- ✅ **Code Verification**: All generated solutions are verified before saving

### Architecture

```
Ai-tool-v3/
├── backend/
│   ├── app.py                 # Flask application factory
│   ├── config.py              # Configuration management
│   ├── db.py                  # Database setup
│   ├── models/                # SQLAlchemy models
│   │   ├── user.py           # User model (candidates & admins)
│   │   ├── question.py       # Question & TestCase models
│   │   ├── question_pool.py  # NEW: QuestionPool, UserShownQuestions
│   │   ├── assessment.py     # Assessment tracking
│   │   └── submission.py     # Code submissions
│   ├── routes/                # API endpoints
│   │   ├── auth.py           # /api/auth/*
│   │   ├── questions.py      # /api/questions/*
│   │   ├── assessments.py    # /api/assessments/* (uses pool)
│   │   └── admin.py          # /api/admin/* (pool management)
│   ├── services/              # Business logic
│   │   ├── question_generator.py   # AI question generation
│   │   ├── question_pool_service.py # NEW: Pool selection logic
│   │   ├── code_executor.py        # Safe code execution
│   │   └── evaluator.py            # Submission evaluation
│   └── utils/                 # Utilities
│       ├── auth.py           # JWT & password utilities
│       └── decorators.py     # @token_required, @admin_required
├── frontend/                  # React frontend
└── README.md
```

## 📋 Prerequisites

- Python 3.9+
- Node.js 18+
- OpenAI API key (for AI question generation)

## 🛠️ Backend Setup

```bash
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set environment variables
export SECRET_KEY="your-secret-key"
export JWT_SECRET_KEY="your-jwt-secret"
export OPENAI_API_KEY="sk-your-openai-key"

# Run the server
python app.py
```

Backend runs on: http://127.0.0.1:5000

## 🎨 Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm start
```

Frontend runs on: http://localhost:3000

## 📡 API Endpoints

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/signup` | Register new user |
| POST | `/api/auth/login` | Login and get JWT |
| GET | `/api/auth/me` | Get current user |
| GET | `/api/auth/progress` | Get candidate progress |

### Questions
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/questions/generate` | Generate AI questions |
| GET | `/api/questions/active/:lang/:level` | Get active question set |
| GET | `/api/questions/:setId` | Get question set by ID |

### Assessments
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/assessments/start` | Start new assessment (uses pool!) |
| POST | `/api/assessments/:id/run` | Run code (test) |
| POST | `/api/assessments/:id/submit-question` | Submit answer |
| POST | `/api/assessments/:id/complete` | Complete assessment |
| GET | `/api/assessments/history` | Get user's history |

### Admin (Protected)
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/admin/dashboard` | Dashboard stats |
| GET | `/api/admin/candidates` | List all candidates |
| GET | `/api/admin/candidates/:id` | Candidate details |
| POST | `/api/admin/candidates/:id/unlock` | Unlock user |
| GET | `/api/admin/reports/summary` | Summary report |

### Admin - Question Pool (NEW in v3)
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/admin/questions/pool-status` | Get pool status for all levels |
| GET | `/api/admin/questions/pool` | List all pool questions |
| GET | `/api/admin/questions/pool/:id` | Get single pool question |
| POST | `/api/admin/questions/pool/:id/toggle` | Enable/disable question |
| POST | `/api/admin/questions/generate-pool` | Generate questions for pool |
| POST | `/api/admin/questions/generate-pool-stream` | Generate with SSE progress |

## 🔐 Authentication

All protected endpoints require a JWT token in the Authorization header:

```
Authorization: Bearer <your-jwt-token>
```

### Default Admin Credentials
- Email: `admin@skillforge.com`
- Password: `admin123`

## 🧠 AI Question Generation

The system uses OpenAI's GPT models to generate coding questions. Two modes are available:

1. **Simple Mode**: Direct API call to OpenAI
2. **Agentic Mode**: Uses LangGraph ReAct agent for better verification

```python
# Generate questions via API
POST /api/questions/generate
{
    "language": "python",
    "level": "Beginner",
    "use_agentic": false
}
```

## 📊 Assessment Levels

| Level | Difficulty | Topics |
|-------|-----------|--------|
| Beginner | Easy | Loops, conditionals, basic functions |
| Intermediate1 | Medium | Strings, lists, recursion |
| Intermediate2 | Medium-Hard | Dictionaries, sorting, searching |
| Specialist1 | Hard | Algorithms, data structures |
| Specialist2 | Expert | DP, graphs, optimization |

## 🗄️ Database Schema

```
users
├── id, name, email, password_hash
├── role (candidate/admin)
├── current_level, graduated
└── locked_until, is_on_retry

question_pool (NEW in v3)
├── id, language, level
├── function_name, title, question_text
├── sample_input, sample_output
├── solution_code, verified
├── times_shown (metric)
├── successful_count, partial_count, failed_count (metrics)
└── difficulty_score (calculated)

question_pool_test_cases (NEW in v3)
├── id, question_id
├── input_value, expected_output
└── visible

user_shown_questions (NEW in v3)
├── id, user_id, question_pool_id
├── assessment_id, language, level
├── shown_at
└── submission_score, submission_result

generated_question_sets (legacy, for fallback)
├── id, language, level
├── generated_at, model_used
└── is_active

questions (legacy)
├── id, question_set_id
├── function_name, question_text
├── sample_input, sample_output
├── solution_code, verified
└── test_cases[]

assessments
├── id, user_id, question_set_id (nullable for pool-based)
├── language, level, status
├── score_percent, passed_questions
└── started_at, completed_at

submissions
├── id, user_id, assessment_id
├── question_index, code
├── passed, passed_test_cases
└── score_percent
```

## 🧪 Testing

```bash
# Test health endpoint
curl http://localhost:5000/api/health

# Login
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@skillforge.com", "password": "admin123"}'

# Get dashboard (with token)
curl http://localhost:5000/api/admin/dashboard \
  -H "Authorization: Bearer <token>"
```

## 📝 Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `SECRET_KEY` | Flask secret key | dev-secret-key |
| `JWT_SECRET_KEY` | JWT signing key | jwt-secret-key |
| `DATABASE_URL` | Database connection | sqlite:///skillforge.db |
| `OPENAI_API_KEY` | OpenAI API key | (required) |
| `OPENAI_MODEL` | Model to use | gpt-5-mini |
| `MAX_AGENT_STEPS` | Max reasoning steps for agent | 50 |
| `GENERATION_TIMEOUT` | Timeout for generation (seconds) | 180 |

## 🎯 Question Pool Management (v3)

### Initial Setup

After running the migration, generate questions for the pool:

```bash
# Run migration to create new tables
cd backend
python migrate_question_pool.py

# Check pool status
python migrate_question_pool.py --status
```

### Generate Questions via API

```bash
# Generate 10 Beginner questions (2 batches of 5)
curl -X POST http://localhost:5000/api/admin/questions/generate-pool \
  -H "Authorization: Bearer <admin-token>" \
  -H "Content-Type: application/json" \
  -d '{"language": "python", "level": "Beginner", "count": 10}'

# Check pool status
curl http://localhost:5000/api/admin/questions/pool-status \
  -H "Authorization: Bearer <admin-token>"
```

### Pool Metrics

Each question tracks:
- `times_shown`: How many times shown to users
- `successful_count`: Submissions with 70%+ score
- `partial_count`: Submissions with 1-69% score
- `failed_count`: Submissions with 0% score
- `difficulty_score`: Calculated difficulty (higher = harder)

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📄 License

MIT License

