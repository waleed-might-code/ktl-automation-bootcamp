import os
import base64
import io
from flask import Flask, render_template, request, jsonify
from groq import Groq
from PIL import Image
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10MB max

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

def resize_image(image_file):
    """Resize image to max 1024px while maintaining aspect ratio"""
    img = Image.open(image_file)
    
    # Convert RGBA to RGB if necessary
    if img.mode == 'RGBA':
        img = img.convert('RGB')
    
    # Resize if larger than 1024px
    max_size = 1024
    if max(img.size) > max_size:
        ratio = max_size / max(img.size)
        new_size = tuple(int(dim * ratio) for dim in img.size)
        img = img.resize(new_size, Image.Resampling.LANCZOS)
    
    # Convert to base64
    buffer = io.BytesIO()
    img.save(buffer, format='JPEG', quality=85)
    buffer.seek(0)
    return base64.b64encode(buffer.read()).decode('utf-8')

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/analyze', methods=['POST'])
def analyze():
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'No image provided'}), 400
        
        image_file = request.files['image']
        if image_file.filename == '':
            return jsonify({'error': 'No image selected'}), 400
        
        # Resize and encode image
        b64_image = resize_image(image_file)
        
        # Call Groq vision API
        prompt = """Analyze this image and determine if the person/space gives off NPC (Non-Player Character) or Main Character energy.

Consider:
- Confidence, uniqueness, and presence
- Environment, styling, and aesthetic choices
- Overall vibe and energy level

Provide your analysis in this EXACT format:

VERDICT: [NPC or Main Character]
SCORE: [0-100 number only]
ARCHETYPE: [one short archetype label like "The Protagonist", "Background Extra", "Quest Giver", etc.]
REASON: [one sentence explaining the strongest indicator]
QUEST: [describe either a side quest (for NPC) or main quest (for Main Character) they're on]
CLOSING: [one dramatic, memorable closing line]"""
        
        response = client.chat.completions.create(
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            messages=[{
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_image}"}}
                ]
            }],
            max_tokens=500,
            temperature=0.8
        )
        
        result_text = response.choices[0].message.content
        
        # Parse the response
        lines = result_text.strip().split('\n')
        result = {}
        
        for line in lines:
            if line.startswith('VERDICT:'):
                result['verdict'] = line.replace('VERDICT:', '').strip()
            elif line.startswith('SCORE:'):
                result['score'] = line.replace('SCORE:', '').strip()
            elif line.startswith('ARCHETYPE:'):
                result['archetype'] = line.replace('ARCHETYPE:', '').strip()
            elif line.startswith('REASON:'):
                result['reason'] = line.replace('REASON:', '').strip()
            elif line.startswith('QUEST:'):
                result['quest'] = line.replace('QUEST:', '').strip()
            elif line.startswith('CLOSING:'):
                result['closing'] = line.replace('CLOSING:', '').strip()
        
        # Ensure all fields are present
        if not all(k in result for k in ['verdict', 'score', 'archetype', 'reason', 'quest', 'closing']):
            result = {
                'verdict': result.get('verdict', 'Main Character'),
                'score': result.get('score', '75'),
                'archetype': result.get('archetype', 'The Protagonist'),
                'reason': result.get('reason', 'Strong presence detected'),
                'quest': result.get('quest', 'Embarking on an epic journey'),
                'closing': result.get('closing', 'Your story is just beginning.')
            }
        
        return jsonify(result)
    
    except Exception as e:
        print(f"Error: {str(e)}")
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5006, debug=False, use_reloader=False)
