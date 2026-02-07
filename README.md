# MagicWand

**Real-time Speech-to-Text & Spell Detection System**

MagicWand is a high-performance, real-time audio processing engine designed for detecting "spells" (specific keywords or phrases) from spoken audio. It combines Voice Activity Detection (VAD) with state-of-the-art Speech-to-Text (STT) models to provide low-latency, accurate recognition.

## Features

- **Real-time Processing**: Robust pipeline using `silero-vad` for efficient voice detection and `faster-whisper` for rapid transcription.
- **Hybrid Phonetic Spell Matching**:
  - **Japanese**: Uses `pykakasi` to match Katakana (e.g., "火の玉" matches "Hinotama", "ひのたま").
  - **English**: Uses **Metaphone** to match by sound (e.g., "Protagon" matches "Protego").
  - Supports fuzzy matching for tolerance against minor transcription errors.
- **Spell Persistence**: Spells are automatically saved to `spells.json` and loaded on server restart. 
- **Dual Input Sources**:
  - **Local Microphone**: Captures audio directly from the server's machine.
  - **Network Stream**: Accepts audio streams via WebSocket (great for web clients or remote devices).
- **Dynamic Configuration**:
  - Register new spells on the fly via API.
  - Change STT language (English/Japanese) and tasks (Transcribe/Translate) dynamically.
  - Optimized for stability with repetition penalties and context prompting.
- **Web Client**: Included HTML5/JS client for easy testing and demonstration.

## Installation

### Prerequisites
- Python 3.10 or higher
- `ffmpeg` (required for audio processing libraries)

### Setup

1.  **Clone the repository**
    ```bash
    git clone <repository_url>
    cd Magicwand
    ```

2.  **Create a Virtual Environment**
    ```bash
    python3 -m venv venv
    source venv/bin/activate  # On Windows: venv\Scripts\activate
    ```

3.  **Install Dependencies**
    ```bash
    pip install -r requirements.txt
    ```

## Usage

### 1. Run the Server
Start the FastAPI server:
```bash
uvicorn src.main:app --host 0.0.0.0 --port 8001 --reload
```
The server will start on `http://0.0.0.0:8001`.

### 2. Use the Web Client
Open your browser and navigate to:
[http://localhost:8001/static/index.html](http://localhost:8001/static/index.html)

- **Start Mic**: Begins streaming audio from your browser to the server.
- **Log**: Shows real-time transcription results sent back from the server.
- **Settings**: Allows you to change the STT language and register new spells.

## API Documentation

### WebSocket Audio Stream
**Endpoint**: `/ws/audio`
- Streams raw 32-bit float PCM audio (16kHz recommended, but server handles buffering).
- Receives JSON messages with transcription results: `{"type": "transcription", "text": "..."}`.

### Register Spells
**Endpoint**: `POST /spells`
- dynamically registers new spells with variations.
- **Phonetic Matching**: You can register spells in Kanji/Hiragana, and they will naturally match spoken input.

**Example**:
```bash
curl -X POST http://localhost:8001/spells \
     -H "Content-Type: application/json" \
     -d '{
           "spells": [
             {"id": "fireball", "variations": ["fireball", "ファイアボール", "火の玉"]},
             {"id": "heal", "variations": ["heal", "回復", "ヒール"]}
           ]
         }'
```

### Configure Language
**Endpoint**: `POST /config/language`
- Switches the STT model's language and task.

**Example**:
```bash
# Switch to English Translation (Japanese audio -> English text)
curl -X POST http://localhost:8001/config/language \
     -H "Content-Type: application/json" \
     -d '{"language": "en", "task": "translate"}'
```

## Configuration

Environment variables can be set in `.env` (not included, use `src/config.py` defaults) or exported in the shell.
- `WEBHOOK_URL`: URL to send detected spell events to (optional).

## Project Structure

- `src/`: Source code
  - `main.py`: FastAPI application entry point.
  - `processing.py`: Core `AudioProcessor` logic (VAD buffer, pipeline).
  - `inference.py`: `InferenceEngine` wrapper for Whisper and Silero VAD.
  - `spell_matcher.py`: Phonetic matching logic using `pykakasi`.
- `static/`: Web client files (`index.html`).
- `tests/`: Verification scripts.

## Troubleshooting

### Transcription "Hallucinations" (Repeating words)
If you see the model repeating words (e.g., "bro, bro, bro") or hallucinating:
- The system is pre-configured with `repetition_penalty=1.1` and `beam_size=2` to minimize this.
- If it persists, try speaking clearly or checking your microphone levels.
- You can adjust these parameters in `src/inference.py` if needed.

### Spell Persistence
- Spells are saved to `spells.json` in the root directory.
- If this file is deleted, the server will regenerate it with default spells ("fireball", "heal", "shield") on the next restart.

## License
[MIT](LICENSE)
