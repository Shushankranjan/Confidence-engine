# Confidence Integrity Engine - Architecture

## Project Overview
A real-time speech analysis system that detects acoustic incongruence by analyzing vocal jitter, shimmer, pitch patterns, and intensity to identify moments where high vocal confidence may mask physiological stress.

---

## Folder Structure Explained

```
confidence-engine/
│
├── backend/                    # Python FastAPI backend
│   ├── app/
│   │   ├── api/               # HTTP & WebSocket endpoints
│   │   │   ├── routes/        # Route handlers (audio streaming, calibration)
│   │   │   └── websocket/     # Real-time audio processing endpoints
│   │   │
│   │   ├── core/              # Core business logic & configuration
│   │   │   ├── config.py      # App settings (sampling rate, window size, thresholds)
│   │   │   ├── audio_processor.py  # Main audio processing pipeline
│   │   │   └── feature_extractor.py # Acoustic feature computation
│   │   │
│   │   ├── models/            # Data models & schemas
│   │   │   ├── baseline.py    # Speaker baseline model (Pydantic)
│   │   │   ├── analysis.py    # Real-time analysis result schemas
│   │   │   └── audio.py       # Audio chunk metadata
│   │   │
│   │   ├── services/          # Business logic layer
│   │   │   ├── calibration_service.py  # Baseline creation logic
│   │   │   ├── anomaly_detector.py     # Deviation scoring
│   │   │   └── audio_buffer.py         # Circular buffer for streaming
│   │   │
│   │   └── utils/             # Helper functions
│   │       ├── signal_processing.py  # Jitter, shimmer, pitch extraction
│   │       ├── validators.py         # Input validation
│   │       └── logger.py             # Structured logging
│   │
│   └── tests/                 # Unit & integration tests
│       ├── test_feature_extraction.py
│       └── test_calibration.py
│
├── frontend/                  # React + WebSocket client
│   ├── src/
│   │   ├── components/        # React UI components
│   │   │   ├── AudioRecorder.jsx     # Microphone access & streaming
│   │   │   ├── CalibrationView.jsx   # Baseline setup wizard
│   │   │   ├── LiveDashboard.jsx     # Real-time score visualization
│   │   │   └── PitchGraph.jsx        # Pitch contour chart
│   │   │
│   │   ├── hooks/             # Custom React hooks
│   │   │   ├── useAudioStream.js     # WebSocket audio streaming
│   │   │   └── useBaseline.js        # Baseline state management
│   │   │
│   │   └── services/          # Frontend services
│   │       ├── websocket.js          # WebSocket client wrapper
│   │       └── audioProcessor.js     # Client-side audio chunking
│   │
│   └── public/                # Static assets
│
├── data/                      # Persistent data storage
│   ├── baselines/            # JSON files with speaker baselines
│   │   └── user_12345_baseline.json
│   │
│   └── recordings/           # Optional: saved audio samples for analysis
│       └── session_67890.wav
│
└── docs/                      # Documentation
    ├── ARCHITECTURE.md       # This file
    ├── API.md               # API endpoint documentation
    └── ALGORITHMS.md        # Scientific explanation of features
```

---

## Why This Structure?

### Backend Design Principles

#### 1. **`backend/app/api/`** - API Layer
**Purpose:** Exposes endpoints to the outside world (REST + WebSocket).

**Why separate from core logic?**
- **Testability:** Core logic can be tested without spinning up HTTP servers
- **Flexibility:** Easy to swap FastAPI for Flask/Django later
- **Security:** Input validation happens here before reaching core logic

**What goes here:**
- Route definitions (`@app.post("/calibrate")`)
- Request/response serialization
- WebSocket connection management

---

#### 2. **`backend/app/core/`** - Business Logic Core
**Purpose:** The "brain" of the system. Pure Python functions that do the actual work.

**Why isolated from API layer?**
- **Reusability:** Same logic can be used by CLI, batch jobs, or different APIs
- **Testing:** No HTTP mocking needed
- **Performance:** Can be profiled and optimized independently

**Key files:**
- `config.py`: Centralized settings (sampling rate = 16kHz, window = 500ms)
- `audio_processor.py`: Main pipeline that orchestrates feature extraction → anomaly detection
- `feature_extractor.py`: Implements jitter/shimmer/pitch algorithms

---

#### 3. **`backend/app/models/`** - Data Schemas
**Purpose:** Type-safe data structures using Pydantic.

**Why Pydantic models?**
- **Validation:** Automatically rejects bad data (negative jitter values, etc.)
- **Documentation:** Self-documenting via type hints
- **Serialization:** Easy JSON conversion for API responses

**Example:**
```python
# models/baseline.py
class SpeakerBaseline(BaseModel):
    user_id: str
    jitter_mean: float
    jitter_std: float
    pitch_mean: float
    # ... validates all inputs automatically
```

---

#### 4. **`backend/app/services/`** - Service Layer
**Purpose:** Orchestrates core logic and external dependencies.

**Why separate from core?**
- **Single Responsibility:** Each service does ONE thing well
- **Dependency Injection:** Easy to mock for testing
- **State Management:** Services can maintain stateful connections (databases, caches)

**Examples:**
- `calibration_service.py`: Handles the 60-second baseline recording flow
- `anomaly_detector.py`: Compares live features against baseline
- `audio_buffer.py`: Manages circular buffer for 500ms windows

---

#### 5. **`backend/app/utils/`** - Utilities
**Purpose:** Stateless helper functions used across the app.

**What belongs here:**
- Signal processing math (FFT, autocorrelation)
- File I/O helpers
- Custom validators
- Logging configuration

**Why not in core?**
- These are **tools**, not business logic
- Highly reusable across different projects

---

