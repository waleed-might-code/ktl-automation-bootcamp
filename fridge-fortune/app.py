import os
import base64
from io import BytesIO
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
    buffered = BytesIO()
    img.save(buffered, format="JPEG", quality=85)
    img_str = base64.b64encode(buffered.getvalue()).decode()
    
    return img_str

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
        img_base64 = resize_image(image_file)
        
        # Call Groq vision API
        prompt = """Analyze this fridge photo and provide a humorous life-state reading. Return your analysis in this exact format:

PERSONALITY: [A creative fridge personality type, like "The Chaotic Minimalist" or "The Expired Optimist"]
SCORE: [A chaos to discipline score from 0-100, where 0 is pure chaos and 100 is military precision]
READING: [2-3 sentences about what this fridge reveals about the person's life, habits, and priorities]
MEAL: [One specific meal you predict they will make with what's in there, be creative and funny]
FORTUNE: [A fortune-cookie style closing line that's witty and memorable]

Be funny, observant, and a bit roast-y but ultimately good-natured."""

        response = client.chat.completions.create(
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            messages=[{
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{img_base64}"
                        }
                    }
                ]
            }],
            temperature=0.8,
            max_tokens=800
        )
        
        result_text = response.choices[0].message.content
        
        # Parse the response
        lines = result_text.strip().split('\n')
        result = {
            'personality': '',
            'score': '',
            'reading': '',
            'meal': '',
            'fortune': ''
        }
        
        current_key = None
        for line in lines:
            line = line.strip()
            if line.startswith('PERSONALITY:'):
                result['personality'] = line.replace('PERSONALITY:', '').strip()
                current_key = 'personality'
            elif line.startswith('SCORE:'):
                result['score'] = line.replace('SCORE:', '').strip()
                current_key = 'score'
            elif line.startswith('READING:'):
                result['reading'] = line.replace('READING:', '').strip()
                current_key = 'reading'
            elif line.startswith('MEAL:'):
                result['meal'] = line.replace('MEAL:', '').strip()
                current_key = 'meal'
            elif line.startswith('FORTUNE:'):
                result['fortune'] = line.replace('FORTUNE:', '').strip()
                current_key = 'fortune'
            elif line and current_key:
                result[current_key] += ' ' + line
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5006))
    app.run(host='0.0.0.0', port=port, debug=False)
