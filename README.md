# KTL Automation Bootcamp

A collection of 10 AI-powered Flask mini-apps built for the KTL team bootcamp. Each app uses OpenAI's GPT-4 Vision API to analyze images and provide entertaining, creative responses.

## 🎯 Mini-Apps Collection

### 1. **Aura Checker**
Analyzes photos to determine someone's "aura score" and vibe.
- **Path**: `aura-checker/`
- **Endpoint**: Analyzes uploaded images for aura energy
- **Response**: Aura score (0-100) with personality insights

### 2. **Delusion Calculator**
Rates how delusional someone's expectations or situations are.
- **Path**: `delusion-calculator/`
- **Endpoint**: Analyzes images for delusion levels
- **Response**: Delusion percentage with reality check

### 3. **Fit or Fraud**
Judges outfit choices and fashion sense.
- **Path**: `fit-or-fraud/`
- **Endpoint**: Analyzes clothing and style
- **Response**: Fashion verdict with styling tips

### 4. **Fridge Fortune**
Predicts your future based on fridge contents.
- **Path**: `fridge-fortune/`
- **Endpoint**: Analyzes fridge photos
- **Response**: Fortune telling based on food choices

### 5. **Green Flag Checker**
Identifies positive traits and red/green flags in photos.
- **Path**: `green-flag-checker/`
- **Endpoint**: Analyzes images for personality flags
- **Response**: List of green flags and potential red flags

### 6. **How Rich Do I Look**
Estimates wealth level based on appearance and surroundings.
- **Path**: `how-rich-do-i-look/`
- **Endpoint**: Analyzes photos for wealth indicators
- **Response**: Estimated wealth bracket with observations

### 7. **Meme Lawyer**
Provides legal defense for questionable memes and posts.
- **Path**: `meme-lawyer/`
- **Endpoint**: Analyzes memes for legal implications
- **Response**: Legal defense argument with humor

### 8. **NPC or Main Character**
Determines if someone has main character energy or NPC vibes.
- **Path**: `npc-or-main-character/`
- **Endpoint**: Analyzes photos for protagonist energy
- **Response**: Main character score with personality analysis

### 9. **Room Roast**
Brutally roasts your room setup and decor choices.
- **Path**: `room-roast/`
- **Endpoint**: Analyzes room photos
- **Response**: Comedic roast with improvement suggestions

### 10. **Should I Post This**
Advises whether you should post something on social media.
- **Path**: `should-i-post-this/`
- **Endpoint**: Analyzes images for post-worthiness
- **Response**: Yes/No verdict with reasoning

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- OpenAI API key

### Installation

1. Clone the repository:
```bash
git clone https://github.com/waleed-might-code/ktl-automation-bootcamp.git
cd ktl-automation-bootcamp
```

2. Choose an app and navigate to its directory:
```bash
cd aura-checker  # or any other app
```

3. Create a virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

4. Install dependencies:
```bash
pip install -r requirements.txt
```

5. Create a `.env` file:
```bash
echo "OPENAI_API_KEY=your_api_key_here" > .env
```

6. Run the app:
```bash
python app.py
```

7. Open your browser to `http://localhost:5000`

## 📁 Project Structure

```
ktl-automation-bootcamp/
├── aura-checker/
│   ├── app.py
│   ├── requirements.txt
│   ├── .env
│   └── templates/
│       └── index.html
├── delusion-calculator/
│   ├── app.py
│   ├── requirements.txt
│   ├── .env
│   └── templates/
│       └── index.html
... (similar structure for all apps)
```

## 🛠️ Tech Stack

- **Backend**: Flask (Python)
- **AI**: OpenAI GPT-4 Vision API
- **Frontend**: HTML, CSS, JavaScript
- **Image Processing**: Base64 encoding
- **Environment**: python-dotenv

## 🔑 Environment Variables

Each app requires an `.env` file with:
```
OPENAI_API_KEY=your_openai_api_key
```

## 📝 API Usage

All apps follow the same pattern:

**Endpoint**: `POST /analyze`

**Request**:
```json
{
  "image": "base64_encoded_image_string"
}
```

**Response**:
```json
{
  "result": "AI-generated analysis text"
}
```

## 🎨 Features

- Clean, responsive UI
- Real-time image upload and analysis
- Error handling and validation
- Base64 image encoding
- OpenAI GPT-4 Vision integration
- Entertaining and creative AI responses

## 🚢 Deployment

Each app can be deployed independently:

### Option 1: Traditional Server
```bash
gunicorn app:app --bind 0.0.0.0:5000
```

### Option 2: Systemd Service
```bash
# Deploy using pexo-ssh tool
$PEXO_PYTHON $PEXO_SSH default deploy app-name --start-cmd "venv/bin/python app.py" --env OPENAI_API_KEY=your_key
```

### Option 3: Cloudflare Tunnel
```bash
# Expose publicly
$PEXO_PYTHON $PEXO_TUNNEL expose app-name 5000
```

## 📚 Learning Objectives

This bootcamp covers:
- Flask web framework basics
- RESTful API design
- OpenAI API integration
- Image processing and encoding
- Environment variable management
- Error handling and validation
- Frontend-backend communication
- Deployment strategies

## 🤝 Contributing

Feel free to fork and create your own AI-powered mini-apps!

## 📄 License

MIT License - feel free to use these apps for learning and fun!

## 🎓 KTL Bootcamp

Built as part of the KTL team's 7-day automation and backend bootcamp.

---

**Note**: Remember to keep your OpenAI API keys secure and never commit them to version control!