### Frontend Design Principles

#### 6. **`frontend/src/components/`** - UI Components
**Purpose:** Presentational React components.

**Why component-based?**
- **Reusability:** `<PitchGraph>` can be used in dashboard and debug views
- **Testing:** Easy to test in isolation with mock props
- **Styling:** Each component owns its styles

**Key components:**
- `AudioRecorder.jsx`: Handles `navigator.mediaDevices.getUserMedia()`
- `LiveDashboard.jsx`: Real-time score display (updates via WebSocket)
- `CalibrationView.jsx`: Wizard for baseline setup

---

#### 7. **`frontend/src/hooks/`** - Custom Hooks
**Purpose:** Reusable stateful logic.

**Why hooks?**
- **Separation of Concerns:** Business logic separate from UI
- **Testability:** Can test hooks without rendering components

**Example:**
```javascript
// hooks/useAudioStream.js
export function useAudioStream(websocketUrl) {
  const [isConnected, setConnected] = useState(false);
  const [scores, setScores] = useState([]);
  
  useEffect(() => {
    const ws = new WebSocket(websocketUrl);
    ws.onmessage = (msg) => setScores([...scores, JSON.parse(msg.data)]);
    return () => ws.close();
  }, []);
  
  return { isConnected, scores };
}
```

---

#### 8. **`frontend/src/services/`** - Frontend Services
**Purpose:** Encapsulates external communication.

**Why not inline in components?**
- **Consistency:** All WebSocket logic in one place
- **Error Handling:** Centralized retry/reconnection logic
- **Testing:** Can mock entire service layer

**Example:**
```javascript
// services/websocket.js
export class AudioWebSocket {
  connect(url) { /* ... */ }
  sendAudioChunk(blob) { /* ... */ }
  onScore(callback) { /* ... */ }
}
```

---

### Data Layer

#### 9. **`data/baselines/`** - User Baselines
**Purpose:** Stores calibrated baseline profiles as JSON.

**Why JSON not database?**
- **Simplicity:** MVP doesn't need DB overhead
- **Portability:** Easy to backup/transfer
- **Privacy:** User can delete their own file

**File format:**
```json
{
  "user_id": "alice_123",
  "calibrated_at": "2026-02-10T10:30:00Z",
  "features": {
    "jitter_mean": 0.0012,
    "jitter_std": 0.0003,
    "shimmer_mean": 0.045
  }
}
```

---

#### 10. **`data/recordings/`** - Audio Samples
**Purpose:** (Optional) Store WAV files for offline analysis.

**When to use:**
- Debugging feature extraction
- A/B testing algorithms
- User consent for improving models

---

## Data Flow Architecture

```
┌─────────────┐
│  Microphone │
└──────┬──────┘
       │ getUserMedia()
       ▼
┌─────────────────┐
│ AudioRecorder   │ (React Component)
│ (frontend)      │
└──────┬──────────┘
       │ Binary audio chunks (ArrayBuffer)
       │ WebSocket
       ▼
┌─────────────────────────┐
│ FastAPI WebSocket       │
│ /ws/analyze             │
└──────┬──────────────────┘
       │ Raw bytes
       ▼
┌─────────────────────────┐
│ AudioBuffer Service     │ (Circular buffer)
│ (backend/services)      │
└──────┬──────────────────┘
       │ 500ms windows
       ▼
┌─────────────────────────┐
│ FeatureExtractor        │
│ (backend/core)          │
│ - Jitter (Praat algo)   │
│ - Shimmer               │
│ - Pitch (YIN)           │
│ - Intensity (RMS)       │
└──────┬──────────────────┘
       │ Feature vector
       ▼
┌─────────────────────────┐
│ AnomalyDetector Service │
│ (backend/services)      │
│ Compares vs baseline    │
└──────┬──────────────────┘
       │ Anomaly score (0-100)
       │ WebSocket
       ▼
┌─────────────────────────┐
│ LiveDashboard           │ (React Component)
│ (frontend)              │
│ Real-time chart update  │
└─────────────────────────┘
```

---

## Technology Decisions

### Backend Stack
- **FastAPI**: Async WebSocket support, auto-generated docs
- **NumPy/SciPy**: Signal processing math
- **Parselmouth** (Praat wrapper): Industry-standard jitter/shimmer extraction
- **Librosa**: Pitch tracking (YIN algorithm)

### Frontend Stack
- **React**: Component reusability
- **WebSocket API**: Browser native, no Socket.io overhead
- **Chart.js**: Real-time graphing
- **Tailwind CSS**: Rapid UI prototyping

### Why NOT use?
- ❌ **Django**: Overkill for this project, slower async support
- ❌ **TensorFlow**: Not needed yet (we're doing signal processing, not ML)
- ❌ **PostgreSQL**: Overkill for MVP (JSON files sufficient)

---

## Next Steps

1. ✅ **Project structure** (DONE)
2. 🔲 **Backend: Configuration & dependencies** (`config.py`, `requirements.txt`)
3. 🔲 **Backend: Feature extraction** (`signal_processing.py`)
4. 🔲 **Backend: Calibration service** (`calibration_service.py`)
5. 🔲 **Backend: Real-time WebSocket endpoint** (`api/websocket/analyze.py`)
6. 🔲 **Frontend: Audio recorder component**
7. 🔲 **Frontend: WebSocket client**
8. 🔲 **Integration testing**

---

## Questions to Resolve

1. **Privacy:** Should we store raw audio or just features?
2. **Scaling:** How many concurrent users? (Affects WebSocket server choice)
3. **Deployment:** Docker? Cloud (AWS/GCP)?
4. **Authentication:** Do users need accounts, or is this anonymous/local?

Let me know what you'd like to tackle first!
